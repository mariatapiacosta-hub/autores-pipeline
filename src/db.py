"""Persistencia en SQLite: esquema, upserts idempotentes y estado de reanudación."""

import pathlib
import sqlite3

SCHEMA_PATH = pathlib.Path(__file__).resolve().parent.parent / "sql" / "schema.sql"

# DUPLICATE se decide en el paso 2 sin llamar a la API; los demás son resultado de resolve_author.
# ERROR se deja fuera a propósito: una fila en ERROR no está resuelta de verdad, así que debe
# reintentarse en la siguiente ejecución en vez de darse por terminada.
TERMINAL_STATUSES = {"RESOLVED", "UNRESOLVED", "AMBIGUOUS", "DUPLICATE"}


def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_PATH.read_text())
    conn.commit()


def is_already_done(conn: sqlite3.Connection, seed_row_id: int) -> bool:
    row = conn.execute(
        "SELECT status FROM resolution_audit WHERE seed_row_id = ?", (seed_row_id,)
    ).fetchone()
    return row is not None and row[0] in TERMINAL_STATUSES


def upsert_author(conn: sqlite3.Connection, author: dict) -> None:
    conn.execute(
        """
        INSERT INTO authors (wikidata_id, preferred_label, description, occupations, isni,
                              birth_date, birth_year, birth_date_precision, birth_date_raw)
        VALUES (:wikidata_id, :preferred_label, :description, :occupations, :isni,
                :birth_date, :birth_year, :birth_date_precision, :birth_date_raw)
        ON CONFLICT(wikidata_id) DO UPDATE SET
            preferred_label = excluded.preferred_label,
            description = excluded.description,
            occupations = excluded.occupations,
            isni = excluded.isni,
            birth_date = excluded.birth_date,
            birth_year = excluded.birth_year,
            birth_date_precision = excluded.birth_date_precision,
            birth_date_raw = excluded.birth_date_raw
        """,
        author,
    )


def upsert_audit(conn: sqlite3.Connection, audit_row: dict) -> None:
    conn.execute(
        """
        INSERT INTO resolution_audit (seed_row_id, raw_name, normalized_name, status, reason,
                                       wikidata_id, candidates_checked, candidates_json)
        VALUES (:seed_row_id, :raw_name, :normalized_name, :status, :reason,
                :wikidata_id, :candidates_checked, :candidates_json)
        ON CONFLICT(seed_row_id) DO UPDATE SET
            status = excluded.status,
            reason = excluded.reason,
            wikidata_id = excluded.wikidata_id,
            candidates_checked = excluded.candidates_checked,
            candidates_json = excluded.candidates_json
        """,
        audit_row,
    )
