"""Seed data for SkillLoop Ideathon '26 showcase.

Creates 8 realistic community members with guaranteed two-way reciprocal pairs,
one-way matches, and a balanced history of pending, accepted, completed, and
declined exchanges so every tab is lively on first launch.
"""

from __future__ import annotations

from pathlib import Path

from db import AVATAR_COLORS, get_connection, get_or_create_skill

SEED_MEMBERS = [
    {
        "name": "Aarav Mehta",
        "role": "CS Student",
        "neighborhood": "Koramangala",
        "bio": "Final-year undergrad who loves breaking down Python and spreadsheets into practical weekend mini-projects.",
        "starter_credits": 5,
        "color": AVATAR_COLORS[0],
        "teach": [
            ("Python Basics", "Tech"),
            ("Excel Formulas", "Tech"),
            ("Calculus Tutoring", "Academics"),
        ],
        "learn": [
            ("Graphic Design", "Design"),
            ("Video Editing", "Design"),
            ("Guitar Chords", "Music"),
        ],
    },
    {
        "name": "Priya Nair",
        "role": "Freelance Designer",
        "neighborhood": "Indiranagar",
        "bio": "Visual designer helping small shops and student clubs create crisp posters, pitch decks, and brand kits.",
        "starter_credits": 4,
        "color": AVATAR_COLORS[3],
        "teach": [
            ("Graphic Design", "Design"),
            ("Canva Layout", "Design"),
            ("Poster Typography", "Design"),
        ],
        "learn": [
            ("Python Basics", "Tech"),
            ("Excel Formulas", "Tech"),
        ],
    },
    {
        "name": "Kabir Sharma",
        "role": "Retired Engineer",
        "neighborhood": "Jayanagar",
        "bio": "Spent 32 years in mechanical drafting. Now happily teaching weekend guitar and CAD basics to neighbors.",
        "starter_credits": 6,
        "color": AVATAR_COLORS[2],
        "teach": [
            ("Guitar Chords", "Music"),
            ("AutoCAD Basics", "Tech"),
            ("Chess Strategy", "Academics"),
        ],
        "learn": [
            ("Spoken English", "Languages"),
            ("Video Editing", "Design"),
        ],
    },
    {
        "name": "Ananya Verma",
        "role": "English Teacher",
        "neighborhood": "Malleshwaram",
        "bio": "Community college educator coaching confident speaking, interviews, and concise resume storytelling.",
        "starter_credits": 5,
        "color": AVATAR_COLORS[1],
        "teach": [
            ("Spoken English", "Languages"),
            ("Resume Writing", "Academics"),
            ("Public Speaking", "Languages"),
        ],
        "learn": [
            ("Guitar Chords", "Music"),
            ("Pottery Basics", "Crafts"),
        ],
    },
    {
        "name": "Dev Patel",
        "role": "Video Creator",
        "neighborhood": "HSR Layout",
        "bio": "Cuts short documentaries and mobile reels on a laptop. Always keen to pick up engineering and craft skills.",
        "starter_credits": 4,
        "color": AVATAR_COLORS[4],
        "teach": [
            ("Video Editing", "Design"),
            ("Mobile Photography", "Design"),
            ("Audio Cleanup", "Music"),
        ],
        "learn": [
            ("AutoCAD Basics", "Tech"),
            ("Python Basics", "Tech"),
            ("Woodworking Joinery", "Crafts"),
        ],
    },
    {
        "name": "Meera Iyer",
        "role": "Ceramic Artisan",
        "neighborhood": "Whitefield",
        "bio": "Runs a home pottery wheel studio. Enjoys slow crafts, watercolor sketching, and conversational Tamil circles.",
        "starter_credits": 5,
        "color": AVATAR_COLORS[5],
        "teach": [
            ("Pottery Basics", "Crafts"),
            ("Watercolor Sketching", "Design"),
            ("Tamil Conversation", "Languages"),
        ],
        "learn": [
            ("Mobile Photography", "Design"),
            ("Excel Formulas", "Tech"),
        ],
    },
    {
        "name": "Rohan Kulkarni",
        "role": "Carpentry Apprentice",
        "neighborhood": "Rajajinagar",
        "bio": "Builds sturdy study desks and repairs neighborhood cycles. Looking to sharpen design and job-application skills.",
        "starter_credits": 4,
        "color": AVATAR_COLORS[7],
        "teach": [
            ("Woodworking Joinery", "Crafts"),
            ("Bike Repair Basics", "Crafts"),
            ("Hindi Conversation", "Languages"),
        ],
        "learn": [
            ("Canva Layout", "Design"),
            ("Resume Writing", "Academics"),
        ],
    },
    {
        "name": "Zoya Khan",
        "role": "Architecture Student",
        "neighborhood": "Hebbal",
        "bio": "Balances studio deadlines with calligraphy workshops and peer study-planning sessions at the local library.",
        "starter_credits": 4,
        "color": AVATAR_COLORS[6],
        "teach": [
            ("Sketching Basics", "Design"),
            ("Urdu Calligraphy", "Crafts"),
            ("Study Planning", "Academics"),
        ],
        "learn": [
            ("Python Basics", "Tech"),
            ("Public Speaking", "Languages"),
            ("Tamil Conversation", "Languages"),
        ],
    },
]


