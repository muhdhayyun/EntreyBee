from datetime import datetime, timezone
import sqlite3

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .config import FRONTEND_ORIGINS
from .db import fetch_all, fetch_one, get_connection, init_db
from .schemas import (
    AbsentResponse,
    CheckInRequest,
    CheckInResponse,
    CheckedInResponse,
    LastScansResponse,
    StatsResponse,
)

app = FastAPI(title="EntryBee API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ensure_event(cur: sqlite3.Cursor, event_id: str) -> None:
    cur.execute(
        """
        INSERT OR IGNORE INTO events (event_id, name, created_at)
        VALUES (?, ?, ?)
        """,
        (event_id, event_id, utc_now()),
    )


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/checkin", response_model=CheckInResponse)
def checkin(payload: CheckInRequest) -> CheckInResponse:
    event_id = payload.event_id.strip()
    student_id = payload.student_id.strip()
    device_id = payload.device_id.strip() if payload.device_id else None
    if not event_id or not student_id:
        raise HTTPException(status_code=400, detail="event_id and student_id are required")

    conn = get_connection()
    cur = conn.cursor()
    try:
        ensure_event(cur, event_id)

        roster_count = cur.execute(
            "SELECT COUNT(*) AS count FROM roster WHERE event_id = ?", (event_id,)
        ).fetchone()["count"]
        if roster_count > 0:
            roster_match = cur.execute(
                """
                SELECT 1 FROM roster
                WHERE event_id = ? AND student_id = ?
                """,
                (event_id, student_id),
            ).fetchone()
            if roster_match is None:
                scan_time = utc_now()
                cur.execute(
                    """
                    INSERT INTO scans_log (event_id, student_id, device_id, status, scanned_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (event_id, student_id, device_id, "invalid_unknown", scan_time),
                )
                conn.commit()
                return CheckInResponse(
                    status="invalid_unknown",
                    event_id=event_id,
                    student_id=student_id,
                    timestamp=scan_time,
                    message="Student is not in roster for this event",
                )

        existing = cur.execute(
            """
            SELECT checked_in_at FROM checkins
            WHERE event_id = ? AND student_id = ?
            """,
            (event_id, student_id),
        ).fetchone()
        if existing is not None:
            cur.execute(
                """
                INSERT INTO scans_log (event_id, student_id, device_id, status, scanned_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (event_id, student_id, device_id, "already_checked_in", utc_now()),
            )
            conn.commit()
            return CheckInResponse(
                status="already_checked_in",
                event_id=event_id,
                student_id=student_id,
                timestamp=existing["checked_in_at"],
            )

        checked_in_at = utc_now()
        cur.execute(
            """
            INSERT INTO checkins (event_id, student_id, device_id, checked_in_at)
            VALUES (?, ?, ?, ?)
            """,
            (event_id, student_id, device_id, checked_in_at),
        )
        cur.execute(
            """
            INSERT INTO scans_log (event_id, student_id, device_id, status, scanned_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (event_id, student_id, device_id, "checked_in", checked_in_at),
        )
        conn.commit()
        return CheckInResponse(
            status="checked_in",
            event_id=event_id,
            student_id=student_id,
            timestamp=checked_in_at,
        )
    except sqlite3.IntegrityError:
        conn.rollback()
        existing = cur.execute(
            """
            SELECT checked_in_at FROM checkins
            WHERE event_id = ? AND student_id = ?
            """,
            (event_id, student_id),
        ).fetchone()
        timestamp = existing["checked_in_at"] if existing else None
        return CheckInResponse(
            status="already_checked_in",
            event_id=event_id,
            student_id=student_id,
            timestamp=timestamp,
        )
    finally:
        conn.close()


@app.get("/api/stats", response_model=StatsResponse)
def stats(event_id: str = Query(min_length=1, max_length=128)) -> StatsResponse:
    checked_in = fetch_one(
        "SELECT COUNT(*) AS count FROM checkins WHERE event_id = ?", (event_id,)
    )
    roster = fetch_one("SELECT COUNT(*) AS count FROM roster WHERE event_id = ?", (event_id,))
    checked_in_count = int(checked_in["count"]) if checked_in else 0
    roster_count = int(roster["count"]) if roster else 0
    absent_count = max(roster_count - checked_in_count, 0)
    return StatsResponse(
        event_id=event_id,
        total_checked_in=checked_in_count,
        total_roster=roster_count,
        absent_count=absent_count,
    )


@app.get("/api/absent", response_model=AbsentResponse)
def absent(event_id: str = Query(min_length=1, max_length=128)) -> AbsentResponse:
    roster = fetch_all(
        "SELECT student_id, name FROM roster WHERE event_id = ? ORDER BY student_id ASC",
        (event_id,),
    )
    if not roster:
        return AbsentResponse(
            event_id=event_id,
            absent_students=[],
            message="No roster found for this event",
        )

    rows = fetch_all(
        """
        SELECT r.student_id, r.name
        FROM roster r
        LEFT JOIN checkins c
          ON r.event_id = c.event_id AND r.student_id = c.student_id
        WHERE r.event_id = ? AND c.student_id IS NULL
        ORDER BY r.student_id ASC
        """,
        (event_id,),
    )
    absent_students = [{"student_id": row["student_id"], "name": row["name"]} for row in rows]
    return AbsentResponse(event_id=event_id, absent_students=absent_students)


@app.get("/api/last", response_model=LastScansResponse)
def last_scans(
    event_id: str = Query(min_length=1, max_length=128),
    n: int = Query(default=10, ge=1, le=100),
) -> LastScansResponse:
    rows = fetch_all(
        """
        SELECT student_id, status, scanned_at, device_id
        FROM scans_log
        WHERE event_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (event_id, n),
    )
    scans = [
        {
            "student_id": row["student_id"],
            "status": row["status"],
            "timestamp": row["scanned_at"],
            "device_id": row["device_id"],
        }
        for row in rows
    ]
    return LastScansResponse(event_id=event_id, scans=scans)


@app.get("/api/checkedin", response_model=CheckedInResponse)
def checked_in(event_id: str = Query(min_length=1, max_length=128)) -> CheckedInResponse:
    rows = fetch_all(
        """
        SELECT c.student_id, c.checked_in_at, r.name
        FROM checkins c
        LEFT JOIN roster r
          ON c.event_id = r.event_id AND c.student_id = r.student_id
        WHERE c.event_id = ?
        ORDER BY c.checked_in_at DESC
        """,
        (event_id,),
    )
    checked_in_students = [
        {
            "student_id": row["student_id"],
            "name": row["name"],
            "timestamp": row["checked_in_at"],
        }
        for row in rows
    ]
    return CheckedInResponse(event_id=event_id, checked_in_students=checked_in_students)
