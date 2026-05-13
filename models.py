# from sqlalchemy import Column, String, Text
# from pgvector.sqlalchemy import Vector
# from database import Base


# class SemanticMemory(Base):

#     __tablename__ = "semantic_memory"

#     id = Column(String, primary_key=True)

#     content = Column(Text)

#     embedding = Column(Vector(384))

from sqlalchemy import Column, Integer, Text
from sqlalchemy.orm import declarative_base
from pgvector.sqlalchemy import Vector

Base = declarative_base()


class RagDocument(Base):
    __tablename__ = "rag_documents"

    id = Column(Integer, primary_key=True, index=True)

    # Original PDF Name
    doc_name = Column(Text, index=True, nullable=False)

    # Chunked text content
    content = Column(Text, nullable=False)

    # Vector embedding
    embedding = Column(Vector(384))