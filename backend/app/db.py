"""Portable SQL for offline SQLite tests and production PostgreSQL."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = [
"""CREATE TABLE IF NOT EXISTS staff (
 id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('admin','operator')), active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)))""",
"""CREATE TABLE IF NOT EXISTS staff_mfa (
 staff_id TEXT PRIMARY KEY REFERENCES staff(id) ON DELETE CASCADE,
 encrypted_seed TEXT NOT NULL, last_step BIGINT NOT NULL DEFAULT -1)""",
"""CREATE TABLE IF NOT EXISTS sessions (
 token_hash TEXT PRIMARY KEY, staff_id TEXT NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
 csrf TEXT NOT NULL, expires BIGINT NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS certificates (
 code TEXT PRIMARY KEY, number TEXT UNIQUE NOT NULL, recipient TEXT NOT NULL,
 kind TEXT NOT NULL CHECK(kind IN ('diploma','certificate')), issuer TEXT NOT NULL,
 purpose TEXT NOT NULL, achievement TEXT NOT NULL, issued_on TEXT NOT NULL,
 disclose_name INTEGER NOT NULL DEFAULT 0 CHECK(disclose_name IN (0,1)),
 revoked INTEGER NOT NULL DEFAULT 0 CHECK(revoked IN (0,1)), created_by TEXT NOT NULL REFERENCES staff(id),
 created_at BIGINT NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS audit_log (
 id TEXT PRIMARY KEY, actor_id TEXT NOT NULL REFERENCES staff(id), action TEXT NOT NULL,
 target TEXT NOT NULL, happened_at BIGINT NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS rate_limits (
 bucket TEXT PRIMARY KEY, hits INTEGER NOT NULL, expires BIGINT NOT NULL)""",
"CREATE INDEX IF NOT EXISTS certificates_created ON certificates(created_at)",
"CREATE INDEX IF NOT EXISTS certificates_page ON certificates(created_at DESC,code ASC)",
"CREATE INDEX IF NOT EXISTS certificates_status_page ON certificates(revoked,created_at DESC,code ASC)",
"CREATE INDEX IF NOT EXISTS sessions_expires ON sessions(expires)",
"CREATE INDEX IF NOT EXISTS rate_limits_expires ON rate_limits(expires)",
]

class Database:
    def __init__(self, url):
        self.pg = url.startswith(('postgresql://','postgres://'))
        self.url = url
        if not self.pg and not url.startswith('sqlite:///'):
            raise ValueError("DATABASE_URL must be PostgreSQL or local SQLite")
        if not self.pg:
            self.path = url.removeprefix('sqlite:///')
            if self.path == ':memory:':
                raise ValueError("Use a temporary SQLite file instead of :memory:")
            Path(self.path).parent.mkdir(parents=True,exist_ok=True)

    @contextmanager
    def connection(self):
        if self.pg:
            import psycopg
            from psycopg.rows import dict_row
            conn = psycopg.connect(self.url, row_factory=dict_row, connect_timeout=5)
        else:
            conn = sqlite3.connect(self.path, timeout=10)
            conn.row_factory = sqlite3.Row
            conn.execute('PRAGMA foreign_keys=ON')
        try:
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    def query(self, conn, statement, args=()):
        return conn.execute(statement.replace('?','%s') if self.pg else statement, args)

    def init(self):
        with self.connection() as conn:
            for statement in SCHEMA:
                self.query(conn, statement)
