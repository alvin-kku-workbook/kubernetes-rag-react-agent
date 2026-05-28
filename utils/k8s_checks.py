from __future__ import annotations

import json
import math
from typing import Any


def estimate_hpa_replicas_value(
    current_replicas: int,
    current_cpu_percent: float,
    target_cpu_percent: float,
    min_replicas: int = 1,
    max_replicas: int = 10,
) -> dict[str, Any]:
    """Estimate HPA replicas using the standard current/target ratio idea."""

    if current_replicas < 1:
        raise ValueError("current_replicas must be at least 1")
    if target_cpu_percent <= 0:
        raise ValueError("target_cpu_percent must be greater than 0")
    if min_replicas < 1 or max_replicas < min_replicas:
        raise ValueError("replica bounds are invalid")

    raw = current_replicas * (current_cpu_percent / target_cpu_percent)
    recommended = math.ceil(raw)
    bounded = max(min_replicas, min(max_replicas, recommended))

    return {
        "current_replicas": current_replicas,
        "current_cpu_percent": current_cpu_percent,
        "target_cpu_percent": target_cpu_percent,
        "raw_recommendation": raw,
        "recommended_replicas": bounded,
        "note": "HPA also uses stabilization windows and metrics freshness, so this is an estimate.",
    }


def summarize_kubectl_events_text(events_text: str) -> dict[str, Any]:
    """Extract a simple incident summary from copied kubectl event text."""

    text = events_text.lower()
    signals = []

    known_patterns = {
        "crashloopbackoff": "컨테이너가 반복적으로 재시작되고 있음",
        "imagepullbackoff": "이미지 pull 실패 가능성",
        "errimagepull": "이미지 이름, 태그, registry 인증 문제 가능성",
        "failedscheduling": "스케줄링 실패: 자원 부족이나 node 조건 문제 가능성",
        "oomkilled": "메모리 제한 초과로 종료되었을 가능성",
        "readiness probe failed": "readinessProbe 실패로 Service 트래픽 제외 가능성",
        "liveness probe failed": "livenessProbe 실패로 컨테이너 재시작 가능성",
        "insufficient cpu": "노드 CPU 요청량 부족",
        "insufficient memory": "노드 메모리 요청량 부족",
    }

    for key, meaning in known_patterns.items():
        if key in text:
            signals.append({"pattern": key, "meaning": meaning})

    warning_count = sum(1 for line in events_text.splitlines() if "Warning" in line)
    normal_count = sum(1 for line in events_text.splitlines() if "Normal" in line)

    return {
        "warning_count": warning_count,
        "normal_count": normal_count,
        "signals": signals,
        "next_commands": [
            "kubectl describe pod <pod>",
            "kubectl logs <pod> --previous",
            "kubectl get events --sort-by=.lastTimestamp",
        ],
    }


def review_manifest_object(obj: dict[str, Any]) -> list[dict[str, str]]:
    """Return simple Kubernetes manifest findings for one YAML object."""

    findings: list[dict[str, str]] = []
    kind = obj.get("kind", "Unknown")
    spec = obj.get("spec", {}) or {}

    pod_spec = spec.get("template", {}).get("spec", spec)
    containers = pod_spec.get("containers", []) or []

    for container in containers:
        name = container.get("name", "<unnamed>")
        image = container.get("image", "")
        resources = container.get("resources", {}) or {}

        if image.endswith(":latest") or ":" not in image:
            findings.append(
                {
                    "severity": "medium",
                    "item": f"{kind}/{name} image tag",
                    "reason": "latest 또는 태그 없는 이미지는 배포 재현성이 낮다.",
                    "suggestion": "불변 버전 태그나 digest를 사용한다.",
                }
            )

        if "requests" not in resources:
            findings.append(
                {
                    "severity": "high",
                    "item": f"{kind}/{name} resources.requests",
                    "reason": "requests가 없으면 스케줄러가 필요한 자원을 정확히 판단하기 어렵다.",
                    "suggestion": "cpu와 memory requests를 실제 사용량 기준으로 지정한다.",
                }
            )

        if "limits" not in resources:
            findings.append(
                {
                    "severity": "medium",
                    "item": f"{kind}/{name} resources.limits",
                    "reason": "limits가 없으면 장애 시 자원 사용량이 커질 수 있다.",
                    "suggestion": "memory limit부터 보수적으로 지정한다.",
                }
            )

        if "readinessProbe" not in container:
            findings.append(
                {
                    "severity": "medium",
                    "item": f"{kind}/{name} readinessProbe",
                    "reason": "준비되지 않은 Pod가 Service 트래픽을 받을 수 있다.",
                    "suggestion": "HTTP, TCP, exec 중 서비스에 맞는 readinessProbe를 추가한다.",
                }
            )

        if "livenessProbe" not in container:
            findings.append(
                {
                    "severity": "low",
                    "item": f"{kind}/{name} livenessProbe",
                    "reason": "멈춘 프로세스를 자동 복구하기 어렵다.",
                    "suggestion": "장애 복구가 필요한 장기 실행 서비스라면 livenessProbe를 검토한다.",
                }
            )

        security_context = container.get("securityContext", {}) or {}
        if security_context.get("privileged") is True:
            findings.append(
                {
                    "severity": "high",
                    "item": f"{kind}/{name} privileged",
                    "reason": "privileged 컨테이너는 호스트 권한 노출 위험이 크다.",
                    "suggestion": "정말 필요한 경우가 아니라면 privileged를 제거한다.",
                }
            )

    if kind == "Service" and spec.get("type") == "NodePort":
        findings.append(
            {
                "severity": "medium",
                "item": "Service type NodePort",
                "reason": "NodePort는 노드 포트를 직접 노출하므로 운영 환경에서 관리 부담이 있다.",
                "suggestion": "Ingress 또는 LoadBalancer 사용 가능성을 검토한다.",
            }
        )

    return findings


def review_manifest_yaml_text(manifest_yaml: str) -> str:
    """Review YAML text and return JSON text.

    PyYAML is imported inside the function so syntax checks can run even before
    dependencies are installed.
    """

    try:
        import yaml
    except ImportError as exc:
        return json.dumps(
            {
                "error": "PyYAML is not installed.",
                "detail": str(exc),
                "hint": "Run: uv sync",
            },
            ensure_ascii=False,
            indent=2,
        )

    try:
        objects = [obj for obj in yaml.safe_load_all(manifest_yaml) if obj]
    except Exception as exc:
        return json.dumps(
            {
                "error": "YAML parsing failed.",
                "detail": str(exc),
            },
            ensure_ascii=False,
            indent=2,
        )

    findings: list[dict[str, str]] = []
    for obj in objects:
        if isinstance(obj, dict):
            findings.extend(review_manifest_object(obj))

    result = {
        "object_count": len(objects),
        "finding_count": len(findings),
        "findings": findings,
        "summary": "위험 항목이 없습니다." if not findings else "운영 전 점검할 항목이 있습니다.",
    }
    return json.dumps(result, ensure_ascii=False, indent=2)
