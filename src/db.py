from __future__ import annotations

import sqlite3
from typing import Any, Iterable, List, Optional


class SQLiteDB:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.conn.row_factory = sqlite3.Row

    def execute(self, sql: str, params: Iterable[Any] | None = None) -> sqlite3.Cursor:
        cur = self.conn.cursor()
        cur.execute(sql, tuple(params or ()))
        return cur

    def executemany(self, sql: str, seq_of_params: Iterable[Iterable[Any]]):
        cur = self.conn.cursor()
        cur.executemany(sql, seq_of_params)
        return cur

    def commit(self):
        self.conn.commit()

    def one(self, sql: str, params: Iterable[Any] | None = None) -> Optional[dict]:
        cur = self.execute(sql, params)
        row = cur.fetchone()
        return dict(row) if row else None

    def all(self, sql: str, params: Iterable[Any] | None = None) -> List[dict]:
        cur = self.execute(sql, params)
        rows = cur.fetchall()
        return [dict(r) for r in rows]

    def insert(self, sql: str, params: Iterable[Any] | None = None) -> int:
        cur = self.execute(sql, params)
        self.commit()
        return int(cur.lastrowid)
