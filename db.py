"""SQLite data access layer for SkillLoop.

All schema creation, state transitions, credit accounting, and Skill Passport
persistence live here. Uses explicit SQLite transactions and UNIQUE constraints
to guarantee atomic completion and prevent double-crediting.
"""

from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import parse_qs, urlparse

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "skillloop.db"

CATEGORIES = [
    "Tech",
    "Design",
    "Crafts",
    "Languages",
    "Academics",
    "Music",
]

AVATAR_COLORS = [
    "#14B8A6",  # teal
    "#6366F1",  # indigo
    "#F59E0B",  # amber
    "#EC4899",  # pink
    "#3B82F6",  # blue
    "#10B981",  # emerald
    "#8B5CF6",  # violet
    "#F97316",  # orange
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _today_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _make_initials(name: str) -> str:
    parts = [p for p in name.strip().split() if p]
    if not parts:
        return "SL"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    return Path(db_path) if db_path is not None else DEFAULT_DB_PATH


@contextmanager
def get_connection(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    path = resolve_db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=15.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 10000;")
    try:
        yield conn
    finally:
        conn.close()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    neighborhood TEXT NOT NULL DEFAULT 'Community Hub',
    bio TEXT NOT NULL DEFAULT '',
    avatar_initials TEXT NOT NULL,
    avatar_color TEXT NOT NULL DEFAULT '#14B8A6',
    skill_credits INTEGER NOT NULL DEFAULT 3,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    category TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    skill_id INTEGER NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('teach', 'learn')),
    UNIQUE (user_id, skill_id, kind),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS exchanges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    requester_id INTEGER NOT NULL,
    provider_id INTEGER NOT NULL,
    requested_skill_id INTEGER NOT NULL,
    offered_skill_id INTEGER,
    is_reciprocal INTEGER NOT NULL DEFAULT 0 CHECK (is_reciprocal IN (0, 1)),
    proposed_task TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending', 'accepted', 'completed', 'declined')),
    completion_note TEXT NOT NULL DEFAULT '',
    feedback_comment TEXT NOT NULL DEFAULT '',
    video_url TEXT NOT NULL DEFAULT '',
    credit_value INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    FOREIGN KEY (requester_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (provider_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (requested_skill_id) REFERENCES skills(id) ON DELETE CASCADE,
    FOREIGN KEY (offered_skill_id) REFERENCES skills(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS credit_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    exchange_id INTEGER,
    delta INTEGER NOT NULL,
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (user_id, exchange_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (exchange_id) REFERENCES exchanges(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS passport_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    exchange_id INTEGER NOT NULL,
    partner_id INTEGER NOT NULL,
    skill_id INTEGER NOT NULL,
    direction TEXT NOT NULL CHECK (direction IN ('taught', 'learned')),
    practical_task TEXT NOT NULL,
    task_note TEXT NOT NULL,
    peer_feedback TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    UNIQUE (user_id, exchange_id, direction),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (exchange_id) REFERENCES exchanges(id) ON DELETE CASCADE,
    FOREIGN KEY (partner_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
);
"""


def normalize_youtube_url(raw_url: str) -> str:
    """Validate and normalize a YouTube URL (including unlisted videos).

    Returns an empty string if raw_url is blank; otherwise returns a clean
    https://www.youtube.com/watch?v=<id> URL suitable for st.video().
    """
    cleaned = raw_url.strip()
    if not cleaned:
        return ""

    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(
            "Please paste a valid YouTube URL starting with https:// (e.g., https://youtu.be/... or https://www.youtube.com/watch?v=...)."
        )

    host = (parsed.netloc or "").lower().split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    if host.startswith("m."):
        host = host[2:]

    video_id = ""
    path_parts = [p for p in parsed.path.split("/") if p]

    if host == "youtu.be":
        video_id = path_parts[0] if path_parts else ""
    elif host in ("youtube.com", "youtube-nocookie.com"):
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif len(path_parts) >= 2 and path_parts[0] in ("shorts", "embed", "live", "v"):
            video_id = path_parts[1]

    if not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", video_id or ""):
        raise ValueError(
            "Please paste a valid YouTube video link (watch, youtu.be, shorts, or embed). "
            "Make sure the video is set to Unlisted or Public."
        )

    return f"https://www.youtube.com/watch?v={video_id}"


def create_schema(db_path: str | Path | None = None) -> None:
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        # Lightweight forward migration for existing databases missing video_url
        cols = {
            str(row["name"])
            for row in conn.execute("PRAGMA table_info(exchanges)").fetchall()
        }
        if "video_url" not in cols:
            conn.execute("ALTER TABLE exchanges ADD COLUMN video_url TEXT NOT NULL DEFAULT ''")


def init_db(db_path: str | Path | None = None) -> None:
    """Ensure schema exists and seed sample community data if empty."""
    create_schema(db_path)
    with get_connection(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if count == 0:
        from seed import seed_database

        seed_database(db_path)


def reset_db(db_path: str | Path | None = None) -> None:
    """Drop all tables and restore the clean initial seeded demo state."""
    from seed import seed_database

    with get_connection(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = OFF;")
        for table in (
            "passport_entries",
            "credit_ledger",
            "exchanges",
            "user_skills",
            "skills",
            "users",
        ):
            conn.execute(f"DROP TABLE IF EXISTS {table}")
        conn.execute("PRAGMA foreign_keys = ON;")
    create_schema(db_path)
    seed_database(db_path)


def get_or_create_skill(
    name: str,
    category: str = "Tech",
    db_path: str | Path | None = None,
    conn: sqlite3.Connection | None = None,
) -> int:
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Skill name cannot be empty.")
    clean_category = category.strip() if category and category.strip() else "Tech"

    def _run(c: sqlite3.Connection) -> int:
        row = c.execute(
            "SELECT id FROM skills WHERE LOWER(name) = LOWER(?)",
            (clean_name,),
        ).fetchone()
        if row:
            return int(row["id"])
        cur = c.execute(
            "INSERT INTO skills (name, category) VALUES (?, ?)",
            (clean_name, clean_category),
        )
        return int(cur.lastrowid)

    if conn is not None:
        return _run(conn)
    with get_connection(db_path) as c:
        return _run(c)


def get_all_skills(db_path: str | Path | None = None) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT id, name, category FROM skills ORDER BY category ASC, name ASC"
        ).fetchall()
        return [dict(r) for r in rows]


def get_all_categories(db_path: str | Path | None = None) -> list[str]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT DISTINCT category FROM skills ORDER BY category ASC"
        ).fetchall()
        found = [str(r["category"]) for r in rows]
    ordered = [c for c in CATEGORIES if c in found]
    extras = [c for c in found if c not in ordered]
    return ordered + extras


def get_all_users(db_path: str | Path | None = None) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT u.*,
                   (SELECT COUNT(*) FROM passport_entries p WHERE p.user_id = u.id) AS completed_count,
                   (SELECT COUNT(*) FROM passport_entries p WHERE p.user_id = u.id AND p.direction = 'taught') AS taught_count,
                   (SELECT COUNT(*) FROM passport_entries p WHERE p.user_id = u.id AND p.direction = 'learned') AS learned_count
            FROM users u
            ORDER BY u.id ASC
            """
        ).fetchall()
        return [dict(r) for r in rows]


def get_user(user_id: int, db_path: str | Path | None = None) -> dict[str, Any] | None:
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT u.*,
                   (SELECT COUNT(*) FROM passport_entries p WHERE p.user_id = u.id) AS completed_count,
                   (SELECT COUNT(*) FROM passport_entries p WHERE p.user_id = u.id AND p.direction = 'taught') AS taught_count,
                   (SELECT COUNT(*) FROM passport_entries p WHERE p.user_id = u.id AND p.direction = 'learned') AS learned_count
            FROM users u
            WHERE u.id = ?
            """,
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def get_user_by_name(name: str, db_path: str | Path | None = None) -> dict[str, Any] | None:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE LOWER(name) = LOWER(?)",
            (name.strip(),),
        ).fetchone()
        return dict(row) if row else None


def get_user_badges(user: dict[str, Any]) -> list[str]:
    """Derive lightweight visual badges from real user activity."""
    badges: list[str] = []
    taught = int(user.get("taught_count", 0))
    learned = int(user.get("learned_count", 0))
    completed = int(user.get("completed_count", 0))
    credits = int(user.get("skill_credits", 0))

    if taught >= 1 and learned >= 1:
        badges.append("Reciprocal Pioneer")
    if taught >= 2:
        badges.append("Community Mentor")
    elif taught >= 1:
        badges.append("Skill Sharer")
    if learned >= 1:
        badges.append("Active Learner")
    if completed == 0:
        badges.append("New Neighbor")
    if credits >= 6:
        badges.append("Credit Steward")
    return badges[:3]


def get_user_skills(user_id: int, db_path: str | Path | None = None) -> dict[str, list[dict[str, Any]]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT s.id, s.name, s.category, us.kind
            FROM user_skills us
            JOIN skills s ON s.id = us.skill_id
            WHERE us.user_id = ?
            ORDER BY s.category ASC, s.name ASC
            """,
            (user_id,),
        ).fetchall()
    result: dict[str, list[dict[str, Any]]] = {"teach": [], "learn": []}
    for r in rows:
        item = {"id": int(r["id"]), "name": str(r["name"]), "category": str(r["category"])}
        result[str(r["kind"])].append(item)
    return result


def add_user_skill(
    user_id: int,
    skill_name: str,
    category: str,
    kind: str,
    db_path: str | Path | None = None,
) -> int:
    if kind not in ("teach", "learn"):
        raise ValueError("kind must be 'teach' or 'learn'.")
    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            skill_id = get_or_create_skill(skill_name, category, conn=conn)
            conn.execute(
                "INSERT OR IGNORE INTO user_skills (user_id, skill_id, kind) VALUES (?, ?, ?)",
                (user_id, skill_id, kind),
            )
            conn.execute("COMMIT")
            return skill_id
        except Exception:
            conn.execute("ROLLBACK")
            raise


def remove_user_skill(
    user_id: int,
    skill_id: int,
    kind: str,
    db_path: str | Path | None = None,
) -> None:
    if kind not in ("teach", "learn"):
        raise ValueError("kind must be 'teach' or 'learn'.")
    with get_connection(db_path) as conn:
        conn.execute(
            "DELETE FROM user_skills WHERE user_id = ? AND skill_id = ? AND kind = ?",
            (user_id, skill_id, kind),
        )


def update_user_profile(
    user_id: int,
    name: str,
    role: str,
    neighborhood: str,
    bio: str,
    db_path: str | Path | None = None,
) -> None:
    clean_name = name.strip()
    clean_role = role.strip()
    clean_neighborhood = neighborhood.strip()
    clean_bio = bio.strip()
    if not clean_name:
        raise ValueError("Display name cannot be empty.")
    if not clean_role:
        raise ValueError("Role cannot be empty.")
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE users
            SET name = ?, role = ?, neighborhood = ?, bio = ?, avatar_initials = ?
            WHERE id = ?
            """,
            (
                clean_name,
                clean_role,
                clean_neighborhood or "Community Hub",
                clean_bio,
                _make_initials(clean_name),
                user_id,
            ),
        )


def create_user(
    name: str,
    role: str,
    neighborhood: str,
    bio: str = "",
    initial_credits: int = 3,
    teach_skills: list[tuple[str, str]] | None = None,
    learn_skills: list[tuple[str, str]] | None = None,
    avatar_color: str | None = None,
    db_path: str | Path | None = None,
) -> int:
    clean_name = name.strip()
    clean_role = role.strip()
    if not clean_name:
        raise ValueError("Member name is required.")
    if not clean_role:
        raise ValueError("Member role is required.")
    now = _utc_now()

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            color = avatar_color or AVATAR_COLORS[count % len(AVATAR_COLORS)]
            cur = conn.execute(
                """
                INSERT INTO users (name, role, neighborhood, bio, avatar_initials, avatar_color, skill_credits, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    clean_name,
                    clean_role,
                    neighborhood.strip() or "Community Hub",
                    bio.strip(),
                    _make_initials(clean_name),
                    color,
                    int(initial_credits),
                    now,
                ),
            )
            user_id = int(cur.lastrowid)
            if initial_credits:
                conn.execute(
                    """
                    INSERT INTO credit_ledger (user_id, exchange_id, delta, reason, created_at)
                    VALUES (?, NULL, ?, ?, ?)
                    """,
                    (user_id, int(initial_credits), "Welcome starter Skill Credits", now),
                )
            for s_name, s_cat in teach_skills or []:
                if s_name.strip():
                    sid = get_or_create_skill(s_name, s_cat, conn=conn)
                    conn.execute(
                        "INSERT OR IGNORE INTO user_skills (user_id, skill_id, kind) VALUES (?, ?, 'teach')",
                        (user_id, sid),
                    )
            for s_name, s_cat in learn_skills or []:
                if s_name.strip():
                    sid = get_or_create_skill(s_name, s_cat, conn=conn)
                    conn.execute(
                        "INSERT OR IGNORE INTO user_skills (user_id, skill_id, kind) VALUES (?, ?, 'learn')",
                        (user_id, sid),
                    )
            conn.execute("COMMIT")
            return user_id
        except Exception:
            conn.execute("ROLLBACK")
            raise


def create_exchange_request(
    requester_id: int,
    provider_id: int,
    requested_skill_id: int,
    proposed_task: str,
    offered_skill_id: int | None = None,
    is_reciprocal: bool = False,
    credit_value: int = 1,
    db_path: str | Path | None = None,
) -> int:
    if requester_id == provider_id:
        raise ValueError("You cannot request an exchange with yourself.")
    clean_task = proposed_task.strip()
    if not clean_task:
        raise ValueError("Please describe a short practical task for this exchange.")
    if credit_value < 1:
        raise ValueError("Credit value must be at least 1.")

    now = _utc_now()
    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            requester = conn.execute(
                "SELECT id, skill_credits FROM users WHERE id = ?",
                (requester_id,),
            ).fetchone()
            provider = conn.execute(
                "SELECT id FROM users WHERE id = ?",
                (provider_id,),
            ).fetchone()
            if not requester or not provider:
                raise ValueError("Selected community member was not found.")
            if int(requester["skill_credits"]) < credit_value:
                raise ValueError(
                    "Insufficient Skill Credits. Teach a skill first to earn a credit before requesting a new session."
                )

            cur = conn.execute(
                """
                INSERT INTO exchanges (
                    requester_id, provider_id, requested_skill_id, offered_skill_id,
                    is_reciprocal, proposed_task, status, credit_value, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)
                """,
                (
                    requester_id,
                    provider_id,
                    requested_skill_id,
                    offered_skill_id,
                    1 if is_reciprocal else 0,
                    clean_task,
                    int(credit_value),
                    now,
                    now,
                ),
            )
            exchange_id = int(cur.lastrowid)
            conn.execute("COMMIT")
            return exchange_id
        except Exception:
            conn.execute("ROLLBACK")
            raise


def accept_exchange(
    exchange_id: int,
    actor_id: int,
    db_path: str | Path | None = None,
) -> None:
    now = _utc_now()
    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            row = conn.execute(
                "SELECT id, provider_id, status FROM exchanges WHERE id = ?",
                (exchange_id,),
            ).fetchone()
            if not row:
                raise ValueError("Exchange not found.")
            if int(row["provider_id"]) != actor_id:
                raise ValueError("Only the skill provider can accept this request.")
            if row["status"] != "pending":
                raise ValueError(f"Cannot accept an exchange with status '{row['status']}'.")
            cur = conn.execute(
                "UPDATE exchanges SET status = 'accepted', updated_at = ? WHERE id = ? AND status = 'pending'",
                (now, exchange_id),
            )
            if cur.rowcount != 1:
                raise ValueError("Exchange status changed concurrently; please refresh.")
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise


def decline_exchange(
    exchange_id: int,
    actor_id: int,
    db_path: str | Path | None = None,
) -> None:
    now = _utc_now()
    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            row = conn.execute(
                "SELECT id, provider_id, requester_id, status FROM exchanges WHERE id = ?",
                (exchange_id,),
            ).fetchone()
            if not row:
                raise ValueError("Exchange not found.")
            if actor_id not in (int(row["provider_id"]), int(row["requester_id"])):
                raise ValueError("Only participants can decline or cancel this request.")
            if row["status"] != "pending":
                raise ValueError(f"Cannot decline an exchange with status '{row['status']}'.")
            cur = conn.execute(
                "UPDATE exchanges SET status = 'declined', updated_at = ? WHERE id = ? AND status = 'pending'",
                (now, exchange_id),
            )
            if cur.rowcount != 1:
                raise ValueError("Exchange status changed concurrently; please refresh.")
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise


def update_exchange_video_url(
    exchange_id: int,
    actor_id: int,
    video_url: str,
    db_path: str | Path | None = None,
) -> str:
    """Attach, update, or clear a shared unlisted YouTube URL on an exchange."""
    normalized = normalize_youtube_url(video_url)
    now = _utc_now()
    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            row = conn.execute(
                "SELECT id, requester_id, provider_id, status FROM exchanges WHERE id = ?",
                (exchange_id,),
            ).fetchone()
            if not row:
                raise ValueError("Exchange not found.")
            if actor_id not in (int(row["requester_id"]), int(row["provider_id"])):
                raise ValueError("Only exchange participants can update the skill video URL.")
            if row["status"] not in ("accepted", "completed"):
                raise ValueError(
                    "You can attach a skill video once the exchange is accepted or completed."
                )
            conn.execute(
                "UPDATE exchanges SET video_url = ?, updated_at = ? WHERE id = ?",
                (normalized, now, exchange_id),
            )
            conn.execute("COMMIT")
            return normalized
        except Exception:
            conn.execute("ROLLBACK")
            raise


def complete_exchange(
    exchange_id: int,
    actor_id: int,
    task_note: str,
    feedback_comment: str,
    video_url: str | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Atomically complete an accepted exchange, update Skill Credits, and record Skill Passport.

    Strictly guards against double-crediting with:
      1. `BEGIN IMMEDIATE` write transaction
      2. Conditional status transition (`WHERE id = ? AND status = 'accepted'`)
      3. UNIQUE constraint on `credit_ledger(user_id, exchange_id)`
      4. UNIQUE constraint on `passport_entries(user_id, exchange_id, direction)`
    """
    clean_note = task_note.strip()
    clean_feedback = feedback_comment.strip()
    if not clean_note:
        raise ValueError("Please add a short practical task note to complete this exchange.")
    if not clean_feedback:
        raise ValueError("Please include brief peer feedback before completing this exchange.")

    now = _utc_now()
    completed_date = _today_iso()

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            ex = conn.execute(
                """
                SELECT e.*,
                       req.name AS requester_name,
                       prov.name AS provider_name,
                       sk.name AS skill_name
                FROM exchanges e
                JOIN users req ON req.id = e.requester_id
                JOIN users prov ON prov.id = e.provider_id
                JOIN skills sk ON sk.id = e.requested_skill_id
                WHERE e.id = ?
                """,
                (exchange_id,),
            ).fetchone()
            if not ex:
                raise ValueError("Exchange not found.")

            requester_id = int(ex["requester_id"])
            provider_id = int(ex["provider_id"])
            if actor_id not in (requester_id, provider_id):
                raise ValueError("Only participants can mark this exchange complete.")

            if ex["status"] == "completed":
                raise ValueError("This exchange is already completed. Double-crediting is blocked.")
            if ex["status"] != "accepted":
                raise ValueError(
                    f"Only accepted exchanges can be completed (current status: '{ex['status']}')."
                )

            existing_ledger = conn.execute(
                "SELECT COUNT(*) FROM credit_ledger WHERE exchange_id = ?",
                (exchange_id,),
            ).fetchone()[0]
            if existing_ledger > 0:
                raise ValueError("Credits have already been settled for this exchange.")

            credit_value = int(ex["credit_value"])
            if video_url is not None and video_url.strip():
                resolved_video_url = normalize_youtube_url(video_url)
            else:
                resolved_video_url = str(ex["video_url"] or "")

            # Guard transition atomically
            cur = conn.execute(
                """
                UPDATE exchanges
                SET status = 'completed',
                    completion_note = ?,
                    feedback_comment = ?,
                    video_url = ?,
                    updated_at = ?,
                    completed_at = ?
                WHERE id = ? AND status = 'accepted'
                """,
                (clean_note, clean_feedback, resolved_video_url, now, completed_date, exchange_id),
            )
            if cur.rowcount != 1:
                raise ValueError("Exchange could not be completed because it is no longer accepted.")

            # Award +credit_value to provider (teacher), deduct -credit_value from requester (learner)
            conn.execute(
                "UPDATE users SET skill_credits = skill_credits + ? WHERE id = ?",
                (credit_value, provider_id),
            )
            conn.execute(
                "UPDATE users SET skill_credits = skill_credits - ? WHERE id = ?",
                (credit_value, requester_id),
            )

            conn.execute(
                """
                INSERT INTO credit_ledger (user_id, exchange_id, delta, reason, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    provider_id,
                    exchange_id,
                    credit_value,
                    f"Taught {ex['skill_name']} to {ex['requester_name']}",
                    now,
                ),
            )
            conn.execute(
                """
                INSERT INTO credit_ledger (user_id, exchange_id, delta, reason, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    requester_id,
                    exchange_id,
                    -credit_value,
                    f"Learned {ex['skill_name']} from {ex['provider_name']}",
                    now,
                ),
            )

            # Record Skill Passport entries for both participants
            conn.execute(
                """
                INSERT INTO passport_entries (
                    user_id, exchange_id, partner_id, skill_id, direction,
                    practical_task, task_note, peer_feedback, completed_at
                )
                VALUES (?, ?, ?, ?, 'taught', ?, ?, ?, ?)
                """,
                (
                    provider_id,
                    exchange_id,
                    requester_id,
                    int(ex["requested_skill_id"]),
                    ex["proposed_task"],
                    clean_note,
                    clean_feedback,
                    completed_date,
                ),
            )
            conn.execute(
                """
                INSERT INTO passport_entries (
                    user_id, exchange_id, partner_id, skill_id, direction,
                    practical_task, task_note, peer_feedback, completed_at
                )
                VALUES (?, ?, ?, ?, 'learned', ?, ?, ?, ?)
                """,
                (
                    requester_id,
                    exchange_id,
                    provider_id,
                    int(ex["requested_skill_id"]),
                    ex["proposed_task"],
                    clean_note,
                    clean_feedback,
                    completed_date,
                ),
            )

            conn.execute("COMMIT")
            return {
                "exchange_id": exchange_id,
                "provider_id": provider_id,
                "requester_id": requester_id,
                "credit_value": credit_value,
                "skill_name": str(ex["skill_name"]),
                "completed_at": completed_date,
            }
        except Exception:
            conn.execute("ROLLBACK")
            raise


def get_exchanges_for_user(
    user_id: int,
    db_path: str | Path | None = None,
) -> dict[str, list[dict[str, Any]]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT e.*,
                   req.name AS requester_name,
                   req.role AS requester_role,
                   req.avatar_initials AS requester_initials,
                   req.avatar_color AS requester_color,
                   prov.name AS provider_name,
                   prov.role AS provider_role,
                   prov.avatar_initials AS provider_initials,
                   prov.avatar_color AS provider_color,
                   sk.name AS requested_skill_name,
                   sk.category AS requested_skill_category,
                   off.name AS offered_skill_name
            FROM exchanges e
            JOIN users req ON req.id = e.requester_id
            JOIN users prov ON prov.id = e.provider_id
            JOIN skills sk ON sk.id = e.requested_skill_id
            LEFT JOIN skills off ON off.id = e.offered_skill_id
            WHERE e.requester_id = ? OR e.provider_id = ?
            ORDER BY e.id DESC
            """,
            (user_id, user_id),
        ).fetchall()

    grouped: dict[str, list[dict[str, Any]]] = {
        "incoming": [],
        "sent": [],
        "active": [],
        "completed": [],
        "declined": [],
    }
    for r in rows:
        item = dict(r)
        status = str(item["status"])
        if status == "pending":
            if int(item["provider_id"]) == user_id:
                grouped["incoming"].append(item)
            else:
                grouped["sent"].append(item)
        elif status == "accepted":
            grouped["active"].append(item)
        elif status == "completed":
            grouped["completed"].append(item)
        else:
            grouped["declined"].append(item)
    return grouped


def get_passport_for_user(
    user_id: int,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT p.*,
                   s.name AS skill_name,
                   s.category AS skill_category,
                   partner.name AS partner_name,
                   partner.role AS partner_role,
                   partner.neighborhood AS partner_neighborhood,
                   e.video_url AS video_url
            FROM passport_entries p
            JOIN skills s ON s.id = p.skill_id
            JOIN users partner ON partner.id = p.partner_id
            JOIN exchanges e ON e.id = p.exchange_id
            WHERE p.user_id = ?
            ORDER BY p.completed_at DESC, p.id DESC
            """,
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_credit_ledger_for_user(
    user_id: int,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, exchange_id, delta, reason, created_at
            FROM credit_ledger
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_platform_stats(db_path: str | Path | None = None) -> dict[str, int]:
    with get_connection(db_path) as conn:
        members = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        active = conn.execute(
            "SELECT COUNT(*) FROM exchanges WHERE status IN ('pending', 'accepted')"
        ).fetchone()[0]
        completed = conn.execute(
            "SELECT COUNT(*) FROM exchanges WHERE status = 'completed'"
        ).fetchone()[0]
        reciprocal = conn.execute(
            "SELECT COUNT(*) FROM exchanges WHERE is_reciprocal = 1"
        ).fetchone()[0]
    return {
        "community_members": int(members),
        "active_exchanges": int(active),
        "completed_tasks": int(completed),
        "reciprocal_exchanges": int(reciprocal),
    }


def build_passport_markdown(user_id: int, db_path: str | Path | None = None) -> str:
    """Export a portable Markdown summary of the user's Skill Passport."""
    user = get_user(user_id, db_path=db_path)
    if not user:
        return ""
    skills = get_user_skills(user_id, db_path=db_path)
    entries = get_passport_for_user(user_id, db_path=db_path)
    teach_list = ", ".join(s["name"] for s in skills["teach"]) or "None listed yet"
    learn_list = ", ".join(s["name"] for s in skills["learn"]) or "None listed yet"

    lines = [
        f"# SkillLoop Skill Passport — {user['name']}",
        "",
        f"- **Role:** {user['role']}",
        f"- **Neighborhood:** {user['neighborhood']}",
        f"- **Skill Credits Balance:** {user['skill_credits']}",
        f"- **Completed Practical Tasks:** {len(entries)}",
        f"- **Skills Offered:** {teach_list}",
        f"- **Skills Learning:** {learn_list}",
        f"- **Exported:** {_today_iso()}",
        "",
        "> **Honest Disclaimer:** Skill Passport records practical tasks and peer feedback — "
        "it is not a professional or academic certification.",
        "",
        "---",
        "",
        "## Completed Practical Exchanges",
        "",
    ]
    if not entries:
        lines.append("_No completed exchanges recorded yet. Complete an exchange to build your passport._")
    else:
        for e in entries:
            direction_label = "TAUGHT" if e["direction"] == "taught" else "LEARNED"
            lines.extend(
                [
                    f"### [{direction_label}] {e['skill_name']} ({e['skill_category']}) — {e['completed_at']}",
                    f"- **Exchange Partner:** {e['partner_name']} ({e['partner_role']})",
                    f"- **Practical Task:** {e['practical_task']}",
                    f"- **Completion Note:** {e['task_note']}",
                    f"- **Peer Feedback:** \"{e['peer_feedback']}\"",
                    *([f"- **Skill Video:** {e['video_url']}"] if e.get("video_url") else []),
                    "",
                ]
            )
    return "\n".join(lines).strip() + "\n"
