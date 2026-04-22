import hashlib
import json
import os
import re
from pathlib import Path

import numpy as np
from django.conf import settings
from langchain_core.embeddings import Embeddings
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_text_splitters import RecursiveCharacterTextSplitter

from blog.models import Article, Comment

RAG_DATA_DIR = Path(settings.BASE_DIR) / "data"
RAG_CORPUS_PATH = RAG_DATA_DIR / "rag_corpus.json"
RAG_CHUNKS_PATH = RAG_DATA_DIR / "rag_chunks.json"
RAG_VECTORS_PATH = RAG_DATA_DIR / "rag_vectors.npy"
RAG_MANIFEST_PATH = RAG_DATA_DIR / "rag_manifest.json"
RAG_FAISS_DIR = RAG_DATA_DIR / "faiss_index"

DEFAULT_RAG_TOP_K = 4
HASH_VECTOR_SIZE = 256


def _get_llm_config():
    api_key = (
        os.getenv("DEEPSEEK_API_KEY")
        or os.getenv("LLM_API_KEY")
        or os.getenv("OPENAI_API_KEY")
    )
    base_url = (
        os.getenv("DEEPSEEK_BASE_URL")
        or os.getenv("LLM_BASE_URL")
        or os.getenv("OPENAI_BASE_URL")
    )
    model = (
        os.getenv("DEEPSEEK_MODEL")
        or os.getenv("LLM_MODEL")
        or os.getenv("OPENAI_MODEL")
        or "deepseek-chat"
    )
    provider = "deepseek" if os.getenv("DEEPSEEK_API_KEY") else "openai_compatible"
    return {
        "api_key": api_key,
        "base_url": base_url,
        "model": model,
        "provider": provider,
    }


class HashEmbeddings(Embeddings):
    def __init__(self, dimension=HASH_VECTOR_SIZE):
        self.dimension = dimension

    def _tokenize(self, text):
        return re.findall(r"[\w\u4e00-\u9fff]+", text.lower())

    def _embed(self, text):
        vector = np.zeros(self.dimension, dtype=np.float32)
        tokens = self._tokenize(text)
        if not tokens:
            return vector.tolist()
        for token in tokens:
            index = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16) % self.dimension
            vector[index] += 1.0
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
        return vector.tolist()

    def embed_documents(self, texts):
        return [self._embed(text) for text in texts]

    def embed_query(self, text):
        return self._embed(text)

    def __call__(self, text):
        return self.embed_query(text)


def summarize_article(content, max_sentences=3):
    text = " ".join(content.split())
    if not text:
        return "暂无可总结内容。"

    sentences = [segment.strip() for segment in text.replace("。", "。|").split("|") if segment.strip()]
    if not sentences:
        return text[:120]
    return "".join(sentences[:max_sentences])[:300]


def translate_text(content, source_lang="auto", target_lang="zh"):
    preview = content.strip().replace("\n", " ")
    preview = preview[:180] + ("..." if len(preview) > 180 else "")
    return {
        "source_lang": source_lang,
        "target_lang": target_lang,
        "translated_text": f"[模拟百度翻译结果 {source_lang}->{target_lang}] {preview}",
    }


def build_rag_documents():
    articles = (
        Article.objects.filter(status=Article.Status.PUBLISHED)
        .select_related("category", "author")
        .prefetch_related("tags")
    )
    documents = []
    for article in articles:
        documents.append(
            {
                "id": article.id,
                "title": article.title,
                "slug": article.slug,
                "excerpt": article.excerpt,
                "content": article.content,
                "category": article.category.name if article.category else None,
                "tags": [tag.name for tag in article.tags.all()],
                "author": article.author.username,
                "published_at": article.published_at.isoformat() if article.published_at else None,
            }
        )
    return documents


