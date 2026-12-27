import os

import httpx
import streamlit as st

API_URL = os.getenv("CHAT_API_URL", "http://127.0.0.1:8000/chat")
API_TIMEOUT_SECONDS = 60


def fetch_ai_response(prompt: str) -> str:
    if not API_URL:
        raise RuntimeError("CHAT_API_URL is not configured.")

    response = httpx.get(
        API_URL,
        params={"query": prompt},
        timeout=API_TIMEOUT_SECONDS,
    )
    response.raise_for_status()

    data = response.json()
    if isinstance(data, str):
        return data
    if isinstance(data, dict):
        return str(data.get("response") or data.get("detail") or data)
    return str(data)


def error_message(error: Exception) -> str:
    if isinstance(error, httpx.TimeoutException):
        message = "The chat service took too long to respond. Please try again."
    elif isinstance(error, httpx.HTTPStatusError):
        message = f"The chat service returned an error (HTTP {error.response.status_code})."
    elif isinstance(error, httpx.RequestError):
        message = "Could not connect to the chat service. Make sure the API server is running."
    else:
        message = str(error) or error.__class__.__name__

    return f"Error: {message}"

st.title("Chat Application")
st.caption("A simple chat demo")

if "messages" not in st.session_state:
    st.session_state.messages = []

prompt = st.chat_input("Type your message...", submit_mode="disable")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt:
    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        response_placeholder.markdown("Thinking...")

        try:
            answer = fetch_ai_response(prompt)
        except Exception as error:  # noqa: BLE001
            answer = error_message(error)

        response_placeholder.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
