from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

from fastapi import FastAPI

from .cache import InMemoryKV, UserPermsCache
from .db import SQLiteDB
from .repo import Repo
from .routes import attach_routes
from .middleware import EnvBinderMiddleware


def create_app(db_conn: Optional[sqlite3.Connection] = None) -> FastAPI:
    app = FastAPI()

    # DB setup (for local/dev tests we use SQLite; in Workers, we'll wire D1 separately)
    if db_conn is None:
        conn = sqlite3.connect(":memory:")
    else:
        conn = db_conn
    db = SQLiteDB(conn)

    # Ensure schema exists if starting from scratch (tests will create explicitly as well)
    # This is a no-op if tables already exist; minimal safety.
    def _ensure_schema():
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                description TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS permissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                description TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS role_permissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_id INTEGER NOT NULL,
                permission_id INTEGER NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (role_id, permission_id)
            );
            """
        )
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS user_roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                role_id INTEGER NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (user_id, role_id)
            );
            """
        )
        db.commit()

    _ensure_schema()

    repo = Repo(db)
    app.state.repo = repo

    kv = InMemoryKV()
    app.state.cache = UserPermsCache(kv)

    # Bind env (when provided by Workers ASGI bridge) to request.state.env
    app.add_middleware(EnvBinderMiddleware)

    @app.get("/")
    async def root():
        return {"message": "Hello, world!"}

    attach_routes(app)
    return app
