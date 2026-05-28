from __future__ import annotations

import json

from langchain_core.tools import tool

from utils.k8s_checks import (
    estimate_hpa_replicas_value,
    review_manifest_yaml_text,
    summarize_kubectl_events_text,
)


@tool
def estimate_hpa_replicas(
    current_replicas: int,
    current_cpu_percent: float,
    target_cpu_percent: float,
    min_replicas: int = 1,
    max_replicas: int = 10,
) -> str:
    """Estimate Kubernetes HPA replica count from current CPU and target CPU.

    Use this when the user asks how many replicas are needed, whether HPA will
    scale up/down, or how CPU utilization changes replica count.
    """

    try:
        result = estimate_hpa_replicas_value(
            current_replicas,
            current_cpu_percent,
            target_cpu_percent,
            min_replicas,
            max_replicas,
        )
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as exc:
        return f"계산 입력 오류: {exc}"


@tool
def review_k8s_manifest(manifest_yaml: str) -> str:
    """Review Kubernetes YAML for operations risks.

    Use this when the user pastes a Deployment, Pod, Service, or similar YAML
    and asks whether it is safe, production-ready, or missing best practices.
    """

    return review_manifest_yaml_text(manifest_yaml)


@tool
def summarize_kubectl_events(events_text: str) -> str:
    """Summarize kubectl describe/get events output and suggest next commands.

    Use this when the user provides event logs containing messages such as
    CrashLoopBackOff, ImagePullBackOff, FailedScheduling, OOMKilled, or probe
    failures.
    """

    result = summarize_kubectl_events_text(events_text)
    return json.dumps(result, ensure_ascii=False, indent=2)


@tool
def search_kubernetes_docs(question: str, top_k: int = 4) -> str:
    """Search Kubernetes official docs JSON and answer with grounded sources.

    Use this before answering troubleshooting questions about CrashLoopBackOff,
    probe behavior, restarts, rollout failures, Pending pods, workload behavior,
    or when the user needs official Kubernetes documentation, sources,
    ConfigMap/Secret, Service, Ingress, and other workload concepts.
    """

    try:
        from rag.rag_chain import answer_with_sources

        return answer_with_sources(question, top_k=top_k)
    except Exception as exc:
        return (
            "RAG 검색 도구를 실행하지 못했습니다. "
            "먼저 `uv run python scripts/collect_kubernetes_docs.py`로 JSON을 만들고 "
            "`uv run python -m rag.ingest`로 FAISS 인덱스를 만든 뒤 API 키를 확인하세요. "
            f"원인: {exc}"
        )


K8S_TOOLS = [
    estimate_hpa_replicas,
    review_k8s_manifest,
    summarize_kubectl_events,
    search_kubernetes_docs,
]
