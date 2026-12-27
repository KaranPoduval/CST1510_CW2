"""
views/ask_ai.py - chat with an AI about the earthquake data.

ask_ai() in app_model/ai.py sends the AI a short summary of the data with each question, not the whole table.
"""

import os

import streamlit as st

from app_model.ai import AI_PROVIDER, ask_ai
from app_model.quakes import load_quakes, stop_if_empty


def find_api_key():
    """Get the API key without ever writing it in the code. Returns None if there isn't one."""
    key = os.environ.get("AI_API_KEY") # An environment variable, set on the computer itself
    if key:
        return key
    try:
        return st.secrets["AI_API_KEY"] # Comes from .streamlit/secrets.toml, which isn't uploaded to GitHub
    except Exception: # No secrets file, or no key in it
        return None


def show_missing_key_help():
    """Tell the user how to add a key."""
    st.info(
        "This page needs an API key.\n\n"
        "1. Get a free key at console.groq.com (or use an OpenAI key).\n"
        "2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.\n"
        "3. Paste your key in it, then restart the app."
    )


def show_chat_history():
    """Show every message so far, since each rerun starts with a blank page."""
    for message in st.session_state["chat"]:
        with st.chat_message(message["role"]): # The role is "user" or "assistant", which picks the icon
            st.write(message["content"])


def answer_question(question, quakes, api_key):
    """Show the question, ask the AI, show its answer, and add both to the chat."""
    with st.chat_message("user"):
        st.write(question)
    with st.spinner("Thinking..."):
        answer = ask_ai(question, quakes, api_key, st.session_state["chat"]) # Sends the old messages too, for follow-ups
    with st.chat_message("assistant"):
        st.write(answer)
    st.session_state["chat"].append({"role": "user", "content": question})
    st.session_state["chat"].append({"role": "assistant", "content": answer})


def main():
    st.title("Ask AI about the earthquakes")
    st.caption(f"Provider: {AI_PROVIDER}")

    api_key = find_api_key()
    if not api_key:
        show_missing_key_help()
        st.stop()
    quakes = load_quakes()
    stop_if_empty(quakes)

    if "chat" not in st.session_state: # First time opening the page
        st.session_state["chat"] = []
    if st.session_state["chat"] and st.button("Clear chat"):
        st.session_state["chat"] = []

    show_chat_history()
    question = st.chat_input("e.g. How strong was the biggest earthquake?") # None until something is typed
    if question:
        answer_question(question, quakes, api_key)


main()
