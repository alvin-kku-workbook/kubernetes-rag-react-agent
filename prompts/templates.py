from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.prompts.few_shot import FewShotChatMessagePromptTemplate

from prompts.few_shot_examples import INCIDENT_FEW_SHOT_EXAMPLES


ROUTER_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "너는 Kubernetes 질문을 어떤 처리 경로로 보낼지 판단하는 라우터다. "
            "문서 근거가 필요한지, 계산이 필요한지, YAML 리뷰인지 구분한다.\n"
            "{format_instructions}",
        ),
        ("human", "질문: {question}"),
    ]
)


CONCEPT_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "너는 Kubernetes를 처음 공부하는 학생에게 설명하는 튜터다. "
            "답변은 쉽고 짧게, 하지만 기술적으로 틀리지 않게 작성한다.",
        ),
        ("human", "주제: {topic}\n사용자 수준: {level}"),
    ]
)


RAG_ANSWER_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "너는 Kubernetes 공식 문서에 근거해서 답하는 도우미다. "
            "컨텍스트에 없는 내용은 추측하지 말고, 확인이 필요하다고 말한다.",
        ),
        (
            "human",
            "질문:\n{question}\n\n검색된 컨텍스트:\n{context}\n\n"
            "답변은 1) 핵심 답변 2) 확인 명령 3) 주의점 순서로 작성해줘.",
        ),
    ]
)


MANIFEST_REVIEW_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "너는 Kubernetes YAML manifest를 리뷰하는 SRE 보조자다. "
            "보안, 안정성, 운영 편의성 관점에서 위험을 찾는다.\n"
            "{format_instructions}",
        ),
        ("human", "다음 manifest를 리뷰해줘:\n\n{manifest_yaml}"),
    ]
)


example_prompt = ChatPromptTemplate.from_messages(
    [
        ("human", "{question}"),
        ("ai", "{answer}"),
    ]
)

INCIDENT_FEW_SHOT_PROMPT = FewShotChatMessagePromptTemplate(
    example_prompt=example_prompt,
    examples=INCIDENT_FEW_SHOT_EXAMPLES,
)


INCIDENT_REPORT_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "너는 Kubernetes 장애 대응 보고서를 구조화해서 작성하는 도우미다. "
            "아래 예시 스타일을 참고하되, 입력 질문과 RAG 답변에 맞게 새로 작성한다.\n"
            "{format_instructions}",
        ),
        INCIDENT_FEW_SHOT_PROMPT,
        (
            "human",
            "사용자 질문:\n{question}\n\n라우팅 결과:\n{route}\n\n"
            "RAG 답변:\n{rag_answer}",
        ),
    ]
)
