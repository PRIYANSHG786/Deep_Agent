import re
import uuid
import streamlit as st


def clean_title(title: str):
            if not title:
                return ""
            title = re.sub(r"<think>.*?</think>", "", title, flags=re.DOTALL)
            bad_words = ["think", "analysis", "reasoning", "thought", "title:"]
            title = title.strip()
            for w in bad_words:
                if title.lower().startswith(w):
                    title = title.split("\n")[-1]
            title = title.replace("\n", " ").replace(":", "")
            words = title.split()
            title = " ".join(words[:6])
            if len(title) > 40:
                title = title[:40]
            return title.strip()

def generate_chat_title(llm, user_prompt: str):
            prompt = f"""
Generate a short chat title.
User message:
{user_prompt}
Rules:
- Maximum 5 words
- No punctuation
- Do NOT include reasoning
- Do NOT include <think> tags
- Return ONLY the title text
"""
            try:
                res = llm.invoke(prompt)
                raw_title = res.content
                title = clean_title(raw_title)
                if not title:
                    raise Exception("empty title")
                return title
            except:
                clean = user_prompt.strip().replace("\n", " ")
                return clean[:35] + "..." if len(clean) > 35 else clean

def create_new_chat(user_prompt: str = None):
    cid = str(uuid.uuid4())

    title = "New Chat"

    # Only generate title if prompt is available
    if user_prompt:
        try:
            llm = get_llm()
            title = generate_chat_title(llm, user_prompt)
        except:
            clean = user_prompt.strip().replace("\n", " ")
            title = clean[:35] + "..." if len(clean) > 35 else clean

    st.session_state.chats[cid] = {
        "session_id": cid,
        "messages": [],
        "title": title,
        "doc_uploaded": False,
        "last_uploaded_file": None,
    }

    st.session_state.current_chat = cid