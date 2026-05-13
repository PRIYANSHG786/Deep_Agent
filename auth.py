# auth.py
"""
Authentication module for DeepAgent Streamlit app.
Uses the DATABASE_URL from .env file (same database as your RAG/pgvector setup).
"""

import os
import bcrypt
import psycopg2
from psycopg2 import errors
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
from datetime import datetime
from urllib.parse import urlparse

load_dotenv()

# ────────────────────────────────────────────────
# Parse DATABASE_URL and create connection function
# ────────────────────────────────────────────────
def get_db_connection():
    """
    Creates a PostgreSQL connection using the DATABASE_URL from .env
    Format expected: postgresql://user:password@host:port/dbname
    """
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL not found in .env file")

    # Parse the URL
    parsed = urlparse(database_url)

    try:
        conn = psycopg2.connect(
            database=parsed.path.lstrip('/'),
            user=parsed.username,
            password=parsed.password,
            host=parsed.hostname,
            port=parsed.port or 5432,
            cursor_factory=RealDictCursor
        )
        conn.autocommit = False   # manual commit for safety
        return conn
    except psycopg2.Error as e:
        raise ConnectionError(f"Database connection failed: {e}")


# ────────────────────────────────────────────────
# Password hashing & verification
# ────────────────────────────────────────────────
def hash_password(password: str) -> str:
    """Hash a password using bcrypt with automatic salt."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check if the provided password matches the stored hash."""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


# ────────────────────────────────────────────────
# User creation (signup)
# ────────────────────────────────────────────────
def create_user(username: str, email: str, password: str) -> tuple[bool, str]:
    """
    Create a new user.
    Returns (success: bool, message: str)
    """
    if not username or not email or not password:
        return False, "All fields are required"

    if len(username) < 3:
        return False, "Username must be at least 3 characters"
    if "@" not in email:
        return False, "Invalid email format"
    if len(password) < 6:
        return False, "Password must be at least 6 characters"

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        hashed_pw = hash_password(password)
        cur.execute(
            """
            INSERT INTO users (username, email, password_hash)
            VALUES (%s, %s, %s)
            RETURNING id, username, email, created_at
            """,
            (username, email, hashed_pw)
        )
        conn.commit()
        return True, "User created successfully"
    except errors.UniqueViolation:
        conn.rollback()
        return False, "Username or email already exists"
    except Exception as e:
        conn.rollback()
        return False, f"Error creating user: {str(e)}"
    finally:
        cur.close()
        conn.close()


# ────────────────────────────────────────────────
# User authentication (login)
# ────────────────────────────────────────────────
def authenticate_user(username: str, password: str) -> dict | None:
    """
    Authenticate user and return user data (as dict) if successful.
    Returns None if login fails.
    """
    if not username or not password:
        return None

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT id, username, email, password_hash, created_at, last_login, is_active
            FROM users
            WHERE username = %s AND is_active = TRUE
            """,
            (username,)
        )
        user = cur.fetchone()

        if user and verify_password(password, user["password_hash"]):
            # Update last_login timestamp
            cur.execute(
                "UPDATE users SET last_login = %s WHERE id = %s",
                (datetime.utcnow(), user["id"])
            )
            conn.commit()
            return dict(user)
        else:
            return None
    except Exception as e:
        print(f"Authentication error: {e}")
        return None
    finally:
        cur.close()
        conn.close()


# ────────────────────────────────────────────────
# Optional: Check if user exists (useful for UI feedback)
# ────────────────────────────────────────────────
def user_exists(username: str) -> bool:
    """Quick check if username already exists."""
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT 1 FROM users WHERE username = %s", (username,))
        return cur.fetchone() is not None
    finally:
        cur.close()
        conn.close()


# ────────────────────────────────────────────────
# Optional: Get full user info by ID
# ────────────────────────────────────────────────
def get_user_by_id(user_id: int) -> dict | None:
    """Fetch user data by ID."""
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT id, username, email, created_at, last_login, is_active FROM users WHERE id = %s",
            (user_id,)
        )
        user = cur.fetchone()
        return dict(user) if user else None
    finally:
        cur.close()
        conn.close()


# ────────────────────────────────────────────────
# Optional: Initialize users table (call once or on startup)
# ────────────────────────────────────────────────
def initialize_users_table():
    """Creates the users table if it doesn't exist – safe to call multiple times."""
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id              SERIAL          PRIMARY KEY,
                username        VARCHAR(50)     UNIQUE NOT NULL,
                email           VARCHAR(100)    UNIQUE NOT NULL,
                password_hash   VARCHAR(255)    NOT NULL,
                created_at      TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,
                last_login      TIMESTAMP       DEFAULT NULL,
                is_active       BOOLEAN         DEFAULT TRUE
            );
        """)
        conn.commit()
        # print("Users table is ready (created or already exists)")
    except Exception as e:
        print(f"Error initializing users table: {e}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()