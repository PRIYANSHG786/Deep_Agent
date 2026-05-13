import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv


# Load environment variables
load_dotenv()


# Read database URL from .env
DATABASE_URL = os.getenv("DATABASE_URL")


# Create engine
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)

print("🔥 USING DATABASE:", DATABASE_URL)

# Session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# Base model
Base = declarative_base()

print("Connected DB:", engine.url)