def _initials(name: str) -> str:
    parts = name.split()
    return (parts[0][0] + parts[-1][0]).upper() if len(parts) >= 2 else name[:2].upper()


def seed_database(db_path: str | Path | None = None) -> None:
    """Populate a freshly initialized SkillLoop database with curated demo data."""
    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            user_ids: dict[str, int] = {}
            skill_ids: dict[str, int] = {}

            for member in SEED_MEMBERS:
                cur = conn.execute(
                    """
                    INSERT INTO users (name, role, neighborhood, bio, avatar_initials, avatar_color, skill_credits, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        member["name"],
                        member["role"],
                        member["neighborhood"],
                        member["bio"],
                        _initials(member["name"]),
                        member["color"],
                        member["starter_credits"],
                        "2026-12-01 09:00 UTC",
                    ),
                )
                uid = int(cur.lastrowid)
                user_ids[member["name"]] = uid

                conn.execute(
                    """
                    INSERT INTO credit_ledger (user_id, exchange_id, delta, reason, created_at)
                    VALUES (?, NULL, ?, ?, ?)
                    """,
                    (uid, member["starter_credits"], "Starter community Skill Credits", "2026-12-01 09:00 UTC"),
                )

                for s_name, s_cat in member["teach"]:
                    sid = get_or_create_skill(s_name, s_cat, conn=conn)
                    skill_ids[s_name] = sid
                    conn.execute(
                        "INSERT OR IGNORE INTO user_skills (user_id, skill_id, kind) VALUES (?, ?, 'teach')",
                        (uid, sid),
                    )
                for s_name, s_cat in member["learn"]:
                    sid = get_or_create_skill(s_name, s_cat, conn=conn)
                    skill_ids[s_name] = sid
                    conn.execute(
                        "INSERT OR IGNORE INTO user_skills (user_id, skill_id, kind) VALUES (?, ?, 'learn')",
                        (uid, sid),
                    )

            # Seed completed exchanges with reconciled credit ledger & passport entries
            completed_seed = [
                {
                    "requester": "Priya Nair",
                    "provider": "Aarav Mehta",
                    "skill": "Python Basics",
                    "offered": "Graphic Design",
                    "reciprocal": 1,
                    "task": "Write a 20-line Python script that renames exported poster PNGs by client folder.",
                    "note": "Walked through pathlib, loops, and dry-run previews; Priya ran the script on 35 real design exports.",
                    "feedback": "Super patient walkthrough—saved me hours of manual renaming this week!",
                    "date": "2026-12-10",
                    "ts": "2026-12-10 17:30 UTC",
                },
                {
                    "requester": "Aarav Mehta",
                    "provider": "Priya Nair",
                    "skill": "Graphic Design",
                    "offered": "Python Basics",
                    "reciprocal": 1,
                    "task": "Design a clean one-page Ideathon pitch poster using a 3-color grid.",
                    "note": "Built visual hierarchy, paired two readable fonts, and exported both print and slide versions.",
                    "feedback": "Learned more about spacing and contrast in 45 minutes than watching ten tutorials.",
                    "date": "2026-12-14",
                    "ts": "2026-12-14 18:10 UTC",
                },
                {
                    "requester": "Ananya Verma",
                    "provider": "Kabir Sharma",
                    "skill": "Guitar Chords",
                    "offered": "Spoken English",
                    "reciprocal": 1,
                    "task": "Play smooth G–C–D–Em chord transitions with a steady 4/4 strumming pattern.",
                    "note": "Practiced finger placement, anchor fingers, and played one full chorus at 72 BPM.",
                    "feedback": "Kabir broke down the tricky G-to-C switch so clearly that it finally clicked.",
                    "date": "2026-12-16",
                    "ts": "2026-12-16 11:20 UTC",
                },
                {
                    "requester": "Rohan Kulkarni",
                    "provider": "Ananya Verma",
                    "skill": "Resume Writing",
                    "offered": None,
                    "reciprocal": 0,
                    "task": "Draft a concise one-page craft portfolio resume highlighting three completed furniture builds.",
                    "note": "Turned workshop notes into action-led bullet points and rehearsed a 30-second intro.",
                    "feedback": "Warm, practical coaching—I feel ready to share my resume with local studios.",
                    "date": "2026-12-19",
                    "ts": "2026-12-19 16:00 UTC",
                },
            ]

            for ex in completed_seed:
                req_id = user_ids[ex["requester"]]
                prov_id = user_ids[ex["provider"]]
                sk_id = skill_ids[ex["skill"]]
                off_id = skill_ids[ex["offered"]] if ex["offered"] else None

                cur = conn.execute(
                    """
                    INSERT INTO exchanges (
                        requester_id, provider_id, requested_skill_id, offered_skill_id,
                        is_reciprocal, proposed_task, status, completion_note, feedback_comment,
                        credit_value, created_at, updated_at, completed_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, 'completed', ?, ?, 1, ?, ?, ?)
                    """,
                    (
                        req_id,
                        prov_id,
                        sk_id,
                        off_id,
                        ex["reciprocal"],
                        ex["task"],
                        ex["note"],
                        ex["feedback"],
                        ex["ts"],
                        ex["ts"],
                        ex["date"],
                    ),
                )
                ex_id = int(cur.lastrowid)

                conn.execute("UPDATE users SET skill_credits = skill_credits + 1 WHERE id = ?", (prov_id,))
                conn.execute("UPDATE users SET skill_credits = skill_credits - 1 WHERE id = ?", (req_id,))

                conn.execute(
                    """
                    INSERT INTO credit_ledger (user_id, exchange_id, delta, reason, created_at)
                    VALUES (?, ?, 1, ?, ?)
                    """,
                    (prov_id, ex_id, f"Taught {ex['skill']} to {ex['requester']}", ex["ts"]),
                )
                conn.execute(
                    """
                    INSERT INTO credit_ledger (user_id, exchange_id, delta, reason, created_at)
                    VALUES (?, ?, -1, ?, ?)
                    """,
                    (req_id, ex_id, f"Learned {ex['skill']} from {ex['provider']}", ex["ts"]),
                )

                conn.execute(
                    """
                    INSERT INTO passport_entries (
                        user_id, exchange_id, partner_id, skill_id, direction,
                        practical_task, task_note, peer_feedback, completed_at
                    )
                    VALUES (?, ?, ?, ?, 'taught', ?, ?, ?, ?)
                    """,
                    (prov_id, ex_id, req_id, sk_id, ex["task"], ex["note"], ex["feedback"], ex["date"]),
                )
                conn.execute(
                    """
                    INSERT INTO passport_entries (
                        user_id, exchange_id, partner_id, skill_id, direction,
                        practical_task, task_note, peer_feedback, completed_at
                    )
                    VALUES (?, ?, ?, ?, 'learned', ?, ?, ?, ?)
                    """,
                    (req_id, ex_id, prov_id, sk_id, ex["task"], ex["note"], ex["feedback"], ex["date"]),
                )

            # Active (accepted) exchanges ready for live completion demo
            accepted_seed = [
                (
                    "Aarav Mehta",
                    "Dev Patel",
                    "Video Editing",
                    "Python Basics",
                    1,
                    "Trim a 60-second showcase clip with clean captions and balanced voiceover.",
                    "2026-12-22 10:15 UTC",
                ),
                (
                    "Dev Patel",
                    "Kabir Sharma",
                    "AutoCAD Basics",
                    "Video Editing",
                    1,
                    "Sketch a dimensioned floor-plan wall layout for a small studio desk setup.",
                    "2026-12-23 14:40 UTC",
                ),
            ]
            for req, prov, sk, off, recip, task, ts in accepted_seed:
                conn.execute(
                    """
                    INSERT INTO exchanges (
                        requester_id, provider_id, requested_skill_id, offered_skill_id,
                        is_reciprocal, proposed_task, status, credit_value, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, 'accepted', 1, ?, ?)
                    """,
                    (user_ids[req], user_ids[prov], skill_ids[sk], skill_ids[off] if off else None, recip, task, ts, ts),
                )

            # Pending requests (1 incoming for Aarav, 1 sent by Aarav)
            pending_seed = [
                (
                    "Zoya Khan",
                    "Aarav Mehta",
                    "Python Basics",
                    None,
                    0,
                    "Build a small script that calculates daylight study-hour totals from a CSV log.",
                    "2026-12-24 19:05 UTC",
                ),
                (
                    "Aarav Mehta",
                    "Kabir Sharma",
                    "Guitar Chords",
                    None,
                    0,
                    "Practice three open chords (C, G, D) and learn a clean thumb-strum rhythm.",
                    "2026-12-25 08:30 UTC",
                ),
            ]
            for req, prov, sk, off, recip, task, ts in pending_seed:
                conn.execute(
                    """
                    INSERT INTO exchanges (
                        requester_id, provider_id, requested_skill_id, offered_skill_id,
                        is_reciprocal, proposed_task, status, credit_value, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, 'pending', 1, ?, ?)
                    """,
                    (user_ids[req], user_ids[prov], skill_ids[sk], skill_ids[off] if off else None, recip, task, ts, ts),
                )

            # One declined request to demonstrate the full state machine
            conn.execute(
                """
                INSERT INTO exchanges (
                    requester_id, provider_id, requested_skill_id, offered_skill_id,
                    is_reciprocal, proposed_task, status, credit_value, created_at, updated_at
                )
                VALUES (?, ?, ?, NULL, 0, ?, 'declined', 1, '2026-12-12 12:00 UTC', '2026-12-13 09:00 UTC')
                """,
                (
                    user_ids["Meera Iyer"],
                    user_ids["Aarav Mehta"],
                    skill_ids["Excel Formulas"],
                    "Create a kiln-firing cost sheet using SUMIF and basic margin formulas.",
                ),
            )

            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
