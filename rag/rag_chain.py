from __future__ import annotations

from pathlib import Path

from langchain_community.vectorstores import FAISS
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from prompts.templates import RAG_ANSWER_PROMPT
from rag.ingest import DEFAULT_INDEX_PATH
from settings import get_chat_model_name, get_embedding_model_name


def _format_docs(docs) -> str:
    blocks = []
    for i, doc in enumerate(docs, start=1):
        title = doc.metadata.get("title", "Kubernetes docs")
        category = doc.metadata.get("category", "docs")
        source = doc.metadata.get("source", "https://kubernetes.io/docs/")
        blocks.append(
            f"[{i}] title={title}\ncategory={category}\nsource={source}\n{doc.page_content}"
        )
    return "\n\n---\n\n".join(blocks)


def load_vector_store(index_path: Path = DEFAULT_INDEX_PATH) -> FAISS:
    embeddings = OpenAIEmbeddings(model=get_embedding_model_name())
    return FAISS.load_local(
        str(index_path),
        embeddings,
        allow_dangerous_deserialization=True,
    )


def create_rag_chain(
    index_path: Path = DEFAULT_INDEX_PATH,
    top_k: int = 4,
    model: ChatOpenAI | None = None,
):
    """Create a retriever -> prompt -> model LCEL chain."""

    vector_store = load_vector_store(index_path)
    retriever = vector_store.as_retriever(search_kwargs={"k": top_k})
    chat_model = model or ChatOpenAI(
        model=get_chat_model_name(),
        temperature=0,
    )

    return (
        {
            "context": retriever | _format_docs,
            "question": RunnablePassthrough(),
        }
        | RAG_ANSWER_PROMPT
        | chat_model
        | StrOutputParser()
    )


def answer_with_sources(question: str, top_k: int = 4) -> str:
    vector_store = load_vector_store()
    docs = vector_store.similarity_search(question, k=top_k)
    context = _format_docs(docs)

    model = ChatOpenAI(
        model=get_chat_model_name(),
        temperature=0,
    )
    chain = RAG_ANSWER_PROMPT | model | StrOutputParser()
    answer = chain.invoke({"question": question, "context": context})

    source_lines = []
    for i, doc in enumerate(docs, start=1):
        title = doc.metadata.get("title", "Kubernetes docs")
        source = doc.metadata.get("source", "https://kubernetes.io/docs/")
        source_lines.append(f"{i}. {title} - {source}")
    return answer + "\n\nSources:\n" + "\n".join(source_lines)