def _build_chunk_documents(documents):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=600,
        chunk_overlap=120,
        separators=["\n## ", "\n### ", "\n", "。", "！", "？", " ", ""],
    )
    chunks = []
    for document in documents:
        source_text = "\n\n".join(
            [document["title"], document.get("excerpt") or "", document.get("content") or ""]
        ).strip()
        pieces = splitter.split_text(source_text)
        for index, piece in enumerate(pieces):
            chunks.append(
                {
                    "chunk_id": f"{document['id']}-{index}",
                    "article_id": document["id"],
                    "title": document["title"],
                    "slug": document["slug"],
                    "category": document["category"],
                    "tags": document["tags"],
                    "author": document["author"],
                    "content": piece,
                }
            )
    return chunks


def _save_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_json(path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _hash_embed_texts(texts):
    embeddings = HashEmbeddings()
    vectors = np.array(embeddings.embed_documents(texts), dtype=np.float32)
    if vectors.size == 0:
        return np.zeros((0, HASH_VECTOR_SIZE), dtype=np.float32)
    return vectors


def _resolve_langchain_embeddings():
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            from langchain_openai import OpenAIEmbeddings

            return OpenAIEmbeddings(api_key=api_key), "openai"
        except Exception:
            return HashEmbeddings(), "hash"
    return HashEmbeddings(), "hash"


def _build_faiss_index(chunks):
    try:
        from langchain_community.vectorstores import FAISS
        from langchain_core.documents import Document
    except ImportError:
        return {
            "faiss_available": False,
            "faiss_reason": "未安装 FAISS 运行依赖，已退回本地向量检索。",
        }

    if not chunks:
        return {
            "faiss_available": False,
            "faiss_reason": "暂无可建立索引的文章分块。",
        }

    embeddings, backend = _resolve_langchain_embeddings()
    docs = [
        Document(
            page_content=chunk["content"],
            metadata={
                "chunk_id": chunk["chunk_id"],
                "article_id": chunk["article_id"],
                "slug": chunk["slug"],
                "title": chunk["title"],
                "category": chunk["category"],
                "tags": chunk["tags"],
                "author": chunk["author"],
            },
        )
        for chunk in chunks
    ]
    RAG_FAISS_DIR.mkdir(parents=True, exist_ok=True)
    try:
        store = FAISS.from_documents(docs, embeddings)
        store.save_local(str(RAG_FAISS_DIR))
    except Exception:
        return {
            "faiss_available": False,
            "faiss_reason": "当前环境缺少可用的底层 FAISS 库，已退回本地向量检索。",
            "embedding_backend": backend,
        }
    return {
        "faiss_available": True,
        "faiss_reason": f"已生成 FAISS 索引，embedding 后端：{backend}。",
        "embedding_backend": backend,
    }


def sync_articles_to_rag_store():
    documents = build_rag_documents()
    chunks = _build_chunk_documents(documents)
    _save_json(RAG_CORPUS_PATH, documents)
    _save_json(RAG_CHUNKS_PATH, chunks)

    vectors = _hash_embed_texts([chunk["content"] for chunk in chunks])
    RAG_DATA_DIR.mkdir(parents=True, exist_ok=True)
    np.save(RAG_VECTORS_PATH, vectors)

    manifest = {
        "documents_count": len(documents),
        "chunks_count": len(chunks),
        "vector_size": HASH_VECTOR_SIZE,
        "retriever": "local_numpy_hash",
        "embedding_backend": "hash",
        "faiss_available": False,
    }

    result = {
        "status": "ok",
        "documents_count": len(documents),
        "chunks_count": len(chunks),
        "corpus_path": str(RAG_CORPUS_PATH),
        "chunks_path": str(RAG_CHUNKS_PATH),
        "vectors_path": str(RAG_VECTORS_PATH),
        "retriever": "local_numpy_hash",
        "message": "已同步全部已发布文章到 RAG 语料、分块与本地向量索引。",
    }

    faiss_info = _build_faiss_index(chunks)
    result.update(faiss_info)
    if faiss_info.get("faiss_available"):
        manifest["retriever"] = f"langchain_faiss_{faiss_info.get('embedding_backend', 'hash')}"
        manifest["faiss_available"] = True
        manifest["embedding_backend"] = faiss_info.get("embedding_backend", "hash")
        result["retriever"] = manifest["retriever"]
    _save_json(RAG_MANIFEST_PATH, manifest)
    return result


def get_rag_status():
    manifest = _load_json(RAG_MANIFEST_PATH, {})
    llm_config = _get_llm_config()
    return {
        "corpus_exists": RAG_CORPUS_PATH.exists(),
        "chunks_exists": RAG_CHUNKS_PATH.exists(),
        "vectors_exists": RAG_VECTORS_PATH.exists(),
        "documents_count": manifest.get("documents_count", 0),
        "chunks_count": manifest.get("chunks_count", 0),
        "vector_size": manifest.get("vector_size", HASH_VECTOR_SIZE),
        "retriever": manifest.get("retriever", "none"),
        "embedding_backend": manifest.get("embedding_backend", "hash"),
        "faiss_available": manifest.get("faiss_available", False),
        "corpus_path": str(RAG_CORPUS_PATH),
        "chunks_path": str(RAG_CHUNKS_PATH),
        "vectors_path": str(RAG_VECTORS_PATH),
        "faiss_index_exists": RAG_FAISS_DIR.exists(),
        "published_articles_count": Article.objects.filter(status=Article.Status.PUBLISHED).count(),
        "llm_provider": llm_config["provider"],
        "llm_model": llm_config["model"],
        "llm_enabled": bool(llm_config["api_key"]),
    }


def _load_chunk_index():
    chunks = _load_json(RAG_CHUNKS_PATH, [])
    if not RAG_VECTORS_PATH.exists():
        return chunks, np.zeros((0, HASH_VECTOR_SIZE), dtype=np.float32)
    try:
        vectors = np.load(RAG_VECTORS_PATH)
    except Exception:
        vectors = np.zeros((0, HASH_VECTOR_SIZE), dtype=np.float32)
    return chunks, vectors


def _retrieve_with_local_vectors(question, top_k=DEFAULT_RAG_TOP_K, article_id=None):
    chunks, vectors = _load_chunk_index()
    if article_id is not None:
        filtered = [(index, chunk) for index, chunk in enumerate(chunks) if chunk["article_id"] == article_id]
        if filtered:
            indices, chunks = zip(*filtered)
            vectors = vectors[list(indices)] if len(vectors) else np.zeros((0, HASH_VECTOR_SIZE), dtype=np.float32)
            chunks = list(chunks)

    if not chunks or len(vectors) == 0:
        return []

    query_vector = np.array(HashEmbeddings().embed_query(question), dtype=np.float32)
    scores = vectors @ query_vector
    ranked = np.argsort(scores)[::-1][:top_k]
    results = []
    for idx in ranked:
        chunk = chunks[int(idx)]
        results.append(
            {
                **chunk,
                "score": float(scores[int(idx)]),
                "source": "local_numpy_hash",
            }
        )
    return results


def _retrieve_with_faiss(question, top_k=DEFAULT_RAG_TOP_K, article_id=None):
    try:
        from langchain_community.vectorstores import FAISS
    except ImportError:
        return []

    if not RAG_FAISS_DIR.exists():
        return []

    embeddings, backend = _resolve_langchain_embeddings()
    try:
        store = FAISS.load_local(
            str(RAG_FAISS_DIR),
            embeddings,
            allow_dangerous_deserialization=True,
        )
    except Exception:
        return []

    docs = store.similarity_search_with_score(question, k=max(top_k * 2, top_k))
    results = []
    for doc, score in docs:
        if article_id is not None and doc.metadata.get("article_id") != article_id:
            continue
        results.append(
            {
                "chunk_id": doc.metadata.get("chunk_id"),
                "article_id": doc.metadata.get("article_id"),
                "title": doc.metadata.get("title"),
                "slug": doc.metadata.get("slug"),
                "category": doc.metadata.get("category"),
                "tags": doc.metadata.get("tags", []),
                "author": doc.metadata.get("author"),
                "content": doc.page_content,
                "score": float(score),
                "source": f"langchain_faiss_{backend}",
            }
        )
        if len(results) >= top_k:
            break
    return results


def retrieve_relevant_chunks(question, top_k=DEFAULT_RAG_TOP_K, article_id=None):
    faiss_results = _retrieve_with_faiss(question, top_k=top_k, article_id=article_id)
    if faiss_results:
        return faiss_results
    return _retrieve_with_local_vectors(question, top_k=top_k, article_id=article_id)


def _build_references(chunks):
    seen = {}
    for chunk in chunks:
        article_id = chunk["article_id"]
        if article_id not in seen:
            seen[article_id] = {
                "id": article_id,
                "title": chunk["title"],
                "slug": chunk["slug"],
                "category": chunk.get("category"),
                "score": chunk.get("score"),
            }
    return list(seen.values())


def _fallback_answer(question, chunks):
    if not chunks:
        return "当前知识库中暂无匹配内容，请尝试换一种提问方式，或先同步文章到 RAG 知识库。"

    summary_lines = []
    for chunk in chunks[:3]:
        snippet = chunk["content"][:140].replace("\n", " ")
        summary_lines.append(f"《{chunk['title']}》提到：{snippet}")
    return (
        f"根据站内文章检索结果，问题“{question}”可参考以下内容："
        + "；".join(summary_lines)
        + "。当前为无外部模型密钥时的本地回答模式。"
    )


def _langchain_answer(question, chunks):
    if not chunks:
        return _fallback_answer(question, chunks), "local_fallback"

    llm_config = _get_llm_config()
    if not llm_config["api_key"]:
        return _fallback_answer(question, chunks), "local_fallback"

    try:
        from langchain_openai import ChatOpenAI
    except Exception:
        return _fallback_answer(question, chunks), "local_fallback"

    context = "\n\n".join(
        f"文章：{chunk['title']}\n内容片段：{chunk['content']}" for chunk in chunks[:DEFAULT_RAG_TOP_K]
    )
    prompt = ChatPromptTemplate.from_template(
        "你是技术博客平台的智能问答助手。请严格基于给定上下文回答问题。"
        "如果上下文不足，请明确说明。\n\n上下文：\n{context}\n\n问题：{question}"
    )
    llm = ChatOpenAI(
        api_key=llm_config["api_key"],
        base_url=llm_config["base_url"],
        model=llm_config["model"],
        temperature=0.2,
    )
    chain = prompt | llm | StrOutputParser()
    try:
        return chain.invoke({"context": context, "question": question}), f"langchain_llm_{llm_config['provider']}"
    except Exception:
        return _fallback_answer(question, chunks), "local_fallback"


def answer_question(question, article_id=None, top_k=DEFAULT_RAG_TOP_K):
    if not RAG_CHUNKS_PATH.exists():
        sync_articles_to_rag_store()

    chunks = retrieve_relevant_chunks(question, top_k=top_k, article_id=article_id)
    references = _build_references(chunks)
    answer, mode = _langchain_answer(question, chunks)
    return {
        "answer": answer,
        "references": references,
        "chunks": chunks,
        "retrieval_mode": chunks[0]["source"] if chunks else "empty",
        "generation_mode": mode,
    }


def moderate_comment_content(content):
    blocked_keywords = ["广告", "spam", "辱骂", "违规", "http://", "https://"]
    lowered = content.lower()
    for keyword in blocked_keywords:
        if keyword in lowered:
            return {
                "status": Comment.Status.REJECTED,
                "reason": f"命中敏感词：{keyword}",
            }
    return {"status": Comment.Status.APPROVED, "reason": "内容正常，自动审核通过。"}
