import asyncio
import logging
import os
from contextlib import asynccontextmanager
import json

import asyncpg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
log = logging.getLogger("smarthome")

PORT = int(os.getenv("PORT", "8115"))
STU_ID = os.getenv("STU_ID", "230240")
STU_VARIANT = os.getenv("STU_VARIANT", "35")
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")
MESSAGE = os.getenv("MESSAGE", "rules service v1")
ALERT_THRESHOLD_C = os.getenv("ALERT_THRESHOLD_C", "28")
DB_HOST = os.getenv("DB_HOST", "postgres")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "smarthome")
DB_USER = os.getenv("DB_USER", "smarthome")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

pool: asyncpg.Pool | None = None
db_ready = asyncio.Event()


class RuleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    condition: dict
    action: dict
    enabled: bool = True


async def connect_forever():
    global pool
    while True:
        try:
            pool = await asyncpg.create_pool(
                host=DB_HOST, port=DB_PORT, user=DB_USER,
                password=DB_PASSWORD, database=DB_NAME,
                min_size=1, max_size=5, command_timeout=5,
            )
            async with pool.acquire() as conn:
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS rules (
                        id BIGSERIAL PRIMARY KEY,
                        home_id BIGINT NOT NULL,
                        name VARCHAR(200) NOT NULL,
                        condition JSONB NOT NULL,
                        action JSONB NOT NULL,
                        enabled BOOLEAN NOT NULL DEFAULT TRUE,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                """)
            db_ready.set()
            log.info("PostgreSQL connection established")
            return
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            log.warning("PostgreSQL unavailable: %s; retry in 3 seconds", exc)
            if pool is not None:
                await pool.close()
                pool = None
            db_ready.clear()
            await asyncio.sleep(3)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    log.info(
        "starting STU_ID=%s STU_VARIANT=%s version=%s port=%s",
        STU_ID, STU_VARIANT, APP_VERSION, PORT,
    )
    log.info("ConfigMap ALERT_THRESHOLD_C=%s", ALERT_THRESHOLD_C)
    log.info("Secret DB_PASSWORD present=%s", bool(DB_PASSWORD))
    connection_task = asyncio.create_task(connect_forever())
    try:
        yield
    finally:
        connection_task.cancel()
        try:
            await connection_task
        except asyncio.CancelledError:
            pass
        if pool is not None:
            await pool.close()
        log.info("graceful shutdown complete")


app = FastAPI(title="SmartHome Rules Service", version=APP_VERSION, lifespan=lifespan)


@app.get("/")
async def root():
    return {
        "service": "smarthome-rules",
        "version": APP_VERSION,
        "student": STU_ID,
        "variant": STU_VARIANT,
        "message": MESSAGE,
    }


@app.get("/health/live")
async def live():
    # Liveness checks only the application process, not PostgreSQL.
    return {"status": "alive", "version": APP_VERSION}


@app.get("/health/ready")
async def ready():
    # A pod is ready only if it can currently use its external dependency.
    if pool is None or not db_ready.is_set():
        raise HTTPException(status_code=503, detail="dependency unavailable")
    try:
        async with pool.acquire() as conn:
            await conn.fetchval("SELECT 1")
        return {"status": "ready"}
    except Exception:
        raise HTTPException(status_code=503, detail="dependency unavailable")


@app.post("/homes/{home_id}/rules", status_code=201)
async def create_rule(home_id: int, rule: RuleCreate):
    if pool is None or not db_ready.is_set():
        raise HTTPException(status_code=503, detail="dependency unavailable")
    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO rules(home_id, name, condition, action, enabled)
                VALUES($1, $2, $3::jsonb, $4::jsonb, $5)
                RETURNING id, home_id, name, condition, action, enabled, created_at
                """,
                home_id, rule.name,
                json.dumps(rule.condition),
                json.dumps(rule.action),
                rule.enabled,
            )
        log.info("POST /homes/%s/rules id=%s", home_id, row["id"])
        return dict(row)
    except Exception:
        log.exception("failed to create rule")
        raise HTTPException(status_code=503, detail="dependency unavailable")


@app.get("/homes/{home_id}/rules")
async def get_rules(home_id: int):
    if pool is None or not db_ready.is_set():
        raise HTTPException(status_code=503, detail="dependency unavailable")
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id, home_id, name, condition, action, enabled, created_at
                FROM rules WHERE home_id=$1 ORDER BY id
                """,
                home_id,
            )
        log.info("GET /homes/%s/rules count=%s", home_id, len(rows))
        return [dict(row) for row in rows]
    except Exception:
        log.exception("failed to get rules")
        raise HTTPException(status_code=503, detail="dependency unavailable")
