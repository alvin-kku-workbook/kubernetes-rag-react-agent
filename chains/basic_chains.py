from __future__ import annotations

from langchain_core.output_parsers import PydanticOutputParser, StrOutputParser
from langchain_openai import ChatOpenAI

from prompts.templates import CONCEPT_PROMPT, MANIFEST_REVIEW_PROMPT, ROUTER_PROMPT
from schemas import K8sQuestionRoute, ManifestReview
from settings import get_chat_model_name


def get_chat_model(temperature: float = 0.0) -> ChatOpenAI:
    return ChatOpenAI(
        model=get_chat_model_name(),
        temperature=temperature,
    )


def create_router_chain(model: ChatOpenAI | None = None):
    parser = PydanticOutputParser(pydantic_object=K8sQuestionRoute)
    prompt = ROUTER_PROMPT.partial(format_instructions=parser.get_format_instructions())
    return prompt | (model or get_chat_model()) | parser


def create_concept_chain(model: ChatOpenAI | None = None):
    return CONCEPT_PROMPT | (model or get_chat_model()) | StrOutputParser()


def create_manifest_review_chain(model: ChatOpenAI | None = None):
    parser = PydanticOutputParser(pydantic_object=ManifestReview)
    prompt = MANIFEST_REVIEW_PROMPT.partial(
        format_instructions=parser.get_format_instructions()
    )
    return prompt | (model or get_chat_model()) | parser


def demo_basic_chains() -> None:
    router = create_router_chain()
    concept = create_concept_chain()
    manifest = create_manifest_review_chain()

    print("[router]")
    print(router.invoke({"question": "Pod가 Pending인데 CPU 부족 이벤트가 나와"}))

    print("\n[concept]")
    print(concept.invoke({"topic": "Service와 Ingress 차이", "level": "beginner"}))

    print("\n[manifest]")
    sample_yaml = """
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
        image: my-api:latest
"""
    print(manifest.invoke({"manifest_yaml": sample_yaml}))


if __name__ == "__main__":
    demo_basic_chains()
