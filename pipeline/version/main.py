import psycopg2

from src.infra.base import InfraModule
from src.infra.core_hash import core_hash
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry
from src.infra.product_db import product_db


def main():
    logger = setup_logger("version")
    tracker = ErrorTracker(logger)

    version_name = _step_get_version_name(tracker)
    hash_value = _step_compute_core_hash(tracker)
    conn = _step_connect_pg(tracker)
    _step_upsert(conn, version_name, hash_value, tracker)

    conn.close()
    tracker.summary_and_exit()


def _step_get_version_name(tracker):
    tracker.info("Reading version from product.db...")

    result = product_db.read_version_str()
    if product_db.is_error(result):
        tracker.fatal(
            f"product.db: {product_db.error_message(result)}",
            "version 失败",
            f"无法读取版本号: {product_db.error_message(result)}",
        )

    tracker.info(f"version_name = {result}")
    return result


def _step_compute_core_hash(tracker):
    tracker.info("Computing core_hash...")

    result = core_hash.compute()
    if core_hash.is_error(result):
        tracker.fatal(
            f"core_hash: {core_hash.error_message(result)}",
            "version 失败",
            f"无法计算 core_hash: {core_hash.error_message(result)}",
        )

    tracker.info(f"core_hash = {result}")
    return result


def _step_connect_pg(tracker):
    tracker.info("Connecting to PostgreSQL...")

    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(
            f"PG connection failed: {e}",
            "version 失败",
            f"PG 连接失败: {e}",
        )

    _ensure_table(conn)
    return conn


def _ensure_table(conn):
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS version (
                id              SERIAL PRIMARY KEY,
                version_name    TEXT NOT NULL,
                core_hash       TEXT NOT NULL,
                extracted_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                UNIQUE (version_name, core_hash)
            )
        """)
    conn.commit()


def _step_upsert(conn, version_name, hash_value, tracker):
    tracker.info("Checking for existing version...")

    with conn.cursor() as cur:
        cur.execute(
            "SELECT id FROM version WHERE version_name = %s AND core_hash = %s",
            (version_name, hash_value),
        )
        row = cur.fetchone()

        if row is not None:
            version_id = row[0]
            tracker.info(f"Version already exists — id = {version_id}")
            return version_id

        tracker.info("New version — inserting...")
        cur.execute(
            "INSERT INTO version (version_name, core_hash) VALUES (%s, %s) RETURNING id",
            (version_name, hash_value),
        )
        version_id = cur.fetchone()[0]
        conn.commit()

    tracker.info(f"Inserted — version.id = {version_id}")
    return version_id
