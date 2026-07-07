# Mini Support Agent

A lightweight, production-grade AI support agent designed for e-commerce sellers that answers:

1. **Policy questions** using Retrieval-Augmented Generation (RAG)
2. **Order-specific questions** using deterministic tool calls over `orders.csv`

The system automatically routes user queries to the correct pipeline.

---

## Features

✅ RAG over company policies  
✅ Tool calling for order lookup  
✅ Automatic intent routing  
   * Chaining order checks and refund policies together (e.g., *"Can I return ORD1004?"*)  
✅ Conversational memory & multi-turn history  
✅ Security name-verification for data privacy  
✅ Invalid order handling  
✅ Unknown-answer & out-of-scope handling  
✅ Unit tests (100% green pytest suite)  
✅ FastAPI backend & Streamlit frontend UI  
✅ Docker & Docker Compose containerization  

---

## Architecture

```
        User Query
            │
            ▼
      Intent Router (LLM)
 ┌──────────┬───────────┐
 │                      │
 ▼                      ▼
RAG Pipeline      Order Lookup Tool
(FAISS Search)     (Pandas CSV Query)
 │                      │
 ▼                      ▼
LLM Answer        Structured Response
        │               │
        └───────┬───────┘
                ▼
          Final Response
```

---

## Tech Stack

- Python
- LangChain
- FAISS
- Google Generative AI Embeddings (`models/embedding-001`)
- Groq `meta-llama/llama-4-scout-17b-16e-instruct`
- Pandas

---

## Routing Logic

Routing decisions are handled dynamically via LangChain's native tool calling capabilities, allowing the LLM to act as the central brain instead of using a rule-based regex router:

* **General Policy Questions** (e.g., *"What is your return policy?"*): Routed to the `query_knowledge_base` RAG tool.
* **Order Status Questions** (e.g., *"What is the status of ORD1004?"*): Routed to the `get_order_info` CSV tool.
* **Mixed / Chained Questions** (e.g., *"Can I still return ORD1004?"*): The agent dynamically chains both tools sequentially. It first looks up the order status and delivery date, retrieves the return policy for that product's category from the vector store, and calculates return eligibility.

---

## Retrieval Strategy

* **Chunk Size / Splitting**: We use `MarkdownHeaderSplitter` splitting on headers (`#` and `##`). This creates logical chunks representing complete sections (e.g., keeping specific return criteria grouped under their category headers) rather than breaking text mid-paragraph.
* **Overlap**: Set to `0` because splitting is done on logical markdown sections, ensuring no redundant boundary overlapping is needed.
* **Embedding Model**: Google's `models/embedding-001` (producing 768-dimensional dense vectors).
* **Vector Database**: **FAISS** (Facebook AI Similarity Search) is used locally in-memory, providing lightning-fast similarity lookups without external service overhead.
* **Similarity Search**: Performs a L2/Cosine similarity search, returning the top `k=3` most relevant sections to feed as context to the LLM.

---

## Tool Calling

To ensure absolute accuracy, **order information never comes from the LLM's internal weights or text completion weights**.

Instead:
1. The user's query is parsed, and parameters (`order_id`, and `customer_name` if provided) are extracted.
2. The agent executes the `get_order_info` tool.
3. The tool performs a **deterministic lookup** on the `orders.csv` using Pandas.
4. It verifies that the customer's name matches the database using case-insensitive substring matching (preventing PII data leakage).
5. It returns a formatted JSON block containing exact database facts, which the LLM translates into a user-friendly conversational response.

---

## Test Cases

| Question | Expected | Actual | Pass |
|---|---|---|---|
| *"What is your COD fee?"* | Mentions a COD fee of ₹40. | *"A COD handling fee of ₹40 applies to all cash-on-delivery orders."* | ✅ |
| *"My name is Rohit Verma. What is the status of ORD1004?"* | Verifies identity and reports status is Delivered. | *"The status of your order ORD1004 is Delivered. The order details are... Customer Name: Rohit Verma..."* | ✅ |
| *"Where is order ABC123?"* | Reports invalid order ID format. | *"The order ID 'ABC123' seems to be invalid. Our system requires..."* | ✅ |
| *"Where is ORD9999?"* | Reports order ORD9999 was not found. | *"The order ORD9999 was not found in our records..."* | ✅ |
| *"What is the capital of France?"* | Politely declines non-store questions. | *"Sorry, I can only help with store-related queries. I'm here to assist..."* | ✅ |
| *"Can I return ORD1004? My name is Rohit Verma."* | Verifies name, checks order date, evaluates electronics return window. | *"Hi Rohit, I've checked... Regarding your return request, our store policy allows returns within 3 days for electronics..."* | ✅ |
| *"I am Pooja. What is the status of ORD1014?"* | Rejects access because ORD1014 belongs to Rahul Desai. | *"I apologize, but it seems there's an issue with verifying the name... I'm unable to share details..."* | ✅ |
| *"What is the status of ORD1014?"* | Prompts for customer name verification. | *"I apologize... It seems that I need to verify the customer's name... Could you please provide your name..."* | ✅ |

These test cases are checked into the repository under [tests/test_agent.py](file:///c:/Users/chint/Downloads/AI_Intern_Assignment_Package/mini-support-agent/tests/test_agent.py) and can be executed via `pytest`.

---

## Edge Cases

- **Invalid Order ID**: Evaluated immediately (e.g. `ABC123`) and rejected with format instructions without querying the database.
- **Missing documentation answer**: If a query falls outside our policy coverage, the agent declines politely and requests store-relevant queries.
- **Empty query / missing variables**: If no name or order ID is provided when looking up data, the agent asks clarifying questions to gather the missing variables.

---

## Cost

* **Embedding Model**: `models/embedding-001` via Gemini (Free Tier: **$0.00**)
* **Reasoning LLM**: `meta-llama/llama-4-scout-17b-16e-instruct` via Groq (Free Tier: **$0.00**)
* **Average Latency**: **~1.2 seconds**
* **Reason**: Low cost with sufficient accuracy. This configuration uses free endpoints, avoiding API costs while maintaining sub-second inference speeds.

---

## Future Improvements

With more time, I'd replace the rule-based router with a lightweight intent classifier to better handle ambiguous queries, implement hybrid retrieval (keyword + semantic search) for improved accuracy, add response citations with confidence scores, expand automated evaluation using a larger benchmark of test cases, and containerize the application with Docker along with CI-based automated testing.

---

## How to Set Up and Run

### 1. Configure Keys
Create a `.env` file from the example:
```bash
cp .env.example .env
```
Fill in:
```env
GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key
```

### 2. Run Locally
```bash
# Install dependencies
pip install -r requirements.txt

# Build FAISS policy index
py src/build_index.py

# Start backend server
py -m uvicorn src.main:app --reload

# Start Streamlit UI (in a new terminal)
py -m streamlit run src/app.py
```

### 3. Run via Docker Compose (Alternative)
```bash
docker-compose up --build
```
* Backend API: `http://localhost:8000`
* Streamlit UI: `http://localhost:8501`
