import streamlit as st
import requests

# Set page config
st.set_page_config(
    page_title="E-Commerce Mini Support Agent",
    page_icon="🤖",
    layout="centered",
)

# Custom CSS for premium styling
st.markdown("""
<style>
    /* Styling the main container */
    .stApp {
        background-color: #0F172A;
        color: #F8FAFC;
        font-family: 'Outfit', 'Inter', sans-serif;
    }
    
    /* Header styling */
    .header-container {
        text-align: center;
        padding: 2rem 0 1rem 0;
        background: linear-gradient(135deg, #6366F1 0%, #A855F7 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    .subheader {
        text-align: center;
        color: #94A3B8;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    
    /* Chat message card styling */
    .chat-bubble {
        padding: 1rem 1.25rem;
        border-radius: 12px;
        margin-bottom: 1rem;
        line-height: 1.5;
        font-size: 0.95rem;
        max-width: 85%;
    }
    
    .user-bubble {
        background-color: #312E81;
        color: #EEF2F6;
        margin-left: auto;
        border-bottom-right-radius: 2px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    }
    
    .agent-bubble {
        background-color: #1E293B;
        color: #E2E8F0;
        margin-right: auto;
        border-bottom-left-radius: 2px;
        border-left: 4px solid #6366F1;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    }
    
    .chat-label {
        font-size: 0.75rem;
        font-weight: 600;
        margin-bottom: 0.25rem;
        color: #94A3B8;
    }
    
    /* Input area styling */
    .stTextInput>div>div>input {
        background-color: #1E293B;
        color: #F8FAFC;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 0.6rem 1rem;
    }
    
    .stTextInput>div>div>input:focus {
        border-color: #6366F1;
        box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.2);
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: #0B0F19;
        border-right: 1px solid #1E293B;
    }
    
    .sidebar-header {
        font-size: 1.2rem;
        font-weight: 700;
        color: #F8FAFC;
        margin-bottom: 1rem;
        background: linear-gradient(135deg, #6366F1 0%, #A855F7 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    .status-active {
        color: #10B981;
        font-weight: 600;
    }
    
    .sample-q-btn {
        background-color: #1E293B;
        color: #94A3B8;
        border: 1px solid #334155;
        border-radius: 6px;
        padding: 0.4rem 0.8rem;
        margin-bottom: 0.5rem;
        cursor: pointer;
        text-align: left;
        font-size: 0.85rem;
        transition: all 0.2s ease;
    }
    
    .sample-q-btn:hover {
        background-color: #334155;
        color: #F8FAFC;
        border-color: #6366F1;
    }
</style>
""", unsafe_allow_html=True)

# Application Header
st.markdown("<h1 class='header-container'>Mini Support Agent</h1>", unsafe_allow_html=True)
st.markdown("<p class='subheader'>Powered by LangChain + Groq (Llama 3.3 70B) & FAISS RAG</p>", unsafe_allow_html=True)

# Sidebar with status and quick links
with st.sidebar:
    st.markdown("<div class='sidebar-header'>Agent Status</div>", unsafe_allow_html=True)
    
    # Check FastAPI backend status
    try:
        resp = requests.get("http://127.0.0.1:8000/health", timeout=2)
        if resp.status_code == 200:
            st.markdown("Backend Status: <span class='status-active'>● Online</span>", unsafe_allow_html=True)
        else:
            st.markdown("Backend Status: 🔴 HTTP Error", unsafe_allow_html=True)
    except Exception:
        st.markdown("Backend Status: 🔴 Offline (Start the FastAPI server first)", unsafe_allow_html=True)
        
    st.markdown("---")
    st.markdown("<div class='sidebar-header'>Sample Questions</div>", unsafe_allow_html=True)
    st.markdown("Click to copy or type these queries:")
    st.info("💡 **What is your COD fee?**\n\n💡 **Status of ORD1004?**\n\n💡 **Can I still return ORD1004?**\n\n💡 **Where is order ABC123?**")

# Initialize chat session state
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Hello! I am your AI Support Assistant. How can I help you today with policies or order status inquiries?"}
    ]

# Display previous messages
for msg in st.session_state.messages:
    if msg["role"] == "user":
        st.markdown(f"""
        <div style='display: flex; flex-direction: column; align-items: flex-end;'>
            <div class='chat-label'>You</div>
            <div class='chat-bubble user-bubble'>{msg['content']}</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style='display: flex; flex-direction: column; align-items: flex-start;'>
            <div class='chat-label'>Support Agent</div>
            <div class='chat-bubble agent-bubble'>{msg['content']}</div>
        </div>
        """, unsafe_allow_html=True)

# Chat input
if user_query := st.chat_input("Type your message here..."):
    # Render user message
    st.markdown(f"""
    <div style='display: flex; flex-direction: column; align-items: flex-end;'>
        <div class='chat-label'>You</div>
        <div class='chat-bubble user-bubble'>{user_query}</div>
    </div>
    """, unsafe_allow_html=True)
    st.session_state.messages.append({"role": "user", "content": user_query})
    
    # Query FastAPI Backend
    with st.spinner("Agent is thinking..."):
        try:
            # Exclude the latest user message which is sent in the "question" field
            history = st.session_state.messages[:-1]
            resp = requests.post(
                "http://127.0.0.1:8000/ask",
                json={
                    "question": user_query,
                    "history": history
                },
                timeout=30
            )
            if resp.status_code == 200:
                answer = resp.json()["answer"]
            else:
                answer = f"Error: Server responded with status code {resp.status_code}."
        except Exception as e:
            answer = f"Error: Unable to connect to the backend server. Make sure it is running on http://127.0.0.1:8000. Detail: {e}"
            
    # Render agent message
    st.markdown(f"""
    <div style='display: flex; flex-direction: column; align-items: flex-start;'>
        <div class='chat-label'>Support Agent</div>
        <div class='chat-bubble agent-bubble'>{answer}</div>
    </div>
    """, unsafe_allow_html=True)
    st.session_state.messages.append({"role": "assistant", "content": answer})
