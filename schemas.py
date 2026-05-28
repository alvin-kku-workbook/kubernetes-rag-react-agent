from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class K8sQuestionRoute(BaseModel):

    intent: Literal[
        "concept",
        "troubleshooting",
        "manifest_review",
        "calculation",
        "general",
    ] = Field(description="Main user intent.")
    namespace: Literal[
        "k8s_concepts",
        "k8s_tasks",
        "k8s_troubleshooting",
        "k8s_manifests",
    ] = Field(description="Most relevant knowledge namespace.")
    needs_rag: bool = Field(description="Whether official Kubernetes docs are needed.")
    needs_calculation: bool = Field(description="Whether numeric calculation is needed.")
    reason: str = Field(description="Short explanation of the routing decision.")


class ManifestFinding(BaseModel):
    severity: Literal["low", "medium", "high"]
    item: str
    reason: str
    suggestion: str


class ManifestReview(BaseModel):
    summary: str
    findings: list[ManifestFinding]
    safer_next_step: str


class IncidentReport(BaseModel):
    summary: str
    likely_causes: list[str]
    checks_to_run: list[str]
    recommended_actions: list[str]
    risk_level: Literal["low", "medium", "high"]
    source_notes: list[str]
