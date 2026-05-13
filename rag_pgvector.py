import os
from dotenv import load_dotenv

from sentence_transformers import SentenceTransformer
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader

from sqlalchemy import create_engine, text

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# =========================
# DATABASE
# =========================

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)

print("✅ Connected DB:", DATABASE_URL)

# =========================
# EMBEDDING MODEL
# =========================

embedding_model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)

# =========================
# HELPER → Convert embedding
# =========================

def to_pgvector(vec):
    return "[" + ",".join(map(str, vec)) + "]"


# =========================
# CLEAR SESSION DOCUMENTS ⭐
# =========================

def clear_session_docs(session_id):

    with engine.begin() as conn:
        conn.execute(
            text("DELETE FROM rag_documents WHERE session_id = :sid"),
            {"sid": session_id}
        )

    print(f"🧹 Cleared documents for session {session_id}")


# =========================
# STORE PDF INTO DATABASE ⭐
# =========================

def add_pdf_to_rag(pdf_path, doc_name, session_id):

    print("\n📄 PDF ingestion started")

    loader = PyPDFLoader(pdf_path)
    docs = loader.load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=700,
        chunk_overlap=80
    )

    chunks = splitter.split_documents(docs)

    print("Total chunks:", len(chunks))

    inserted = 0

    with engine.begin() as conn:

        for doc in chunks:

            content = doc.page_content.replace("\x00", "").strip()

            if not content:
                continue

            embedding = embedding_model.encode(content)

            conn.execute(
                text("""
                INSERT INTO rag_documents
                (doc_name, content, embedding, session_id)
                VALUES (:doc_name, :content, :embedding, :sid)
                """),
                {
                    "doc_name": doc_name,
                    "content": content,
                    "embedding": to_pgvector(embedding),
                    "sid": session_id
                }
            )

            inserted += 1

    print(f"✅ Inserted {inserted} chunks from {doc_name}")
    print("📄 PDF ingestion finished\n")


# =========================
# SEARCH RAG ⭐
# =========================

def search_rag(query, session_id, k=4):

    query_embedding = to_pgvector(
        embedding_model.encode(query)
    )

    with engine.connect() as conn:

        result = conn.execute(
            text("""
            SELECT content
            FROM rag_documents
            WHERE session_id = :sid
            ORDER BY embedding <-> :embedding
            LIMIT :k
            """),
            {
                "embedding": query_embedding,
                "sid": session_id,
                "k": k
            }
        )

        rows = result.fetchall()

    context_chunks = [r[0] for r in rows if r[0]]

    # ⭐ LIMIT CONTEXT SIZE → Prevent Token Explosion
    context = "\n\n".join(context_chunks)

    return context[:1500]


# =========================
# LIST DOCUMENTS ⭐
# =========================

def get_available_documents(session_id):

    with engine.connect() as conn:

        result = conn.execute(
            text("""
            SELECT DISTINCT doc_name
            FROM rag_documents
            WHERE session_id = :sid
            ORDER BY doc_name
            """),
            {"sid": session_id}
        )

        rows = result.fetchall()

    return [r[0] for r in rows if r[0]]


# =========================
# RETRIEVE WITH EMBEDDING ⭐
# =========================

def retrieve_rag_context(query_embedding, session_id, k=4):

    query_embedding = to_pgvector(query_embedding)

    with engine.connect() as conn:

        result = conn.execute(
            text("""
            SELECT content
            FROM rag_documents
            WHERE session_id = :sid
            ORDER BY embedding <-> :embedding
            LIMIT :k
            """),
            {
                "embedding": query_embedding,
                "sid": session_id,
                "k": k
            }
        )

        rows = result.fetchall()

    context_chunks = [r[0] for r in rows if r[0]]

    return "\n\n".join(context_chunks)[:1500]