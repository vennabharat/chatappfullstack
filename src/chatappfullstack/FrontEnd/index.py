import json
import os
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

import streamlit as st


BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")
CHAT_API_URL = f"{BACKEND_URL}/chat"


def get_ai_response(user_query: str) -> str:
    query_string = urlencode({"userQuery": user_query})
    with urlopen(f"{CHAT_API_URL}?{query_string}", timeout=60) as response:
        result = json.loads(response.read().decode("utf-8"))

    if not isinstance(result, str):
        raise ValueError("The chat API returned an unexpected response.")
    return result


st.title("Chat-automated")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "processing" not in st.session_state:
    st.session_state.processing = False
if "pending_query" not in st.session_state:
    st.session_state.pending_query = None
if "chat_error" not in st.session_state:
    st.session_state.chat_error = None

for message in st.session_state.messages:
    streamlit_role = "user" if message["role"] == "You" else "assistant"
    with st.chat_message(streamlit_role):
        st.markdown(f"**{message['role']}**")
        st.markdown(message["content"])

if st.session_state.chat_error:
    st.error(st.session_state.chat_error)

prompt = st.chat_input(
    "Type your message...",
    disabled=st.session_state.processing,
)

if prompt:
    st.session_state.messages.append({"role": "You", "content": prompt})
    st.session_state.pending_query = prompt
    st.session_state.processing = True
    st.session_state.chat_error = None
    st.rerun()

if st.session_state.processing and st.session_state.pending_query:
    try:
        with st.chat_message("assistant"):
            st.markdown("**AI**")
            with st.spinner("AI is thinking..."):
                answer = get_ai_response(st.session_state.pending_query)
                st.session_state.messages.append({"role": "AI", "content": answer})
    except (URLError, TimeoutError, ValueError) as error:
        st.session_state.chat_error = f"Could not get an AI response: {error}"
    finally:
        st.session_state.processing = False
        st.session_state.pending_query = None

    st.rerun()
