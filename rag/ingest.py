from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from settings import get_embedding_model_name


DEFAULT_DATA_PATH = Path("data/processed/kubernetes_docs.json")
DEFAULT_INDEX_PATH = Path("vector_store/faiss_k8s")
DEFAULT_MIN_CHUNKS = 100


def _row_to_document(row: dict[str, Any]) -> Document:
    required = {"id", "title", "category", "source", "text"}
    missing = required - set(row)
    if missing:
        raise ValueError(f"JSON row is missing required keys: {sorted(missing)}")

    text = str(row["text"]).strip()
    if not text:
        raise ValueError(f"JSON row {row.get('id', '<unknown>')} has empty text.")

    title = str(row["title"]).strip()
    metadata = {
        "id": str(row["id"]),
        "title": title,
        "category": str(row["category"]),
        "source": str(row["source"]),
    }
    page_content = f"Title: {title}\nCategory: {metadata['category']}\n\n{text}"
    return Document(page_content=page_content, metadata=metadata)


def load_json_documents(data_path: Path = DEFAULT_DATA_PATH) -> list[Document]:
    if not data_path.exists():
        raise FileNotFoundError(
            f"{data_path} 파일이 없습니다. "
            "`uv run python scripts/collect_kubernetes_docs.py`로 공식 문서 JSON을 먼저 생성하세요."
        )

    loader = TextLoader(str(data_path), encoding="utf-8")
    loaded = loader.load()
    rows = json.loads(loaded[0].page_content)
    if not isinstance(rows, list):
        raise ValueError("Kubernetes docs JSON must be a list of document rows.")
    return [_row_to_document(row) for row in rows]


def load_and_split(data_path: Path = DEFAULT_DATA_PATH):
    documents = load_json_documents(data_path)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=900,
        chunk_overlap=120,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(documents)
    for index, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = f"{chunk.metadata.get('id', 'k8s-doc')}:{index:04d}"
    return chunks


def build_index(
    data_path: Path = DEFAULT_DATA_PATH,
    index_path: Path = DEFAULT_INDEX_PATH,
    min_chunks: int = DEFAULT_MIN_CHUNKS,
) -> int:
    chunks = load_and_split(data_path)

    if len(chunks) < min_chunks:
        raise ValueError(
            f"RAG index requires at least {min_chunks} chunks, but only {len(chunks)} were made."
        )

    embeddings = OpenAIEmbeddings(model=get_embedding_model_name())
    index_path.parent.mkdir(parents=True, exist_ok=True)
    vector_store = FAISS.from_documents(chunks, embeddings)
    vector_store.save_local(str(index_path))
    return len(chunks)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the Kubernetes FAISS index.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_INDEX_PATH)
    parser.add_argument(
        "--min-chunks",
        type=int,
        default=DEFAULT_MIN_CHUNKS,
        help="Assignment requirement guard. The index build fails below this count.",
    )
    args = parser.parse_args()

    count = build_index(args.data, args.out, min_chunks=args.min_chunks)
    print(
        f"Built FAISS index at {args.out} with {count} chunks "
        f"(minimum required: {args.min_chunks})."
    )


if __name__ == "__main__":
    main()
