"""Few-shot examples used by the Kubernetes incident prompt."""

INCIDENT_FEW_SHOT_EXAMPLES = [
    {
        "question": "Pod가 CrashLoopBackOff 상태이고 최근에 livenessProbe를 추가했어.",
        "answer": {
            "summary": "컨테이너가 시작은 되지만 반복적으로 재시작되는 상황이다.",
            "likely_causes": [
                "livenessProbe가 너무 빨리 실행되어 정상 기동 전 컨테이너를 죽임",
                "애플리케이션이 필요한 환경 변수나 Secret을 읽지 못함",
            ],
            "checks_to_run": [
                "kubectl describe pod <pod>",
                "kubectl logs <pod> --previous",
                "probe path와 initialDelaySeconds 확인",
            ],
            "recommended_actions": [
                "startupProbe를 추가하거나 livenessProbe initialDelaySeconds를 늘린다.",
                "환경 변수와 Secret mount 여부를 확인한다.",
            ],
            "risk_level": "medium",
            "source_notes": ["Kubernetes probes 문서", "Pod troubleshooting 문서"],
        },
    },
    {
        "question": "새 Deployment가 Pending이고 이벤트에 Insufficient cpu가 나와.",
        "answer": {
            "summary": "스케줄러가 현재 노드 자원으로 Pod를 배치하지 못하는 상황이다.",
            "likely_causes": [
                "requests.cpu가 클러스터의 남은 CPU보다 큼",
                "nodeSelector, affinity, taint/toleration 조건이 너무 좁음",
            ],
            "checks_to_run": [
                "kubectl describe pod <pod>",
                "kubectl top nodes",
                "Deployment의 resources.requests와 scheduling 조건 확인",
            ],
            "recommended_actions": [
                "requests 값을 실제 사용량에 맞게 조정한다.",
                "노드를 증설하거나 HPA/Cluster Autoscaler 조건을 검토한다.",
            ],
            "risk_level": "high",
            "source_notes": ["Scheduling 문서", "Resource requests guide"],
        },
    },
]
