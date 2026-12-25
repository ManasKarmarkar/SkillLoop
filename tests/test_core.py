"""Core logic tests for SkillLoop matching, credit settlement, and double-credit protection."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import db
import matching


@pytest.fixture
def temp_db(tmp_path: Path) -> Path:
    path = tmp_path / "test_skillloop.db"
    db.init_db(path)
    return path


def test_two_way_reciprocal_matching(temp_db: Path) -> None:
    """Aarav <-> Priya (Python Basics <-> Graphic Design) and Kabir <-> Ananya (Guitar Chords <-> Spoken English)."""
    aarav = db.get_user_by_name("Aarav Mehta", db_path=temp_db)
    assert aarav is not None

    aarav_matches = matching.find_matches(aarav["id"], db_path=temp_db)
    recip_names = [m["user"]["name"] for m in aarav_matches["reciprocal"]]
    assert "Priya Nair" in recip_names

    priya_match = next(m for m in aarav_matches["reciprocal"] if m["user"]["name"] == "Priya Nair")
    assert priya_match["is_reciprocal"] is True
    assert any(s["name"] == "Python Basics" for s in priya_match["you_teach"])
    assert any(s["name"] == "Graphic Design" for s in priya_match["they_teach"])
    assert "Python Basics" in priya_match["explanation"]
    assert "Graphic Design" in priya_match["explanation"]

    kabir = db.get_user_by_name("Kabir Sharma", db_path=temp_db)
    assert kabir is not None
    kabir_matches = matching.find_matches(kabir["id"], db_path=temp_db)
    kabir_recip = {m["user"]["name"]: m for m in kabir_matches["reciprocal"]}
    assert "Ananya Verma" in kabir_recip
    assert "Dev Patel" in kabir_recip
    assert any(s["name"] == "Guitar Chords" for s in kabir_recip["Ananya Verma"]["you_teach"])
    assert any(s["name"] == "Spoken English" for s in kabir_recip["Ananya Verma"]["they_teach"])


def test_one_way_matching_fallback(temp_db: Path) -> None:
    """One-way matching returns providers when there is no reverse skill overlap."""
    aarav = db.get_user_by_name("Aarav Mehta", db_path=temp_db)
    assert aarav is not None
    aarav_matches = matching.find_matches(aarav["id"], db_path=temp_db)
    one_way_names = [m["user"]["name"] for m in aarav_matches["one_way"]]
    assert "Kabir Sharma" in one_way_names
    assert "Kabir Sharma" not in [m["user"]["name"] for m in aarav_matches["reciprocal"]]

    # Brand new learner with no offered skills gets one-way fallback matches only
    newcomer_id = db.create_user(
        name="Riya Sen",
        role="Student",
        neighborhood="Indiranagar",
        bio="Just joined to learn pottery.",
        initial_credits=3,
        teach_skills=[],
        learn_skills=[("Pottery Basics", "Crafts")],
        db_path=temp_db,
    )
    newcomer_matches = matching.find_matches(newcomer_id, db_path=temp_db)
    assert newcomer_matches["reciprocal"] == []
    assert [m["user"]["name"] for m in newcomer_matches["one_way"]] == ["Meera Iyer"]
    assert "Pottery Basics" in newcomer_matches["one_way"][0]["explanation"]


def test_complete_exchange_updates_credits_and_blocks_double_crediting(temp_db: Path) -> None:
    """Completing an accepted exchange transfers +1/-1 credits once and strictly rejects repeat completion."""
    aarav = db.get_user_by_name("Aarav Mehta", db_path=temp_db)
    dev = db.get_user_by_name("Dev Patel", db_path=temp_db)
    assert aarav is not None and dev is not None

    aarav_before = db.get_user(aarav["id"], db_path=temp_db)
    dev_before = db.get_user(dev["id"], db_path=temp_db)
    assert aarav_before is not None and dev_before is not None

    # Find the seeded accepted exchange where Dev teaches Aarav "Video Editing"
    aarav_exchanges = db.get_exchanges_for_user(aarav["id"], db_path=temp_db)
    accepted = [
        e for e in aarav_exchanges["active"]
        if e["provider_id"] == dev["id"] and e["requested_skill_name"] == "Video Editing"
    ]
    assert len(accepted) == 1
    exchange_id = int(accepted[0]["id"])

    result = db.complete_exchange(
        exchange_id=exchange_id,
        actor_id=aarav["id"],
        task_note="Edited a 60-second demo reel with captions and audio leveling.",
        feedback_comment="Crystal-clear pacing tips from Dev!",
        db_path=temp_db,
    )
    assert result["credit_value"] == 1

    aarav_after = db.get_user(aarav["id"], db_path=temp_db)
    dev_after = db.get_user(dev["id"], db_path=temp_db)
    assert aarav_after is not None and dev_after is not None
    assert aarav_after["skill_credits"] == aarav_before["skill_credits"] - 1
    assert dev_after["skill_credits"] == dev_before["skill_credits"] + 1

    aarav_passport = db.get_passport_for_user(aarav["id"], db_path=temp_db)
    dev_passport = db.get_passport_for_user(dev["id"], db_path=temp_db)
    assert any(p["exchange_id"] == exchange_id and p["direction"] == "learned" for p in aarav_passport)
    assert any(p["exchange_id"] == exchange_id and p["direction"] == "taught" for p in dev_passport)

    ledger_aarav_count = len(db.get_credit_ledger_for_user(aarav["id"], db_path=temp_db))
    ledger_dev_count = len(db.get_credit_ledger_for_user(dev["id"], db_path=temp_db))

    # Attempting to complete the same exchange a second time must fail without altering credits or passport
    with pytest.raises(ValueError, match="already completed|Double-crediting"):
        db.complete_exchange(
            exchange_id=exchange_id,
            actor_id=dev["id"],
            task_note="Duplicate submission attempt.",
            feedback_comment="Should be blocked.",
            db_path=temp_db,
        )

    assert db.get_user(aarav["id"], db_path=temp_db)["skill_credits"] == aarav_after["skill_credits"]
    assert db.get_user(dev["id"], db_path=temp_db)["skill_credits"] == dev_after["skill_credits"]
    assert len(db.get_credit_ledger_for_user(aarav["id"], db_path=temp_db)) == ledger_aarav_count
    assert len(db.get_credit_ledger_for_user(dev["id"], db_path=temp_db)) == ledger_dev_count


def test_pending_exchange_cannot_skip_accept(temp_db: Path) -> None:
    """Completing a pending exchange directly must raise ValueError."""
    aarav = db.get_user_by_name("Aarav Mehta", db_path=temp_db)
    assert aarav is not None
    incoming = db.get_exchanges_for_user(aarav["id"], db_path=temp_db)["incoming"]
    assert len(incoming) >= 1
    with pytest.raises(ValueError, match="Only accepted exchanges"):
        db.complete_exchange(
            exchange_id=int(incoming[0]["id"]),
            actor_id=aarav["id"],
            task_note="Tried to finish before accept.",
            feedback_comment="Should fail.",
            db_path=temp_db,
        )


def test_reset_db_restores_seeded_state(temp_db: Path) -> None:
    db.create_user(
        name="Temp Member",
        role="Tester",
        neighborhood="Test Area",
        db_path=temp_db,
    )
    assert len(db.get_all_users(db_path=temp_db)) == 9
    db.reset_db(db_path=temp_db)
    assert len(db.get_all_users(db_path=temp_db)) == 8
