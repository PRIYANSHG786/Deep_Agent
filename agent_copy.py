import os
import re
import json
from collections import defaultdict
import asyncio
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from dotenv import load_dotenv

from rag_pgvector import search_rag, get_available_documents

load_dotenv()

# API KEY
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

from datetime import datetime

def get_current_time():
    return datetime.now().isoformat()

# =========================
# OUTPUT CLEANER
# =========================

def clean_output(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    text = re.sub(r"(.)\1{8,}", r"\1", text)
    return text.strip()


# =========================
# LLM
# =========================

def get_llm():
    return ChatGroq(
        model="qwen/qwen3-32b",
        temperature=0,
        max_tokens=1500,
        stop=["\n\n\n"],
        groq_api_key=GROQ_API_KEY,
    )


# =========================
# MEMORY
# =========================

conversation_memory = defaultdict(list)

def get_memory(session_id):
    return conversation_memory[session_id]

def add_to_memory(session_id, role, content):
    conversation_memory[session_id].append(
        {"role": role, "content": content}
    )

def trim_memory(session_id, max_messages=8):
    if len(conversation_memory[session_id]) > max_messages:
        conversation_memory[session_id] = conversation_memory[session_id][-max_messages:]


# =========================
# ROUTER
# =========================

def smart_route(query: str, rag_context: str, docs_exist: bool) -> str:

    q = query.lower()

    research_words = [
        "weather","temperature","forecast","rain",
        "latest","news","update","stock","price",
        "crypto","score","match","election","who won",
        "today","current"
    ]

    if any(w in q for w in research_words):
        print("🧭 ROUTER → Research Node")
        return "research"

    if docs_exist and rag_context.strip():
        print("🧭 ROUTER → RAG Node")
        return "rag"

    print("🧭 ROUTER → Chat Node")
    return "chat"


# =========================
# CHAT / RAG NODE
# =========================

async def chat_node(llm, user_input, memory, rag_context):

    print("💬 Chat Node")

    current_datetime = get_current_time()

    system_prompt = f"""
You are a helpful AI assistant.

Current datetime: {current_datetime}

Guidelines:
- Answer clearly and concisely
- Use structured bullets if needed
- Do not hallucinate
- If unsure → say you are unsure
"""

    messages = [("system", system_prompt)]

    if rag_context:
        messages.append(("system", f"Relevant Context:\n{rag_context[:1500]}"))

    for m in memory:
        role = "human" if m["role"]=="user" else "ai"
        messages.append((role, m["content"]))

    messages.append(("human","{input}"))

    prompt = ChatPromptTemplate.from_messages(messages)

    res = await (prompt | llm).ainvoke({"input":user_input})

    return clean_output(res.content)[:4000]


# =========================
# PLANNER NODE
# =========================

async def planner_node(llm, user_input):

    print("🧠 Planner Node")

    current_datetime = get_current_time()

    prompt = f"""
You are an expert research planner.

Current datetime: {current_datetime}

Break the question into MAXIMUM 3 focused web search queries.

Rules:
- Queries must be short
- Queries must retrieve factual information
- Avoid generic wording
- Return ONLY JSON list format

Example:
[
  {{ "query": "latest AI model releases 2026" }},
  {{ "query": "recent OpenAI announcements" }}
]

User Question:
{user_input}
"""

    res = await llm.ainvoke(prompt)

    try:
        plan = json.loads(res.content)
        if not isinstance(plan, list):
            raise Exception()
    except:
        plan = [{"query": user_input}]

    return plan[:3]


# =========================
# RESEARCH NODE
# =========================
async def research_node(llm, user_input):

    print("🔍 Research Mode")

    client = MultiServerMCPClient({
        "weather": {
            "url":"http://localhost:8001/mcp",
            "transport":"http"
        },
        "tavily": {
            "url":"http://localhost:8002/mcp",
            "transport":"http"
        }
    })

    tools = await client.get_tools()

    # find tavily tool
    tavily_tool = None
    for t in tools:
        if "tavily" in t.name.lower():
            tavily_tool = t
            break

    if tavily_tool is None:
        return "Tavily tool not available."

    # ⭐ PLAN
    plan = await planner_node(llm, user_input)

    observations = []

    # ⭐ DIRECT TOOL EXECUTION
    for step in plan:

        query = step.get("query", user_input)

        try:
            tool_result = await tavily_tool.ainvoke({
                "query": query,
                "max_results": 5
            })

            observations.append(str(tool_result)[:3000])

        except Exception as e:
            observations.append(f"Tool error: {str(e)}")

    # ⭐ FINAL SYNTHESIS
    current_datetime = get_current_time()

    final_prompt = f"""
You are a real-time research analyst.

Current datetime: {current_datetime}

User Question:
{user_input}

Verified Research Data:
{observations}

Instructions:
- Use ONLY the research data
- If weather → give temperature + condition + short forecast
- If news → give latest developments
- Do NOT fabricate information
- Structure answer with bullets
- Maximum 500 words
"""

    final_res = await llm.ainvoke(final_prompt)

    answer = clean_output(final_res.content)

    return answer[:4500]


# =========================
# MAIN
# =========================

async def run_deep_agent(user_prompt: str, session_id="default"):

    llm = get_llm()
    memory = get_memory(session_id)

    docs_exist = bool(get_available_documents(session_id))
    rag_context = search_rag(user_prompt, session_id) if docs_exist else ""

    route = smart_route(user_prompt, rag_context, docs_exist)

    add_to_memory(session_id,"user",user_prompt)

    if route=="research":
        result = await research_node(llm,user_prompt)

    elif route=="rag":
        result = await chat_node(llm,user_prompt,memory,rag_context)

    else:
        result = await chat_node(llm,user_prompt,memory,"")

    add_to_memory(session_id,"assistant",result)
    trim_memory(session_id)

    return result