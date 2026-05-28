from __future__ import annotations

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.runnables import RunnableLambda, RunnablePassthrough

from chains.basic_chains import create_router_chain, get_chat_model
from prompts.templates import INCIDENT_REPORT_PROMPT
from rag.rag_chain import create_rag_chain
from schemas import IncidentReport


def create_incident_workflow(model=None):
    chat_model = model or get_chat_model()
    parser = PydanticOutputParser(pydantic_object=IncidentReport)

    workflow = (
        RunnablePassthrough.assign(
            route=create_router_chain(chat_model),
            rag_answer=RunnableLambda(lambda x: x["question"])
            | create_rag_chain(model=chat_model),
        )
        | INCIDENT_REPORT_PROMPT.partial(
            format_instructions=parser.get_format_instructions()
        )
        | chat_model
        | parser
    )
    return workflow


def demo_incident_workflow() -> None:
    workflow = create_incident_workflow()
    result = workflow.invoke(
        {
            "question": "Deployment를 배포했는데 Pod가 Pending이고 Insufficient cpu 이벤트가 나와. 어떻게 확인해야 해?"
        }
    )
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    demo_incident_workflow()

