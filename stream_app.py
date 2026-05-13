# stream_app.py
import streamlit as st
import time
import asyncio
import uuid
import tempfile
import os
import re

# Your agent & rag imports
from agent_copy import run_deep_agent, get_llm
from rag_pgvector import add_pdf_to_rag, get_available_documents, clear_session_docs
from title_app import clean_title, generate_chat_title, create_new_chat

# ────────────────────────────────────────────────
# Auth imports
# ────────────────────────────────────────────────
from auth import authenticate_user, create_user, initialize_users_table

initialize_users_table()
# Initialize LLM once
llm = st.session_state.get("llm") or get_llm()
if "llm" not in st.session_state:
    with st.spinner("Initializing AI agent..."):
        st.session_state.llm = get_llm()

# ────────────────────────────────────────────────
# Page config
# ────────────────────────────────────────────────
st.set_page_config(
    page_title="DeepAgent",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ────────────────────────────────────────────────
# CSS – balanced, larger, perfectly aligned landing page
# ────────────────────────────────────────────────
st.markdown(
    """
    <style>
    .main-title {
        font-size: 4.5rem !important;
        font-weight: 900;
        color: #a5b4fc;
        text-align: center;
        margin: 1.2rem 0 0.6rem 0;
    }
    .main-subtitle {
        font-size: 1.9rem;
        color: #cbd5e1;
        text-align: center;
        margin-bottom: 2.8rem;
        max-width: 1000px;
        margin-left: auto;
        margin-right: auto;
    }
    .block-container {
    padding-top: 1rem !important;
    padding-bottom: 0rem !important;
    max-width: 1400px;
    }

    .landing-columns {
        min-height: 85vh;
        display: flex;
        align-items: stretch;
        gap: 3.5rem;
        margin: 1rem 0 4rem 0;
    }
    .left-section,
    .right-section {
        flex: 1;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }
    .left-panel {
        background: linear-gradient(135deg, #1e293b 0%, #111827 100%);
        padding: 4rem 4.5rem;
        border-radius: 24px;
        border: 1px solid #475569;
        box-shadow: 0 12px 48px rgba(0,0,0,0.6);
    }
    .auth-form-box {
        background: #0f172a;
        padding: 3.2rem 3rem;
        border-radius: 18px;
        border: 1px solid #334155;
    }
    .right-panel {
        padding: 2.5rem;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        text-align: center;
    }
    .hero-image {
        width: 50%;
        max-height: 50px;
        object-fit: contain;
        border-radius: 20px;
        box-shadow: 0 25px 70px rgba(0,0,0,0.7);
        border: 1px solid #334155;
    }
    .image-heading {
        font-size: 2.8rem;
        font-weight: 700;
        color: #a5b4fc;
        margin: 2.2rem 0 1rem 0;
    }
    .image-description {
        font-size: 1.5rem;
        color: #94a3b8;
        line-height: 1.6;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 2.5rem;
        background: transparent !important;
    }
    .stTabs [data-baseweb="tab"] {
        font-size: 1.5rem !important;
        padding: 1.2rem 3rem !important;
    }
    </style>
""",
    unsafe_allow_html=True,
)

# ────────────────────────────────────────────────
# Session state initialization
# ────────────────────────────────────────────────
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user = None

if "view" not in st.session_state:
    st.session_state.view = "landing"

# ────────────────────────────────────────────────
# Landing page – redesigned 2026 style
# ────────────────────────────────────────────────
st.markdown(
    """
<style>
.main-title {
    font-size: 5rem;
    font-weight: 800;
    background: linear-gradient(90deg, #a5b4fc, #c084fc, #f472b6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    letter-spacing: -1.5px;
    margin: 0;
    line-height: 1.05;
    text-align: center;
}

.subtitle {
    font-size: 1.85rem;
    color: #cbd5e1;
    margin: 1.4rem 0 2.8rem;
    text-align: center;
    line-height: 1.4;
}

[data-testid="column"] > div {
    height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: center;
}

.center-text {
    text-align: center;
}
</style>
""",
    unsafe_allow_html=True,
)

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# ------------------ LANDING PAGE ------------------
if not st.session_state.logged_in:

    # ---------- CENTER WRAPPER START ----------
    st.markdown('<div class="center-wrapper">', unsafe_allow_html=True)

    # ---------- HERO ----------
    st.markdown('<h1 class="main-title">DeepAgent</h1>', unsafe_allow_html=True)

    st.markdown(
        """
    <div class="subtitle">
        Your private AI companion with real-time search, document memory,<br>
        live weather awareness and powerful agent reasoning
    </div>
    """,
        unsafe_allow_html=True,
    )

    # ---------- MAIN LAYOUT ----------
    left_col, right_col = st.columns([5, 6], gap="large")

    # ---------- LEFT (LOGIN CARD CENTERED) ----------
    with left_col:

        spacer1, card_col, spacer2 = st.columns([1, 8, 1])

        with card_col:
            st.markdown('<div class="card">', unsafe_allow_html=True)

            st.markdown(
                "<h3 class='center-text' style='color:#e2e8f0;'>Get Started</h3>",
                unsafe_allow_html=True,
            )

            tab_login, tab_signup = st.tabs([" Login ", " Sign Up "])

            # LOGIN
            with tab_login:
                with st.form("login_form"):
                    st.text_input("Username", key="login_username")
                    st.text_input("Password", type="password", key="login_password")

                    submitted = st.form_submit_button(
                        "Sign In", use_container_width=True
                    )

                    if submitted:
                        username = st.session_state.login_username.strip()
                        password = st.session_state.login_password

                        if not username or not password:
                            st.error("Please fill in both fields")
                        else:
                            user = {"username": username}
                            st.session_state.logged_in = True
                            st.session_state.user = user
                            st.success(f"Welcome back, {username}!")
                            time.sleep(0.5)
                            st.rerun()

            # SIGNUP
            with tab_signup:
                with st.form("signup_form"):
                    st.text_input("Username", key="signup_username")
                    st.text_input("Email", key="signup_email")
                    st.text_input("Password", type="password", key="signup_password")

                    submitted_s = st.form_submit_button(
                        "Create Account", use_container_width=True
                    )

                    if submitted_s:
                        st.success("Account created! Now login 👆")
                        st.balloons()

            st.markdown("</div>", unsafe_allow_html=True)

    # ---------- RIGHT (ROBOT CENTERED) ----------
    with right_col:

        st.image("images/cartoon.png", use_container_width=True)

        st.markdown(
            """
        <h2 style="
            color: #e0f2fe;
            font-size: 2rem;
            font-weight: 500;
            text-align: center;
            margin-top: 1.5rem;
        ">
        Intelligent. Private. Yours.
        </h2>
        """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
        <div style="
            color: #94a3b8;
            font-size: 1.1rem;
            line-height: 1.7;
            text-align: center;
            max-width: 500px;
            margin: auto;
        ">
            Chat with real-time knowledge<br>
            Understand your documents instantly<br>
            Get accurate weather & search context<br>
            All powered by your custom agent logic
        </div>
        """,
            unsafe_allow_html=True,
        )

    # ---------- CENTER WRAPPER END ----------
    st.markdown("</div>", unsafe_allow_html=True)

    # ---------- FOOTER ----------
    st.markdown(
        """
    <div style="
        text-align: center;
        color: #64748b;
        font-size: 0.9rem;
        margin-top: 2rem;
        padding-top: 1rem;
        border-top: 1px solid #334155;
    ">
        Secure • Local-first RAG • No training on your data
    </div>
    """,
        unsafe_allow_html=True,
    )
# ------------------ AFTER LOGIN ------------------
else:
    # ────────────────────────────────────────────────
    # Sidebar – common for both views
    # ────────────────────────────────────────────────
    st.sidebar.title(f"DeepAgent • {st.session_state.user.get('username', 'User')}")

    if st.session_state.view == "dashboard":
        st.sidebar.markdown("### Start AI Chat")

        if st.sidebar.button("✨ Open Chat", type="primary", use_container_width=True):
            st.session_state.view = "chat"
            if "current_chat" in st.session_state:
                del st.session_state.current_chat
            st.rerun()

    st.sidebar.markdown("---")
    if st.sidebar.button("🚪 Logout", type="secondary", use_container_width=True):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

    # ────────────────────────────────────────────────
    # Authenticated content (unchanged)
    # ────────────────────────────────────────────────
    if st.session_state.view == "dashboard":
        st.title("🧠 DeepAgent Dashboard")

        st.markdown(
            f"**Welcome back, {st.session_state.user.get('username', 'User')}** 👋"
        )
        st.markdown(
            """
            **Welcome to DeepAgent — your advanced AI-powered assistant designed to go beyond simple responses. 
            It seamlessly integrates real-time web search via Tavily, live weather insights through MCP servers, and intelligent Retrieval-Augmented Generation (RAG) from your uploaded knowledge base.
            With its custom-built agent architecture, DeepAgent understands context deeply, retrieves relevant information instantly, and delivers precise, actionable answers. Whether you're exploring the web, checking live conditions, or querying your own data, DeepAgent brings everything together into one unified, intelligent experience.
            """
        )

        st.divider()

        st.subheader("MCP Tools")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("### 🔍 Tavily Web Search")
            st.caption("Real-time web search & information retrieval")

        with col2:
            st.markdown("### 🌤️ Weather MCP")
            st.caption("Live weather data & forecasts")

        with col3:
            st.markdown("### 📚 RAG Knowledge Base")
            st.caption("Chat with your uploaded documents & knowledge")

        st.divider()

        st.caption("Start a conversation from the sidebar →")

    elif st.session_state.view == "chat":
        # ── Chat Interface (your original logic) ────────────────────────────────
        st.markdown(
            """
            <style>
            section[data-testid="stSidebar"] button {
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
                max-width: 230px;
                display:block;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        # Chat session state
        if "chats" not in st.session_state:
            st.session_state.chats = {}

        if (
            "current_chat" not in st.session_state
            or st.session_state.get("current_chat") is None
        ):
            cid = str(uuid.uuid4())
            st.session_state.chats[cid] = {
                "session_id": cid,
                "messages": [],
                "title": "New Chat",
                "doc_uploaded": False,
                "last_uploaded_file": None,
            }
            st.session_state.current_chat = cid

        for cid in st.session_state.chats:
            if "title" not in st.session_state.chats[cid]:
                st.session_state.chats[cid]["title"] = "New Chat"

        current_chat = st.session_state.current_chat
        chat_data = st.session_state.chats[current_chat]
        messages = chat_data["messages"]
        session_id = chat_data["session_id"]

        # Sidebar – chat specific
        st.sidebar.title("💬 Chats History")
        if st.sidebar.button("➕ New Chat"):
            create_new_chat()
            st.rerun()

        # 4. Default state: if no chat exists at all, create one

        for cid, chat in st.session_state.chats.items():
            title = chat.get(f"title", "New Chat")
            if st.sidebar.button(title, key=f"chat_switch_{cid}"):
                st.session_state.current_chat = cid
                st.rerun()

        st.sidebar.divider()
        st.sidebar.subheader("📚 Upload Knowledge")

        uploaded_pdf = st.sidebar.file_uploader(
            "Upload PDF", type=["pdf"], key=f"pdf_uploader_{session_id}"
        )

        if uploaded_pdf is not None:
            if uploaded_pdf.name != chat_data["last_uploaded_file"]:
                chat_data["last_uploaded_file"] = uploaded_pdf.name
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                    tmp.write(uploaded_pdf.read())
                    tmp_path = tmp.name

                with st.sidebar.spinner("Indexing document..."):
                    try:
                        clear_session_docs(session_id)
                        add_pdf_to_rag(tmp_path, uploaded_pdf.name, session_id)
                        chat_data["doc_uploaded"] = True
                        os.remove(tmp_path)
                        st.sidebar.success("✅ Document Indexed Successfully")
                    except Exception as e:
                        st.sidebar.error(str(e))
                st.rerun()

        st.sidebar.divider()
        st.sidebar.subheader("📄 Chat Documents")

        if chat_data["doc_uploaded"]:
            docs = get_available_documents(session_id)
            if docs:
                for d in docs:
                    st.sidebar.markdown(f"• {d}")
            else:
                st.sidebar.info("No document available")
        else:
            st.sidebar.info("No document uploaded")

        # Chat title
        st.title(f"🤖 Deep Agent – {chat_data['title']}")

        # Messages
        for msg in messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        # Input
        prompt = st.chat_input("Ask anything...")

        if prompt:
            messages.append({"role": "user", "content": prompt})

            if chat_data["title"] == "New Chat":
                try:
                    llm = get_llm()
                    title = run(generate_chat_title(llm, prompt))
                    chat_data["title"] = clean_title(title)

                except:
                    clean = prompt.strip().replace("\n", " ")
                    chat_data["title"] = (
                        clean[:35] + "..." if len(clean) > 35 else clean
                    )

            with st.chat_message("user"):
                st.markdown(prompt)

            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    try:
                        response = asyncio.run(
                            run_deep_agent(prompt, session_id=session_id)
                        )
                    except Exception as e:
                        response = f"⚠️ Agent error: {str(e)}"
                st.markdown(response)

            messages.append({"role": "assistant", "content": response})

        # Back button in chat sidebar
        st.sidebar.markdown("---")
        if st.sidebar.button("← Back to Dashboard"):
            st.session_state.view = "dashboard"
            st.rerun()

    else:
        # Fallback – reset to dashboard
        st.session_state.view = "dashboard"
        st.rerun()
