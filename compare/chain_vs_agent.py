from __future__ import annotations

import time
from dataclasses import dataclass

from agent.react_agent import run_agent_once
from rag.rag_chain import answer_with_sources


@dataclass
class CompareCase:
    question: str
    expected_better: str
    reason: str


COMPARE_CASES = [
    CompareCase(
        "공식 문서 기준으로 ConfigMap과 Secret은 언제 나눠 써야 해? Sources도 확인하고 싶어.",
        "RAG Chain",
        "공식 문서 근거가 중요한 개념 비교 질문이다.",
    ),
    CompareCase(
        "Pod가 CrashLoopBackOff이고 livenessProbe를 방금 추가했어. 무엇부터 볼까?",
        "Agent",
        "문서 검색과 이벤트/원인 추론이 함께 필요하다.",
    ),
    CompareCase(
        "현재 replica 2개, CPU 130%, target 65%, max 6이면 HPA는 몇 개를 권장해?",
        "Agent",
        "계산 도구가 필요한 숫자 질문이다.",
    ),
    CompareCase(
        """이 YAML에서 운영 전에 위험한 부분을 찾아줘.

apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
spec:
  replicas: 2
  template:
    spec:
      containers:
      - name: api
        image: demo-api:latest
        ports:
        - containerPort: 8080
""",
        "Agent",
        "manifest 리뷰 도구가 필요한 입력이다.",
    ),
    CompareCase(
        "Service와 Ingress 차이를 초보자에게 설명해줘.",
        "RAG Chain",
        "고정 RAG만으로도 충분한 개념 설명이다.",
    ),
    CompareCase(
        """다음 kubectl 이벤트를 보고 무엇을 확인해야 하는지 정리해줘.

Warning FailedScheduling 0/3 nodes are available: Insufficient cpu
Warning BackOff Back-off restarting failed container api
Warning Unhealthy Liveness probe failed: HTTP probe failed with statuscode: 500
""",
        "Agent",
        "이벤트 패턴 요약 도구가 필요한 로그 분석 질문이다.",
    ),
]


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def run_comparison() -> None:
    for case in COMPARE_CASES:
        print("\n===", case.question, "===")

        t0 = time.perf_counter()
        rag_answer = answer_with_sources(case.question)
        rag_time = time.perf_counter() - t0

        t1 = time.perf_counter()
        agent_result = run_agent_once(case.question, thread_id="compare")
        agent_time = time.perf_counter() - t1

        print("[RAG]")
        print("time:", round(rag_time, 2), "sec")
        print("tokens_est:", estimate_tokens(rag_answer))
        print(rag_answer[:500])

        print("\n[Agent]")
        print("time:", round(agent_time, 2), "sec")
        print("tokens_est:", estimate_tokens(agent_result["answer"]))
        print("tool_calls:", len([x for x in agent_result["trace"] if x.startswith("AI called")]))
        print(agent_result["answer"][:500])
        print("trace:", agent_result["trace"])

        print("\n[analysis]")
        print("expected_better:", case.expected_better)
        print("reason:", case.reason)


if __name__ == "__main__":
    run_comparison()
