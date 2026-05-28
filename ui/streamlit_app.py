from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.react_agent import run_agent_once
from rag.rag_chain import answer_with_sources


st.set_page_config(page_title="K8s ReAct Agent", page_icon="K8s", layout="wide")

st.title("Kubernetes RAG + ReAct Agent")
st.caption("11주차 Kubernetes RAG를 Agent 도구로 확장한 데모")

mode = st.radio("Mode", ["Agent", "Fixed RAG Chain"], horizontal=True)
question = st.text_area(
    "Question",
    value="Pod가 CrashLoopBackOff이고 livenessProbe를 방금 추가했어. 무엇부터 확인해야 해?",
    height=120,
)

if st.button("Run", type="primary"):
    if mode == "Fixed RAG Chain":
        with st.spinner("Running RAG chain..."):
            st.markdown(answer_with_sources(question))
    else:
        with st.spinner("Running ReAct agent..."):
            result = run_agent_once(question)
        st.subheader("Answer")
        st.markdown(result["answer"])
        st.subheader("Tool Trace")
        if result["trace"]:
            for item in result["trace"]:
                st.code(item)
        else:
            st.info("No tool call was used.")
