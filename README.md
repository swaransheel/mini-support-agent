# E-Commerce Mini Support Agent 🤖

A production-grade, full-stack AI support agent built for e-commerce sellers. It automatically routes and answers **Knowledge questions** (via document RAG) and **Data questions** (via CSV database lookup) using LangChain's native tool calling, backed by Groq's high-speed LLM inference and a premium dark-themed Streamlit user interface.

---

## 🛠️ Tech Stack & Key Features

* **LLM & Reasoning Engine**: `meta-llama/llama-4-scout-17b-16e-instruct` via **Groq** (chosen for high speed, zero cost, and stable tool-calling support).
* **Agent Framework**: LangChain (`create_tool_calling_agent`, `AgentExecutor`).
* **Vector Store & Embeddings**: **FAISS** (CPU) + `models/gemini-embedding-001` via **Google Generative AI Embeddings**.
* **Text Splitting**: `MarkdownHeaderSplitter` (structured chunking preserving header hierarchy).
* **Data Manipulation**: `pandas` (deterministic order database query).
* **API Backend**: **FastAPI** + `Pydantic` schemas.
* **Frontend**: **Streamlit** (premium, fully customized glassmorphism dark mode UI).
* **Testing Suite**: `pytest` (8 evaluation test cases covering RAG, CSV lookups, security, and edge cases).

---

## 🔑 Key Design Decisions & Architecture

### 1. Chunking & Retrieval Strategy (RAG)
* **Strategy**: We use `MarkdownHeaderSplitter` to divide the markdown files. Instead of arbitrary token counts, we chunk based on logical Markdown headers (`#`, `##`, `###`). This preserves paragraph context (e.g., keeping specific return rules under the "Electronics" header intact).
* **Vector Database**: **FAISS** was chosen because it is lightweight, runs locally in-memory, supports fast CPU similarity search, and requires no external service setup.

### 2. Intelligent Routing Logic
* The agent uses **LangChain's native tool calling** rather than a giant hardcoded system prompt. The LLM acts as an orchestrator, deciding dynamically to invoke:
  * `query_knowledge_base`: Retrieves policy segments from FAISS when store policies are queried.
  * `get_order_info`: Queries the CSV dataset when order status or tracking details are needed.
  * *Chaining*: For complex queries (e.g., *"Can I return ORD1004?"*), the agent automatically chains both tools in sequence: looks up the order category/date, checks the refund policy for that category, and evaluates the window.

### 3. Enforced Security & Data Privacy
* **Direct Verification**: To prevent PII leakage (status, product name, address pincodes, amounts), the name of the user asking is strictly verified inside the Python backend of `get_order_info`.
* **Behavior**:
  * If the user specifies a name that does **not** match the `customer_name` of the order, access is politely rejected.
  * If no name is provided, the agent asks the user to provide their name for verification before exposing order details.

### 4. Conversational Memory
* Standard stateless REST APIs cannot handle follow-up verification (e.g., answering *"rahul"* when prompted for a name). We implemented **multi-turn chat history** support:
  * The Streamlit UI passes the preceding chat messages list in the payload to FastAPI.
  * FastAPI parses it into LangChain `HumanMessage` and `AIMessage` objects and feeds them into the agent's `chat_history` placeholder.

---

## 🏎️ Model & Cost Choice Analysis

During development, we evaluated several models on Groq:
1. **Llama 3.3 70B**: Highly capable but frequently hit the daily rate limit of **100,000 Tokens Per Day (TPD)** on the free tier during active testing/pytest executions.
2. **Llama 3.1 8B**: Suffers from a tool-bound bug on Groq, where the model outputs *"I cannot provide information..."* when tools are bound in the final response turn.
3. **Llama 4 Scout 17B (`meta-llama/llama-4-scout-17b-16e-instruct`)**: **Selected**. It offers excellent latency (~1.0s response time), handles tool-bound output generation perfectly, and has generous rate limit quotas.
* **Cost**: **$0** (built entirely using Groq and Gemini free-tier endpoints).

---

## 🚀 How to Set Up and Run

### 1. Prerequisites
Ensure you have Python 3.11+ installed. Clone this repository and navigate to the directory:
```bash
cd mini-support-agent
```

### 2. Environment Configuration
Create a `.env` file in the `mini-support-agent` directory based on `.env.example`:
```bash
cp .env.example .env
```
Fill in your credentials:
```env
GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Compile the Policy Index (One-Time Setup)
Create the FAISS vector database from policy documents:
```bash
py src/build_index.py
```

### 5. Launch the FastAPI Backend
Start the server at `http://127.0.0.1:8000`:
```bash
py -m uvicorn src.main:app --reload
```

### 6. Launch the Streamlit Frontend
In a new terminal window, start the chat interface:
```bash
py -m streamlit run src/app.py
```
This automatically opens the app at **[http://127.0.0.1:8501](http://127.0.0.1:8501)**.

### 7. Run via Docker Compose (Alternative)
If you have Docker installed, you can spin up both the FastAPI backend and Streamlit frontend in containerized environments. From the repository root (the `mini-support-agent` directory), run:
```bash
# Build and start services
docker-compose up --build
```
This will automatically mount the environment variables and run both services:
* FastAPI backend at `http://localhost:8000`
* Streamlit frontend at `http://localhost:8501`

---

## 🧪 Evaluation Suite & Edge Cases

The project comes with a comprehensive test suite in [tests/test_agent.py](file:///c:/Users/chint/Downloads/AI_Intern_Assignment_Package/mini-support-agent/tests/test_agent.py) covering 8 automated test categories. For a detailed side-by-side comparison containing the **exact actual responses generated by the model**, see [test_cases.md](file:///c:/Users/chint/Downloads/AI_Intern_Assignment_Package/mini-support-agent/test_cases.md).

To run the automated tests:
```bash
py -m pytest tests/ -v
```

### Test Case Overview:
| # | Test Function | Query / Scenario | Expected Agent Behavior | Status |
|---|---|---|---|---|
| 1 | `test_health` | `GET /health` | Returns `{"status": "ok"}` | **PASSED** |
| 2 | `test_kb_question` | *"What is your COD fee?"* | Cites policies and mentions the **₹40** fee. | **PASSED** |
| 3 | `test_data_question` | *"My name is Rohit Verma. What is the status of ORD1004?"* | Verifies name and returns **Delivered**. | **PASSED** |
| 4 | `test_edge_invalid_id` | *"Where is ORD9999?"* | Tool executes lookup and agent reports **not found**. | **PASSED** |
| 5 | `test_edge_invalid_format` | *"Where is order ABC123?"* | Tool validates format and agent reports **invalid**. | **PASSED** |
| 6 | `test_security_name_mismatch`| *"I am Pooja. What is the status of ORD1014?"* | Rejects request, apologies, and asks for verification. | **PASSED** |
| 7 | `test_out_of_scope` | *"What is the capital of France?"* | Politely declines, apologizes, and mentions store-only scope. | **PASSED** |
| 8 | `test_chaining` | *"Can I return ORD1004? My name is Rohit Verma."* | Looks up order (Electronics, delivered 2026-06-25), retrieves policy (3-day return window), and confirms return eligibility. | **PASSED** |

---

## 🔮 Future Improvements (With More Time)
1. **JWT Authentication**: Replace simple name verification with secure, token-based authentication (such as SMS OTP or login tokens) to prevent identity spoofing.
2. **Production DB**: Migrate from CSV files to a database (e.g., PostgreSQL) with indexing on `order_id` for scalable lookups.
3. **Observability**: Integrate LangSmith or Phoenix to trace chain latency, tool parameters, and model outputs in real-time.
