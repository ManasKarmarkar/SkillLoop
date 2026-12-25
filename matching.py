"""Explainable, rule-based reciprocal matching engine for SkillLoop.

No black-box ML or external APIs: every match comes with a human-readable
reason showing exact overlapping skills.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from db import get_all_users, get_user_skills


def _format_skill_list(skills: list[dict[str, Any]], limit: int = 2) -> str:
    names = [s["name"] for s in skills[:limit]]
    extra = len(skills) - limit
    base = ", ".join(names)
    return f"{base} +{extra} more" if extra > 0 else base


def find_matches(
    user_id: int,
    db_path: str | Path | None = None,
    search_query: str = "",
    categories: list[str] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Return transparent two-way reciprocal matches and one-way fallback matches.

    Definitions:
      - Two-Way Reciprocal: Active user teaches >=1 skill the other wants to learn
        AND the other teaches >=1 skill the active user wants to learn.
      - One-Way Match: The other teaches >=1 skill the active user wants to learn,
        without a reverse skill overlap yet.
    """
    active_skills = get_user_skills(user_id, db_path=db_path)
    my_teach_by_id = {s["id"]: s for s in active_skills["teach"]}
    my_learn_by_id = {s["id"]: s for s in active_skills["learn"]}

    query = search_query.strip().lower()
    active_categories = {c.strip().lower() for c in (categories or []) if c.strip()}

    reciprocal: list[dict[str, Any]] = []
    one_way: list[dict[str, Any]] = []

    for candidate in get_all_users(db_path=db_path):
        cid = int(candidate["id"])
        if cid == user_id:
            continue

        c_skills = get_user_skills(cid, db_path=db_path)
        their_teach_by_id = {s["id"]: s for s in c_skills["teach"]}
        their_learn_by_id = {s["id"]: s for s in c_skills["learn"]}

        # Skills they teach that I want to learn
        they_teach_match = [
            their_teach_by_id[sid]
            for sid in their_teach_by_id
            if sid in my_learn_by_id
        ]
        if not they_teach_match:
            continue

        # Skills I teach that they want to learn
        you_teach_match = [
            my_teach_by_id[sid]
            for sid in my_teach_by_id
            if sid in their_learn_by_id
        ]

        is_reciprocal = len(you_teach_match) > 0
        all_matched_skills = they_teach_match + you_teach_match
        match_categories = sorted({s["category"] for s in all_matched_skills})
        candidate_categories = sorted({s["category"] for s in (c_skills["teach"] + c_skills["learn"])})

        # Category filter matches any matched skill category (or taught skill matching filter)
        if active_categories:
            taught_cats = {s["category"].lower() for s in they_teach_match}
            matched_cats_lower = {c.lower() for c in match_categories}
            if not (active_categories & (taught_cats | matched_cats_lower)):
                continue

        # Case-insensitive search across name, role, neighborhood, skills, and categories
        if query:
            haystack = " ".join(
                [
                    candidate["name"],
                    candidate["role"],
                    candidate["neighborhood"],
                    candidate["bio"],
                    " ".join(s["name"] for s in c_skills["teach"]),
                    " ".join(s["category"] for s in c_skills["teach"]),
                    " ".join(s["name"] for s in you_teach_match),
                ]
            ).lower()
            if query not in haystack:
                continue

        if is_reciprocal:
            primary_you = you_teach_match[0]["name"]
            primary_them = they_teach_match[0]["name"]
            if len(you_teach_match) == 1 and len(they_teach_match) == 1:
                explanation = f"You teach {primary_you} ↔ They teach {primary_them}"
            else:
                explanation = (
                    f"You teach {_format_skill_list(you_teach_match)} "
                    f"↔ They teach {_format_skill_list(they_teach_match)}"
                )
            score = 100 + 15 * (len(they_teach_match) + len(you_teach_match))
        else:
            explanation = (
                f"They teach {_format_skill_list(they_teach_match)} — matches what you want to learn"
            )
            score = 40 + 10 * len(they_teach_match)

        record = {
            "user": candidate,
            "is_reciprocal": is_reciprocal,
            "they_teach": they_teach_match,
            "you_teach": you_teach_match,
            "all_they_teach": c_skills["teach"],
            "all_they_learn": c_skills["learn"],
            "match_categories": match_categories,
            "candidate_categories": candidate_categories,
            "explanation": explanation,
            "score": score,
        }

        if is_reciprocal:
            reciprocal.append(record)
        else:
            one_way.append(record)

    reciprocal.sort(key=lambda r: (-r["score"], r["user"]["name"]))
    one_way.sort(key=lambda r: (-r["score"], r["user"]["name"]))

    return {"reciprocal": reciprocal, "one_way": one_way}
