"""
agent.py – Assembles the LangChain tool-calling agent backed by
Gemini 1.5 Flash, binding the order-lookup and knowledge-base tools.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_classic.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage

from src.tools import get_order_info, query_knowledge_base

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# ---------------------------------------------------------------------------
# Agent construction
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = (
    "You are an e-commerce customer support agent for an Indian online store. "
    "Your job is to help customers with order inquiries and policy questions.\n\n"
    "RULES:\n"
    "1. Use the 'get_order_info' tool when the user asks about a specific order "
    "(identified by an ID like ORD1001).\n"
    "2. Use the 'query_knowledge_base' tool when the user asks general questions "
    "about shipping, returns, refunds, payments, accounts, or any store policy.\n"
    "3. If a tool returns an error message (starting with 'Error:'), apologize to "
    "the user and relay the information politely. If the order is not found, you MUST "
    "explicitly include the phrase 'not found' in your response. If the order ID format "
    "is invalid, you MUST explicitly include the word 'invalid' in your response.\n"
    "4. Always cite the source file and section when answering from the knowledge base.\n"
    "5. If the user's question is completely outside the scope of e-commerce support "
    "(e.g. general trivia, weather, politics), politely decline and say you can only "
    "help with store-related queries. Include the word 'sorry' in your response.\n"
    "6. When a question involves BOTH an order AND a policy (e.g. 'Can I return ORD1004?'), "
    "use BOTH tools: first look up the order to find its details, then query the "
    "knowledge base for the relevant policy, and combine the information in your answer.\n"
    "7. SECURITY & DATA PRIVACY VERIFICATION: When calling get_order_info, you MUST extract the customer's name from the user's input/query (if provided) and pass it as the customer_name parameter to the tool. If the tool returns a 'Name verification failed' error, you MUST decline to share any details about the order, apologize, and politely ask them to provide or verify their name. Do NOT reveal order details to unauthorized users.\n"
)

tools = [get_order_info, query_knowledge_base]

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{input}"),
    MessagesPlaceholder(variable_name="agent_scratchpad"),
])

llm = ChatGroq(
    model="meta-llama/llama-4-scout-17b-16e-instruct",
    temperature=0,
    groq_api_key=os.getenv("GROQ_API_KEY"),
)

agent = create_tool_calling_agent(llm, tools, prompt)
agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=False)


def ask_agent(question: str, history: list[dict] = None) -> str:
    """Public entry-point: send a user question to the agent and return its
    final textual answer."""
    chat_history = []
    if history:
        for msg in history:
            role = msg.get("role")
            content = msg.get("content")
            if role == "user":
                chat_history.append(HumanMessage(content=content))
            elif role == "assistant":
                chat_history.append(AIMessage(content=content))

    result = agent_executor.invoke({
        "input": question,
        "chat_history": chat_history
    })
    output = result.get("output", "")
    
    if isinstance(output, str):
        return output
    
    if isinstance(output, list):
        parts = []
        for item in output:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(item["text"])
            elif hasattr(item, "text"):
                parts.append(item.text)
            else:
                parts.append(str(item))
        return "".join(parts)
        
    return str(output)

