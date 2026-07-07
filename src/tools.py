"""
tools.py – LangChain @tool functions for order lookups (CSV) and
knowledge-base queries (FAISS / RAG).
"""

import os
import re
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import FAISS
from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Config & one-time loads
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# Load orders CSV once at import time
ORDERS_CSV = PROJECT_ROOT / "sample_data" / "orders.csv"
orders_df = pd.read_csv(str(ORDERS_CSV), dtype={"order_id": str})

# FAISS index directory
FAISS_INDEX_DIR = PROJECT_ROOT / "faiss_index"

# ---------------------------------------------------------------------------
# Tool Schemas
# ---------------------------------------------------------------------------
class OrderInfoInput(BaseModel):
    order_id: str = Field(description="The order ID string to look up (e.g. ORD1001 or any order ID query provided by the user)")
    customer_name: str = Field(
        default="",
        description="The name of the customer asking for the order info, as stated in the query. If the user did not specify their name, leave this as empty string."
    )

class KnowledgeBaseInput(BaseModel):
    query: str = Field(description="The general policy query search terms (e.g. shipping policy, return window, COD charges)")

# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@tool(args_schema=OrderInfoInput)
def get_order_info(order_id: str, customer_name: str = "") -> str:
    """Fetches order status, product, amount, and date from the database.
    Use this tool when the user asks about a specific order's status, details,
    or any information tied to an order ID (e.g. ORD1001)."""

    # Validate format
    if not re.match(r"^ORD\d{4}$", order_id):
        return "Error: Invalid order ID format. Expected format: ORD followed by 4 digits (e.g. ORD1001)."

    # Lookup
    match = orders_df[orders_df["order_id"] == order_id]
    if match.empty:
        return f"Error: Order {order_id} not found in our records."

    db_name = str(match.iloc[0]["customer_name"])
    
    # Enforce security verification
    clean_provided = customer_name.strip().lower()
    clean_db = db_name.strip().lower()
    
    if not clean_provided:
        return f"Error: Name verification failed. Please provide your name to verify order details for {order_id}."
        
    if clean_provided not in clean_db and clean_db not in clean_provided:
        return f"Error: Name verification failed. The provided name '{customer_name}' does not match our records for order {order_id}."

    return match.iloc[0].to_json()


@tool(args_schema=KnowledgeBaseInput)
def query_knowledge_base(query: str) -> str:
    """Searches company policies on shipping, returns, payments, and account
    support for answers. Use this tool when the user asks a general question
    about store policies, fees, timelines, or procedures."""

    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=os.getenv("GEMINI_API_KEY"),
    )
    vector_store = FAISS.load_local(
        str(FAISS_INDEX_DIR),
        embeddings,
        allow_dangerous_deserialization=True,
    )
    results = vector_store.similarity_search(query, k=3)

    if not results:
        return "No relevant policy information found."

    formatted_parts: list[str] = []
    for doc in results:
        source = doc.metadata.get("source", "unknown")
        section = doc.metadata.get("section", "unknown")
        formatted_parts.append(
            f"[Source: {source} -> {section}]\n{doc.page_content}"
        )

    return "\n\n---\n\n".join(formatted_parts)
