"""A local controller, not an identity provider. Never mount this database in a job."""
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import secrets
import sqlite3
from tempfile import TemporaryDirectory

from replay import REPORT, SOURCE, local_run


def token_digest(token):
    return sha256(token.encode()).digest()


def initialize(db):
    # Synthetic sign-in only. A deployed app authenticates the user through its own provider.
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.executescript("""
            CREATE TABLE sessions (token BLOB PRIMARY KEY, user TEXT, expires INTEGER);
            CREATE TABLE grants (user TEXT, project TEXT, PRIMARY KEY (user, project));
            CREATE TABLE current (project TEXT PRIMARY KEY, revision INTEGER, source TEXT);
            CREATE TABLE exports (project TEXT, revision INTEGER, source TEXT, digest TEXT,
                                  body BLOB, PRIMARY KEY (project, revision));
        """)
        tokens = {}
        for user, project in (("ann", "north"), ("ben", "south")):
            token = secrets.token_urlsafe(32)
            tokens[user] = token
            conn.execute("INSERT INTO sessions VALUES (?,?,?)", (token_digest(token), user, 60))
            conn.execute("INSERT INTO grants VALUES (?,?)", (user, project))
            conn.execute("INSERT INTO current VALUES (?,1,?)", (project, SOURCE))
    return tokens


def publish(db, project, revision, source, body):
    # A trusted controller calls this after verifying the result for the synthetic input.
    if body != REPORT or source != SOURCE:
        raise ValueError("unexpected result")
    with closing(sqlite3.connect(db)) as conn, conn:
        inserted = conn.execute("""
            INSERT INTO exports
            SELECT project, revision, source, ?, ? FROM current
            WHERE project=? AND revision=? AND source=?
        """, (sha256(body).hexdigest(), body, project, revision, source))
        if inserted.rowcount != 1:
            raise ValueError("stale result")


def download(db, token, project, revision, now):
    # Every request opens the saved database. 'now' comes from the controller's clock.
    with closing(sqlite3.connect(db)) as conn:
        row = conn.execute("""
            SELECT e.digest, e.body FROM sessions s
            JOIN grants g ON g.user=s.user
            JOIN current c ON c.project=g.project
            JOIN exports e ON e.project=c.project AND e.revision=c.revision AND e.source=c.source
            WHERE s.token=? AND s.expires>? AND c.project=? AND c.revision=?
        """, (token_digest(token), now, project, revision)).fetchone()
    if row is None:
        raise PermissionError("unavailable")
    digest, body = row
    if sha256(body).hexdigest() != digest:
        raise ValueError("changed export")
    return body


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        db = Path(tmp) / "app.db"
        tokens = initialize(db)
        result = local_run(True)
        publish(db, "north", 1, SOURCE, result)
        publish(db, "south", 1, SOURCE, result)
        if download(db, tokens["ann"], "north", 1, 1) != REPORT:
            raise RuntimeError("wrong export")
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.execute("DELETE FROM grants WHERE user='ann'")
        for user, project in (("ann", "north"), ("ben", "north")):
            try:
                download(db, tokens[user], project, 1, 2)
            except PermissionError:
                continue
            raise RuntimeError("unauthorized export")
        print("one verified export, revoked and cross-owner requests denied")
