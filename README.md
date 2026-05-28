# Kubernetes RAG + ReAct Agent

11주차에 만들었던 Kubernetes 공식 문서 기반 RAG 챗봇을 확장한 개인 과제 프로젝트입니다. 이전 프로젝트가 "문서를 검색하고 답변을 생성하는 RAG"였다면, 이번 프로젝트는 LangChain LCEL Chain과 LangGraph ReAct Agent를 사용해 질문 유형에 따라 필요한 도구를 스스로 고르는 구조입니다.

## 주요 구성

- `prompts/`: 재사용 가능한 ChatPromptTemplate과 few-shot 예시
- `chains/`: LCEL 기본 체인과 Sequential Chain
- `rag/`: TextLoader 기반 JSON 적재, RecursiveCharacterTextSplitter, FAISS 기반 RAG
- `tools/`: `@tool` 데코레이터 기반 Kubernetes 도구
- `agent/`: `langgraph.prebuilt.create_react_agent` 기반 ReAct Agent
- `compare/`: 같은 질문에 대한 fixed RAG Chain과 Agent 비교
- `ui/`: Streamlit 데모 UI
- `data/processed/kubernetes_docs.json`: Kubernetes 공식 문서에서 수집한 JSON 데이터셋

## Custom Tools

| Tool | 역할 |
|---|---|
| `search_kubernetes_docs` | Kubernetes 공식 문서 JSON 기반 RAG 검색과 근거 기반 답변 |
| `estimate_hpa_replicas` | 현재 CPU 사용률과 target 기준으로 HPA replica 수 추정 |
| `review_k8s_manifest` | Deployment/Pod/Service YAML의 운영 위험 점검 |
| `summarize_kubectl_events` | kubectl 이벤트 로그에서 장애 신호와 다음 명령 추출 |

## 모델 선택

- Chat model: `gpt-4.1-mini`
- Embedding model: `text-embedding-3-small`
- Vector store: FAISS

기술 문서 기반 답변에서는 일관성이 중요하므로 기본 temperature는 0으로 설정했습니다.

## 실행 방법

```bash
uv sync
copy .env.example .env
```

`.env`에는 기본적으로 OpenAI API 키만 입력하면 로컬에서 실행할 수 있습니다.
프로젝트 루트의 `.env` 값이 터미널에 이미 설정된 같은 이름의 환경 변수보다 우선 적용되도록 구성했습니다. 다른 프로젝트에서 쓰던 `OPENAI_MODEL` 값이 남아 있어도 이 파일에 적힌 모델 기준으로 실행됩니다.

| 변수 | 필수 여부 | 설명 |
|---|---|---|
| `OPENAI_API_KEY` | 필수 | Chat model과 embedding model을 호출하기 위한 OpenAI API 키입니다. |
| `OPENAI_MODEL` | 선택 | 답변 생성에 사용할 모델입니다. 기본값은 `gpt-4.1-mini`입니다. |
| `OPENAI_EMBEDDING_MODEL` | 선택 | RAG 인덱스 생성에 사용할 임베딩 모델입니다. 기본값은 `text-embedding-3-small`입니다. |

환경 변수 설정이 끝나면 Kubernetes 공식 문서를 JSON으로 수집합니다. 기본 데이터 파일은 `data/processed/kubernetes_docs.json`이며, 구조는 레퍼런스 프로젝트처럼 `id`, `title`, `category`, `source`, `text` 필드로 구성됩니다.

```bash
uv run python scripts/collect_kubernetes_docs.py
```

이미 JSON 파일이 있다면 바로 인덱스를 만들 수 있습니다.

```bash
uv run python -m rag.ingest
```

```bash
uv run python -m rag.ingest --min-chunks 100
```

기본 LCEL 체인:

```bash
uv run python -m chains.basic_chains
```

Sequential Chain:

```bash
uv run python -m chains.sequential_chain
```

Agent:

```bash
uv run python -m agent.react_agent
```

Chain vs Agent 비교:

```bash
uv run python -m compare.chain_vs_agent
```

Streamlit UI:

```bash
uv run streamlit run ui/streamlit_app.py
```
