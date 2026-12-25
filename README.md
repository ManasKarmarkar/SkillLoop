# SkillLoop — Ideathon '26 Showcase

**SkillLoop** is a community reciprocal skill-exchange platform built with **Python, Streamlit, and SQLite**.

> *"Don't just search for a classroom. Discover the teacher around you."*

## Features
- **Frictionless Demo Mode**: Sidebar switcher for 8 pre-seeded community members (no login/auth wall) + 1-click **Reset Demo Database** button.
- **Demo Showcase**: Hero banner aligned with **SDG 4, SDG 10, and SDG 17**, live SQLite metrics, 3-step visual strip, automatic local demo video detection in `assets/`, and optional YouTube/URL backup.
- **Explainable Match Feed**: Transparent rule-based matching highlighting **Two-Way Reciprocal Matches** first (e.g. *Python Basics ↔ Graphic Design*) plus **One-Way Matches**, search, category filters, and inline exchange requests.
- **Exchange Hub**: Full state machine (`pending` → `accepted` → `completed` / `declined`) with atomic SQLite transaction settlement (`+1` Skill Credit to teacher, `−1` to learner) and strict double-credit protection.
- **Skill Passport**: Peer-evidenced record of completed practical tasks and feedback, with an honest non-certification disclaimer and downloadable `.md` / `.txt` summary.
- **Profile & Live Onboarding**: Edit display name, role, neighborhood, bio, skills taught/wanted, and create new demo members live on stage.

## Architecture
- `app.py` — Streamlit UI (5 tabs + sidebar demo controls)
- `db.py` — SQLite schema, transactions, credit ledger, and Skill Passport queries
- `matching.py` — Explainable rule-based reciprocal and one-way matching
- `seed.py` — 8 realistic community members with guaranteed reciprocal pairs and seeded exchanges
- `styles.py` — Dark-mode-friendly custom CSS and HTML card renderers
- `tests/test_core.py` — `pytest` verification for matching, credit settlement, and double-credit protection

## Quick Start
```bash
pip install -r requirements.txt
pytest
streamlit run app.py
```

The database (`skillloop.db`) is automatically created and seeded on first run.
