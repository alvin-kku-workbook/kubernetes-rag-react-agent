from __future__ import annotations

from typing import Any

from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from settings import get_chat_model_name
from tools.custom_tools import K8S_TOOLS


SYSTEM_PROMPT = """
너는 Kubernetes 운영 학습을 돕는 ReAct Agent다.

원칙:
1. 단순 개념 질문은 도구 없이 간단히 답한다.
2. 사용자가 공식 문서 기준, 출처, 근거, Sources를 요구하거나 장애 대응 절차와 리소스 동작을 묻는 경우 search_kubernetes_docs를 사용한다.
3. CrashLoopBackOff, ImagePullBackOff, Pending, FailedScheduling, OOMKilled, livenessProbe, readinessProbe, startupProbe, restart, rollout 같은 운영 문제나 probe 관련 질문은 네가 알고 있는 지식만으로 답하지 말고 먼저 search_kubernetes_docs를 호출한다.
4. kubectl describe/get events 출력처럼 실제 이벤트 로그가 포함된 경우 summarize_kubectl_events를 사용한다.
5. CPU/HPA/replica 숫자 계산은 estimate_hpa_replicas를 사용한다.
6. YAML manifest 텍스트가 포함되면 review_k8s_manifest를 사용한다.
7. 도구 결과를 그대로 붙이지 말고, 사용자가 실행할 수 있는 다음 행동으로 정리한다.
8. 실제 클러스터를 변경하는 명령은 dry-run 또는 확인 절차를 먼저 제안한다.
"""


TOOL_REQUIRED_KEYWORDS = (
    "crashloopbackoff",
    "imagepullbackoff",
    "pending",
    "failedscheduling",
    "oomkilled",
    "livenessprobe",
    "readinessprobe",
    "startupprobe",
    "probe",
    "restart",
    "rollout",
    "back-off",
    "backoff",
)

HPA_KEYWORDS = (
    "hpa",
    "replica",
    "replicas",
    "cpu",
    "target",
    "utilization",
)

MANIFEST_KEYWORDS = (
    "apiVersion:",
    "kind:",
    "metadata:",
    "spec:",
    "containers:",
)

EVENT_LOG_KEYWORDS = (
    "kubectl 이벤트",
    "kubectl event",
    "get events",
    "warning failed",
    "warning backoff",
    "warning unhealthy",
    "normal ",
)


def _needs_hpa_tool(question: str) -> bool:
    lowered = question.lower()
    return any(keyword in lowered for keyword in HPA_KEYWORDS)


def _needs_manifest_tool(question: str) -> bool:
    return any(keyword in question for keyword in MANIFEST_KEYWORDS)


def _needs_event_tool(question: str) -> bool:
    lowered = question.lower()
    return any(keyword in lowered for keyword in EVENT_LOG_KEYWORDS)


def _needs_docs_tool(question: str) -> bool:
    lowered = question.lower()
    return any(keyword in lowered for keyword in TOOL_REQUIRED_KEYWORDS)


def _with_routing_hint(question: str) -> str:
    if _needs_hpa_tool(question) and _needs_manifest_tool(question):
        return (
            "라우팅 힌트: 이 질문은 replica/CPU 계산과 Kubernetes YAML 검토를 "
            "함께 요구합니다. 최종 답변 전에 반드시 estimate_hpa_replicas와 "
            "review_k8s_manifest 도구를 순서대로 호출하세요.\n\n"
            f"사용자 질문: {question}"
        )

    if _needs_event_tool(question):
        return (
            "라우팅 힌트: 이 질문에는 kubectl 이벤트 로그가 포함되어 있습니다. "
            "최종 답변 전에 반드시 summarize_kubectl_events 도구를 먼저 호출해서 "
            "이벤트 패턴과 다음 확인 명령을 정리하세요.\n\n"
            f"사용자 질문: {question}"
        )

    if not _needs_docs_tool(question):
        return question

    return (
        "라우팅 힌트: 이 질문은 Kubernetes 장애 대응 또는 probe 동작 질문입니다. "
        "최종 답변 전에 반드시 search_kubernetes_docs 도구를 먼저 호출해서 "
        "공식 문서 기반 근거를 확인하세요.\n\n"
        f"사용자 질문: {question}"
    )


def build_agent():
    model = ChatOpenAI(
        model=get_chat_model_name(),
        temperature=0,
    )
    memory = MemorySaver()

    # langgraph versions have used both prompt and state_modifier names.
    try:
        return create_react_agent(
            model,
            K8S_TOOLS,
            prompt=SYSTEM_PROMPT,
            checkpointer=memory,
        )
    except TypeError:
        return create_react_agent(
            model,
            K8S_TOOLS,
            state_modifier=SYSTEM_PROMPT,
            checkpointer=memory,
        )


def extract_tool_trace(result: dict[str, Any]) -> list[str]:
    trace: list[str] = []
    for message in result.get("messages", []):
        tool_calls = getattr(message, "tool_calls", None)
        if tool_calls:
            for call in tool_calls:
                trace.append(f"AI called tool: {call.get('name')} args={call.get('args')}")
        if message.__class__.__name__ == "ToolMessage":
            trace.append(f"Tool result from {message.name}: {str(message.content)[:300]}")
    return trace


def run_agent_once(question: str, thread_id: str = "demo-thread") -> dict[str, Any]:
    agent = build_agent()
    result = agent.invoke(
        {"messages": [("user", _with_routing_hint(question))]},
        config={
            "configurable": {"thread_id": thread_id},
            "recursion_limit": 10,
        },
    )
    return {
        "answer": result["messages"][-1].content,
        "trace": extract_tool_trace(result),
    }


def stream_agent(question: str, thread_id: str = "stream-demo"):
    agent = build_agent()
    for step in agent.stream(
        {"messages": [("user", _with_routing_hint(question))]},
        config={
            "configurable": {"thread_id": thread_id},
            "recursion_limit": 10,
        },
        stream_mode="values",
    ):
        yield step


if __name__ == "__main__":
    demo_questions = [
        "Pod와 Deployment 차이를 짧게 알려줘.",
        "Pod가 CrashLoopBackOff인데 어떤 순서로 확인해야 해?",
        "현재 replica 3개, CPU 92%, target 60%, max 8이면 몇 개로 늘어날까?",
    ]
    for question in demo_questions:
        print("\nQUESTION:", question)
        output = run_agent_once(question)
        print("ANSWER:", output["answer"])
        print("TRACE:")
        for line in output["trace"]:
            print("-", line)
