"""SkillLoop — Community Reciprocal Skill-Exchange Platform (Ideathon '26)."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

import db
import matching
import styles

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
VIDEO_EXTENSIONS = (".mp4", ".mov", ".webm")

st.set_page_config(
    page_title="SkillLoop — Community Skill Exchange",
    page_icon="⇄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Ensure database exists & is seeded on first run
db.init_db()
st.markdown(styles.CUSTOM_CSS, unsafe_allow_html=True)


def find_demo_video() -> Path | None:
    """Detect local demo video in assets/ (prefer demo.mp4, else first matching file)."""
    if not ASSETS_DIR.exists():
        return None
    preferred = ASSETS_DIR / "demo.mp4"
    if preferred.exists() and preferred.is_file():
        return preferred
    candidates = sorted(
        p for p in ASSETS_DIR.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS
    )
    return candidates[0] if candidates else None


# ---------------------------------------------------------------------------
# Sidebar Controls & Frictionless Demo Switcher
# ---------------------------------------------------------------------------
users = db.get_all_users()
if not users:
    db.reset_db()
    users = db.get_all_users()

user_ids = [int(u["id"]) for u in users]
user_map = {int(u["id"]): u for u in users}

if "active_user_id" not in st.session_state or st.session_state["active_user_id"] not in user_map:
    st.session_state["active_user_id"] = user_ids[0]

with st.sidebar:
    st.markdown(
        """
        <div class="sl-brand">
            <div class="sl-brand-mark">⇄</div>
            <div>
                <div class="sl-brand-title">SkillLoop</div>
                <div class="sl-brand-sub">Ideathon '26 Showcase</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.caption("DEMO MODE · NO LOGIN REQUIRED")
    selected_id = st.selectbox(
        "Active Community Member",
        options=user_ids,
        index=user_ids.index(st.session_state["active_user_id"]),
        format_func=lambda uid: f"{user_map[uid]['name']} ({user_map[uid]['role']})",
        key="user_switcher_select",
    )
    if selected_id != st.session_state["active_user_id"]:
        st.session_state["active_user_id"] = selected_id
        st.rerun()

    active_user = db.get_user(st.session_state["active_user_id"])
    assert active_user is not None
    badges = db.get_user_badges(active_user)
    st.markdown(styles.render_sidebar_user_card(active_user, badges), unsafe_allow_html=True)

    active_skills = db.get_user_skills(active_user["id"])
    with st.expander("Quick Skill Snapshot", expanded=False):
        st.markdown("**Teaches:**")
        st.markdown(
            styles.render_pills([s["name"] for s in active_skills["teach"]], "sl-pill-indigo")
            or "<span style='color:#94a3b8;font-size:0.82rem;'>None yet</span>",
            unsafe_allow_html=True,
        )
        st.markdown("**Wants to learn:**")
        st.markdown(
            styles.render_pills([s["name"] for s in active_skills["learn"]], "sl-pill-amber")
            or "<span style='color:#94a3b8;font-size:0.82rem;'>None yet</span>",
            unsafe_allow_html=True,
        )

    st.divider()
    st.caption("Live Judging Safety Net")
    if st.button("Reset Demo Database", use_container_width=True, help="Restore the clean seeded SQLite state."):
        db.reset_db()
        fresh_users = db.get_all_users()
        st.session_state["active_user_id"] = int(fresh_users[0]["id"])
        st.session_state.pop("user_switcher_select", None)
        st.toast("Demo database reset to its clean seeded state.", icon="✅")
        st.rerun()

    st.markdown(
        "<div style='font-size:0.74rem;color:#64748b;margin-top:0.6rem;line-height:1.45;'>"
        "Local SQLite · Non-monetary Skill Credits · Zero external AI APIs"
        "</div>",
        unsafe_allow_html=True,
    )

active_user_id = int(active_user["id"])

# ---------------------------------------------------------------------------
# 5 Main Views (Tabs)
# ---------------------------------------------------------------------------
tab_showcase, tab_matches, tab_exchanges, tab_passport, tab_profile = st.tabs(
    [
        "Demo Showcase",
        "Match Feed",
        "Exchange Hub",
        "Skill Passport",
        "Profile",
    ]
)


# ===========================================================================
# TAB 1 — DEMO SHOWCASE
# ===========================================================================
with tab_showcase:
    st.markdown(
        """
        <div class="sl-hero">
            <span class="sl-hero-eyebrow">Community Reciprocal Skill-Exchange · Ideathon '26</span>
            <h1>Don't just search for a classroom.<br>Discover the teacher around you.</h1>
            <p>
                SkillLoop turns neighborhoods into practical learning networks. Students, artisans, workers,
                retirees, and neighbors teach what they know, learn what they need, and record real progress
                through non-monetary <strong>Skill Credits</strong> and a peer-evidenced <strong>Skill Passport</strong>.
            </p>
            <div class="sl-pill-row">
                <span class="sl-pill sl-pill-teal">SDG 4 · Quality Education</span>
                <span class="sl-pill sl-pill-indigo">SDG 10 · Reduced Inequalities</span>
                <span class="sl-pill sl-pill-amber">SDG 17 · Partnerships for the Goals</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    stats = db.get_platform_stats()
    st.markdown(
        f"""
        <div class="sl-metrics-grid">
            <div class="sl-metric-card">
                <div class="sl-metric-label">Community Members</div>
                <div class="sl-metric-value">{stats['community_members']}</div>
                <div class="sl-metric-sub">Pre-seeded neighbors ready to swap</div>
            </div>
            <div class="sl-metric-card">
                <div class="sl-metric-label">Active Exchanges</div>
                <div class="sl-metric-value">{stats['active_exchanges']}</div>
                <div class="sl-metric-sub">Pending &amp; accepted learning sessions</div>
            </div>
            <div class="sl-metric-card">
                <div class="sl-metric-label">Completed Tasks</div>
                <div class="sl-metric-value">{stats['completed_tasks']}</div>
                <div class="sl-metric-sub">Verified with peer feedback in SQLite</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="sl-section-title">How SkillLoop Works</div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="sl-steps-grid">
            <div class="sl-step-card">
                <div class="sl-step-num">1</div>
                <div class="sl-step-title">Share Skills</div>
                <div class="sl-step-desc">List practical skills you can teach alongside skills you want to pick up — no formal degree required.</div>
            </div>
            <div class="sl-step-card">
                <div class="sl-step-num">2</div>
                <div class="sl-step-title">Find a Reciprocal Match</div>
                <div class="sl-step-desc">Transparent rules surface two-way swaps first and clearly explain why two neighbors match.</div>
            </div>
            <div class="sl-step-card">
                <div class="sl-step-num">3</div>
                <div class="sl-step-title">Earn Credits &amp; Build Passport</div>
                <div class="sl-step-desc">Complete real mini-tasks, exchange peer feedback, earn non-monetary credits, and export your Skill Passport.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    demo_video = find_demo_video()
    vid_col, info_col = st.columns([0.82, 1.58], gap="large")

    with vid_col:
        st.markdown('<div class="sl-section-title">Product Demo Video</div>', unsafe_allow_html=True)
        if demo_video is not None:
            rel_name = f"assets/{demo_video.name}"
            st.markdown(
                f'<span class="sl-pill sl-pill-green">● Local video detected: {styles.esc(rel_name)}</span>',
                unsafe_allow_html=True,
            )
            st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
            st.video(str(demo_video))
        else:
            st.info(
                "No local video found in `assets/`. Drop a `.mp4`, `.mov`, or `.webm` file into `assets/` "
                "or use the backup URL field below."
            )

    with info_col:
        st.markdown('<div class="sl-section-title">Why Reciprocal Learning Matters</div>', unsafe_allow_html=True)
        st.markdown(
            """
            <div class="sl-sdg-item">
                <div class="sl-sdg-title">SDG 4 — Lifelong, Practical Education</div>
                <div class="sl-sdg-desc">Unlocks hands-on peer learning beyond paid courses and classrooms — from Python scripting and Excel to pottery, guitar, and bike repair.</div>
            </div>
            <div class="sl-sdg-item">
                <div class="sl-sdg-title">SDG 10 — Barrier-Free Inclusion</div>
                <div class="sl-sdg-desc">Non-monetary Skill Credits ensure students, apprentices, artisans, and retirees participate as equals regardless of income.</div>
            </div>
            <div class="sl-sdg-item">
                <div class="sl-sdg-title">SDG 17 — Stronger Local Partnerships</div>
                <div class="sl-sdg-desc">Connects neighbors across generations and disciplines inside one transparent, community-owned database.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.expander("Live backup: paste a YouTube or video URL"):
            backup_url = st.text_input(
                "Video URL",
                placeholder="https://www.youtube.com/watch?v=...",
                key="backup_video_url",
            )
            if backup_url.strip():
                st.video(backup_url.strip())

        st.markdown(
            f"""
            <div class="sl-card" style="margin-top:0.85rem;">
                <div style="font-size:0.78rem;color:#94a3b8;text-transform:uppercase;letter-spacing:0.06em;">Try the Live Flow as {styles.esc(active_user['name'])}</div>
                <div style="font-size:0.9rem;color:#e2e8f0;margin-top:0.25rem;line-height:1.5;">
                    Head to <strong>Match Feed</strong> to inspect explainable two-way swaps, open
                    <strong>Exchange Hub</strong> to accept/complete a live session, and check
                    <strong>Skill Passport</strong> to download portable proof of practice.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ===========================================================================
# TAB 2 — MATCH FEED
# ===========================================================================
with tab_matches:
    st.markdown(
        f'<div class="sl-section-title">Explainable Matches for {styles.esc(active_user["name"])}</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="sl-section-sub">'
        'Transparent rule-based matching prioritizes two-way skill swaps where both neighbors can teach each other.'
        '</div>',
        unsafe_allow_html=True,
    )

    search_col, cat_col = st.columns([1.2, 1.8], gap="medium")
    with search_col:
        search_query = st.text_input(
            "Search neighbors or skills",
            placeholder="Search Python, Design, Indiranagar, Kabir...",
            key="match_search",
        )
    all_cats = db.get_all_categories()
    with cat_col:
        if hasattr(st, "pills"):
            selected_cats = st.pills(
                "Filter by category",
                options=all_cats,
                selection_mode="multi",
                key="match_categories_pills",
            )
            selected_categories = list(selected_cats) if selected_cats else []
        else:
            selected_categories = st.multiselect(
                "Filter by category",
                options=all_cats,
                key="match_categories_multi",
            )

    results = matching.find_matches(
        active_user_id,
        search_query=search_query,
        categories=selected_categories,
    )
    recip_matches = results["reciprocal"]
    one_way_matches = results["one_way"]

    summary_html = (
        f'<div class="sl-pill-row" style="margin:0.2rem 0 1rem 0;">'
        f'<span class="sl-pill sl-pill-teal">⇄ {len(recip_matches)} Two-Way Reciprocal</span>'
        f'<span class="sl-pill sl-pill-amber">→ {len(one_way_matches)} One-Way Match{"es" if len(one_way_matches) != 1 else ""}</span>'
        f'</div>'
    )
    st.markdown(summary_html, unsafe_allow_html=True)

    def _render_match_with_form(match: dict, section_tag: str) -> None:
        candidate = match["user"]
        cid = int(candidate["id"])
        st.markdown(styles.render_match_card(match), unsafe_allow_html=True)

        learn_options = match["they_teach"]
        offered_options = match["you_teach"]

        with st.expander(f"Request Exchange with {candidate['name']}", expanded=False):
            with st.form(key=f"req_form_{section_tag}_{active_user_id}_{cid}"):
                col_a, col_b = st.columns(2)
                with col_a:
                    skill_choice = st.selectbox(
                        "Skill you want to learn",
                        options=learn_options,
                        format_func=lambda s: f"{s['name']} ({s['category']})",
                    )
                with col_b:
                    if offered_options:
                        offered_choice = st.selectbox(
                            "Skill you offer in return",
                            options=offered_options,
                            format_func=lambda s: f"{s['name']} ({s['category']})",
                        )
                    else:
                        offered_choice = None
                        st.caption("One-way session: uses 1 Skill Credit when completed.")

                default_task = f"Complete one guided 45-minute mini-task in {skill_choice['name']}."
                proposed_task = st.text_area(
                    "Proposed practical task",
                    value=default_task,
                    height=75,
                    help="Keep it concrete and achievable in one session.",
                )
                submit_req = st.form_submit_button(
                    "Submit Exchange Request",
                    type="primary",
                    use_container_width=True,
                )
                if submit_req:
                    try:
                        db.create_exchange_request(
                            requester_id=active_user_id,
                            provider_id=cid,
                            requested_skill_id=int(skill_choice["id"]),
                            offered_skill_id=int(offered_choice["id"]) if offered_choice else None,
                            is_reciprocal=bool(match["is_reciprocal"] and offered_choice is not None),
                            proposed_task=proposed_task,
                        )
                        st.toast(f"Exchange request sent to {candidate['name']}!", icon="🤝")
                        st.success(f"Request sent to **{candidate['name']}** for **{skill_choice['name']}**. View it in **Exchange Hub**.")
                    except ValueError as exc:
                        st.error(str(exc))

    # Section 1: Two-Way Reciprocal Matches
    st.markdown('<div class="sl-section-title">⇄ Two-Way Reciprocal Matches</div>', unsafe_allow_html=True)
    if recip_matches:
        for m in recip_matches:
            _render_match_with_form(m, "recip")
    else:
        st.markdown(
            '<div class="sl-empty">No two-way reciprocal matches found for the current filters. '
            'Try clearing filters or adding more skills in <strong>Profile</strong>.</div>',
            unsafe_allow_html=True,
        )

    # Section 2: One-Way Matches
    st.markdown('<div class="sl-section-title">→ One-Way Matches</div>', unsafe_allow_html=True)
    if one_way_matches:
        for m in one_way_matches:
            _render_match_with_form(m, "oneway")
    else:
        st.markdown(
            '<div class="sl-empty">No additional one-way matches for the current filters.</div>',
            unsafe_allow_html=True,
        )


# ===========================================================================
# TAB 3 — EXCHANGE HUB
# ===========================================================================
with tab_exchanges:
    st.markdown(
        f'<div class="sl-section-title">Exchange Hub — {styles.esc(active_user["name"])}</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="sl-section-sub">'
        'Lifecycle: <code>pending</code> → <code>accepted</code> → <code>completed</code> (or <code>declined</code>). '
        'Each completed exchange awards <strong>+1 Skill Credit</strong> to the teacher, deducts <strong>−1</strong> from the learner, '
        'and prevents double-crediting inside a SQLite transaction.'
        '</div>',
        unsafe_allow_html=True,
    )

    ex_data = db.get_exchanges_for_user(active_user_id)
    incoming = ex_data["incoming"]
    sent = ex_data["sent"]
    active_list = ex_data["active"]
    completed_list = ex_data["completed"]
    declined_list = ex_data["declined"]

    sub_in, sub_sent, sub_act = st.tabs(
        [
            f"Incoming Requests ({len(incoming)})",
            f"Sent Requests ({len(sent)})",
            f"Active & Completed ({len(active_list) + len(completed_list)})",
        ]
    )

    # Incoming Requests
    with sub_in:
        if not incoming:
            st.markdown(
                '<div class="sl-empty">No pending incoming requests right now.</div>',
                unsafe_allow_html=True,
            )
        for ex in incoming:
            recip_pill = (
                '<span class="sl-pill sl-pill-teal">⇄ Reciprocal</span>'
                if ex["is_reciprocal"]
                else '<span class="sl-pill sl-pill-amber">→ One-Way</span>'
            )
            offered_line = (
                f" · Offers to teach <strong>{styles.esc(ex['offered_skill_name'])}</strong>"
                if ex["offered_skill_name"]
                else ""
            )
            st.markdown(
                f"""
                <div class="sl-card">
                    <div class="sl-card-head">
                        <div>
                            <div class="sl-user-name">{styles.esc(ex['requester_name'])} wants to learn {styles.esc(ex['requested_skill_name'])}</div>
                            <div class="sl-user-meta">{styles.esc(ex['requester_role'])}{offered_line} · Requested {styles.esc(ex['created_at'])}</div>
                        </div>
                        <div class="sl-pill-row" style="margin:0;">{recip_pill}<span class="sl-pill sl-pill-indigo">pending</span></div>
                    </div>
                    <div class="sl-bio"><strong>Proposed practical task:</strong> {styles.esc(ex['proposed_task'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            b1, b2, _ = st.columns([1, 1, 3])
            with b1:
                if st.button("Accept", key=f"accept_{ex['id']}", type="primary", use_container_width=True):
                    try:
                        db.accept_exchange(int(ex["id"]), active_user_id)
                        st.toast("Exchange accepted! Move to Active & Completed when done.", icon="✅")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
            with b2:
                if st.button("Decline", key=f"decline_{ex['id']}", use_container_width=True):
                    try:
                        db.decline_exchange(int(ex["id"]), active_user_id)
                        st.toast("Request declined.", icon="↩️")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))

    # Sent Requests
    with sub_sent:
        if not sent:
            st.markdown(
                '<div class="sl-empty">You have no pending sent requests. Visit <strong>Match Feed</strong> to propose one!</div>',
                unsafe_allow_html=True,
            )
        for ex in sent:
            recip_pill = (
                '<span class="sl-pill sl-pill-teal">⇄ Reciprocal</span>'
                if ex["is_reciprocal"]
                else '<span class="sl-pill sl-pill-amber">→ One-Way</span>'
            )
            st.markdown(
                f"""
                <div class="sl-card">
                    <div class="sl-card-head">
                        <div>
                            <div class="sl-user-name">Learning {styles.esc(ex['requested_skill_name'])} from {styles.esc(ex['provider_name'])}</div>
                            <div class="sl-user-meta">{styles.esc(ex['provider_role'])} · Sent {styles.esc(ex['created_at'])}</div>
                        </div>
                        <div class="sl-pill-row" style="margin:0;">{recip_pill}<span class="sl-pill sl-pill-amber">pending</span></div>
                    </div>
                    <div class="sl-bio"><strong>Proposed practical task:</strong> {styles.esc(ex['proposed_task'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Cancel Request", key=f"cancel_{ex['id']}"):
                try:
                    db.decline_exchange(int(ex["id"]), active_user_id)
                    st.toast("Sent request cancelled.", icon="🗑️")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))

    # Active & Completed Exchanges
    with sub_act:
        st.markdown("#### Active Exchanges (Accepted)")
        if not active_list:
            st.markdown(
                '<div class="sl-empty">No accepted exchanges in progress. Accept an incoming request to test live completion.</div>',
                unsafe_allow_html=True,
            )
        for ex in active_list:
            role_is_teacher = int(ex["provider_id"]) == active_user_id
            partner_name = ex["requester_name"] if role_is_teacher else ex["provider_name"]
            credit_preview = "+1 credit earned" if role_is_teacher else "−1 credit used"
            role_pill = (
                '<span class="sl-pill sl-pill-green">You teach</span>'
                if role_is_teacher
                else '<span class="sl-pill sl-pill-indigo">You learn</span>'
            )
            existing_video = (ex.get("video_url") or "").strip()
            video_pill = (
                '<span class="sl-pill sl-pill-amber">▶ Skill Video Shared</span>'
                if existing_video
                else ""
            )
            st.markdown(
                f"""
                <div class="sl-card sl-card-reciprocal">
                    <div class="sl-card-head">
                        <div>
                            <div class="sl-user-name">{styles.esc(ex['requested_skill_name'])} with {styles.esc(partner_name)}</div>
                            <div class="sl-user-meta">Accepted · Completion impact: {credit_preview}</div>
                        </div>
                        <div class="sl-pill-row" style="margin:0;">{video_pill}{role_pill}<span class="sl-pill sl-pill-teal">accepted</span></div>
                    </div>
                    <div class="sl-bio"><strong>Practical task:</strong> {styles.esc(ex['proposed_task'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if existing_video:
                with st.expander(f"▶ Watch Shared Skill Video — {ex['requested_skill_name']}", expanded=True):
                    st.video(existing_video)
                    st.caption(f"Unlisted YouTube link visible to both you and {partner_name}: {existing_video}")

            with st.expander(
                f"{'Update' if existing_video else 'Add'} Skill Video Link (YouTube Unlisted) — {ex['requested_skill_name']}",
                expanded=False,
            ):
                with st.form(key=f"video_form_active_{active_user_id}_{ex['id']}"):
                    video_input = st.text_input(
                        "YouTube Unlisted Video URL",
                        value=existing_video,
                        placeholder="https://youtu.be/... or https://www.youtube.com/watch?v=...",
                        help="Set your YouTube video visibility to Unlisted (not Private) so your exchange partner can watch it here.",
                    )
                    vc1, vc2 = st.columns([2, 1])
                    with vc1:
                        save_vid = st.form_submit_button("Save Video Link", type="primary", use_container_width=True)
                    with vc2:
                        clear_vid = st.form_submit_button("Remove Link", use_container_width=True, disabled=not existing_video)
                    if save_vid:
                        try:
                            saved = db.update_exchange_video_url(int(ex["id"]), active_user_id, video_input)
                            if saved:
                                st.toast(f"Skill video shared with {partner_name}!", icon="🎬")
                            else:
                                st.toast("Skill video link removed.", icon="🗑️")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
                    elif clear_vid:
                        db.update_exchange_video_url(int(ex["id"]), active_user_id, "")
                        st.toast("Skill video link removed.", icon="🗑️")
                        st.rerun()

            with st.expander(f"Mark Completed — {ex['requested_skill_name']} with {partner_name}", expanded=False):
                with st.form(key=f"complete_form_{ex['id']}"):
                    task_note = st.text_area(
                        "Practical task note (required)",
                        placeholder="Summarize what was actually built, practiced, or delivered...",
                        height=72,
                    )
                    feedback_comment = st.text_area(
                        "Peer feedback comment (required)",
                        placeholder="Share constructive, honest feedback for the Skill Passport...",
                        height=72,
                    )
                    completion_video_url = st.text_input(
                        "YouTube Unlisted Video URL (optional)",
                        value=existing_video,
                        placeholder="https://youtu.be/... or https://www.youtube.com/watch?v=...",
                        help="Shared with both participants and surfaced on both Skill Passports.",
                    )
                    done_btn = st.form_submit_button(
                        "Complete Exchange & Settle Skill Credits",
                        type="primary",
                        use_container_width=True,
                    )
                    if done_btn:
                        try:
                            summary = db.complete_exchange(
                                exchange_id=int(ex["id"]),
                                actor_id=active_user_id,
                                task_note=task_note,
                                feedback_comment=feedback_comment,
                                video_url=completion_video_url,
                            )
                            st.toast(
                                f"Completed! Settled {summary['credit_value']} Skill Credit and updated both Skill Passports.",
                                icon="🎉",
                            )
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))

        st.markdown("#### Completed Exchanges")
        if not completed_list:
            st.markdown(
                '<div class="sl-empty">No completed exchanges yet for this member.</div>',
                unsafe_allow_html=True,
            )
        for ex in completed_list:
            role_is_teacher = int(ex["provider_id"]) == active_user_id
            partner_name = ex["requester_name"] if role_is_teacher else ex["provider_name"]
            credit_pill = (
                f'<span class="sl-pill sl-pill-green">+{int(ex["credit_value"])} Credit Earned</span>'
                if role_is_teacher
                else f'<span class="sl-pill sl-pill-amber">−{int(ex["credit_value"])} Credit Used</span>'
            )
            existing_video = (ex.get("video_url") or "").strip()
            video_pill = (
                '<span class="sl-pill sl-pill-amber">▶ Skill Video Shared</span>'
                if existing_video
                else ""
            )
            st.markdown(
                f"""
                <div class="sl-card">
                    <div class="sl-card-head">
                        <div>
                            <div class="sl-user-name">{styles.esc(ex['requested_skill_name'])} · with {styles.esc(partner_name)}</div>
                            <div class="sl-user-meta">Completed {styles.esc(ex['completed_at'])}</div>
                        </div>
                        <div class="sl-pill-row" style="margin:0;">{video_pill}{credit_pill}<span class="sl-pill sl-pill-green">completed</span></div>
                    </div>
                    <div class="sl-bio"><strong>Task:</strong> {styles.esc(ex['proposed_task'])}</div>
                    <div class="sl-bio"><strong>Completion note:</strong> {styles.esc(ex['completion_note'])}</div>
                    <div class="sl-quote">"{styles.esc(ex['feedback_comment'])}"</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if existing_video:
                with st.expander(f"▶ Watch Shared Skill Video — {ex['requested_skill_name']}", expanded=True):
                    st.video(existing_video)
                    st.caption(f"Unlisted YouTube link visible to both you and {partner_name}: {existing_video}")

            with st.expander(
                f"{'Update' if existing_video else 'Add'} Skill Video Link (YouTube Unlisted) — {ex['requested_skill_name']}",
                expanded=False,
            ):
                with st.form(key=f"video_form_completed_{active_user_id}_{ex['id']}"):
                    video_input = st.text_input(
                        "YouTube Unlisted Video URL",
                        value=existing_video,
                        placeholder="https://youtu.be/... or https://www.youtube.com/watch?v=...",
                        help="Set your YouTube video visibility to Unlisted (not Private) so your exchange partner can watch it here.",
                    )
                    vc1, vc2 = st.columns([2, 1])
                    with vc1:
                        save_vid = st.form_submit_button("Save Video Link", type="primary", use_container_width=True)
                    with vc2:
                        clear_vid = st.form_submit_button("Remove Link", use_container_width=True, disabled=not existing_video)
                    if save_vid:
                        try:
                            saved = db.update_exchange_video_url(int(ex["id"]), active_user_id, video_input)
                            if saved:
                                st.toast(f"Skill video shared with {partner_name}!", icon="🎬")
                            else:
                                st.toast("Skill video link removed.", icon="🗑️")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
                    elif clear_vid:
                        db.update_exchange_video_url(int(ex["id"]), active_user_id, "")
                        st.toast("Skill video link removed.", icon="🗑️")
                        st.rerun()

        if declined_list:
            with st.expander(f"Declined / Cancelled History ({len(declined_list)})"):
                for ex in declined_list:
                    st.markdown(
                        f"- **{ex['requested_skill_name']}** ({ex['requester_name']} → {ex['provider_name']}) — "
                        f"*{ex['proposed_task']}* (`declined`)"
                    )

    # Skill Credit Ledger Expander
    ledger = db.get_credit_ledger_for_user(active_user_id)
    with st.expander(f"Skill Credit Ledger ({len(ledger)} entries · Balance: ✦ {active_user['skill_credits']})"):
        rows_html = []
        for entry in ledger:
            delta = int(entry["delta"])
            color = "#34d399" if delta > 0 else "#fbbf24"
            sign = f"+{delta}" if delta > 0 else f"{delta}"
            rows_html.append(
                f'<div class="sl-ledger-row">'
                f'<div><span style="color:#e2e8f0;">{styles.esc(entry["reason"])}</span> '
                f'<span style="color:#64748b;font-size:0.78rem;">· {styles.esc(entry["created_at"])}</span></div>'
                f'<div style="font-weight:700;color:{color};">{sign}</div>'
                f'</div>'
            )
        st.markdown("".join(rows_html), unsafe_allow_html=True)


# ===========================================================================
# TAB 4 — SKILL PASSPORT
# ===========================================================================
with tab_passport:
    st.markdown(
        f'<div class="sl-section-title">Skill Passport — {styles.esc(active_user["name"])}</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div class="sl-disclaimer">
            <strong>Honest Disclaimer:</strong> Skill Passport records practical tasks and peer feedback —
            it is <strong>not</strong> a professional or academic certification.
        </div>
        """,
        unsafe_allow_html=True,
    )

    passport_entries = db.get_passport_for_user(active_user_id)
    taught_entries = [p for p in passport_entries if p["direction"] == "taught"]
    learned_entries = [p for p in passport_entries if p["direction"] == "learned"]

    st.markdown(
        f"""
        <div class="sl-metrics-grid">
            <div class="sl-metric-card">
                <div class="sl-metric-label">Tasks Recorded</div>
                <div class="sl-metric-value">{len(passport_entries)}</div>
                <div class="sl-metric-sub">Evidenced with task notes &amp; feedback</div>
            </div>
            <div class="sl-metric-card">
                <div class="sl-metric-label">Skills Taught</div>
                <div class="sl-metric-value">{len(taught_entries)}</div>
                <div class="sl-metric-sub">Sessions shared with neighbors</div>
            </div>
            <div class="sl-metric-card">
                <div class="sl-metric-label">Skills Learned</div>
                <div class="sl-metric-value">{len(learned_entries)}</div>
                <div class="sl-metric-sub">Hands-on skills practiced</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    dl_col1, dl_col2, _ = st.columns([1.2, 1.2, 2.6])
    passport_md = db.build_passport_markdown(active_user_id)
    safe_slug = active_user["name"].lower().replace(" ", "_")
    with dl_col1:
        st.download_button(
            label="Download Passport Summary (.md)",
            data=passport_md,
            file_name=f"skillloop_passport_{safe_slug}.md",
            mime="text/markdown",
            type="primary",
            use_container_width=True,
        )
    with dl_col2:
        st.download_button(
            label="Download Plain Text (.txt)",
            data=passport_md,
            file_name=f"skillloop_passport_{safe_slug}.txt",
            mime="text/plain",
            use_container_width=True,
        )

    st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)

    if not passport_entries:
        st.markdown(
            '<div class="sl-empty">No completed practical tasks recorded yet for this member. '
            'Complete an accepted exchange in <strong>Exchange Hub</strong> to populate this Skill Passport.</div>',
            unsafe_allow_html=True,
        )
    else:
        for entry in passport_entries:
            is_taught = entry["direction"] == "taught"
            dir_badge = (
                '<span class="sl-pill sl-pill-green">Taught</span>'
                if is_taught
                else '<span class="sl-pill sl-pill-indigo">Learned</span>'
            )
            cat_badge = f'<span class="sl-pill">{styles.esc(entry["skill_category"])}</span>'
            entry_video = (entry.get("video_url") or "").strip()
            video_badge = '<span class="sl-pill sl-pill-amber">▶ Video</span>' if entry_video else ""
            st.markdown(
                f"""
                <div class="sl-card">
                    <div class="sl-card-head">
                        <div>
                            <div class="sl-user-name">{styles.esc(entry['skill_name'])}</div>
                            <div class="sl-user-meta">With {styles.esc(entry['partner_name'])} ({styles.esc(entry['partner_role'])}) · {styles.esc(entry['completed_at'])}</div>
                        </div>
                        <div class="sl-pill-row" style="margin:0;">{video_badge}{dir_badge}{cat_badge}</div>
                    </div>
                    <div class="sl-bio"><strong>Practical task:</strong> {styles.esc(entry['practical_task'])}</div>
                    <div class="sl-bio"><strong>Evidence note:</strong> {styles.esc(entry['task_note'])}</div>
                    <div class="sl-quote">"{styles.esc(entry['peer_feedback'])}"</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if entry_video:
                with st.expander(f"▶ Watch Skill Video — {entry['skill_name']}", expanded=True):
                    st.video(entry_video)


# ===========================================================================
# TAB 5 — PROFILE & SKILLS
# ===========================================================================
with tab_profile:
    st.markdown(
        f'<div class="sl-section-title">My Profile &amp; Skills — {styles.esc(active_user["name"])}</div>',
        unsafe_allow_html=True,
    )

    p_col, s_col = st.columns([1.05, 1.25], gap="large")

    with p_col:
        st.markdown("#### Edit Community Profile")
        with st.form(key=f"profile_edit_form_{active_user_id}"):
            edit_name = st.text_input("Display Name", value=active_user["name"])
            edit_role = st.text_input("Role", value=active_user["role"])
            edit_hood = st.text_input("Neighborhood", value=active_user["neighborhood"])
            edit_bio = st.text_area("Short Bio", value=active_user["bio"], height=100)
            save_profile = st.form_submit_button("Save Profile", type="primary", use_container_width=True)
            if save_profile:
                try:
                    db.update_user_profile(active_user_id, edit_name, edit_role, edit_hood, edit_bio)
                    st.toast("Profile updated.", icon="✅")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))

    with s_col:
        current_skills = db.get_user_skills(active_user_id)
        all_skills = db.get_all_skills()
        all_skill_names = sorted({s["name"] for s in all_skills})

        def _render_skill_manager(kind: str, title: str, pill_variant: str) -> None:
            st.markdown(f"#### {title}")
            items = current_skills[kind]
            if not items:
                st.caption("No skills added yet.")
            else:
                for s in items:
                    c1, c2 = st.columns([4, 1])
                    with c1:
                        st.markdown(
                            f'<span class="sl-pill {pill_variant}">{styles.esc(s["name"])} · {styles.esc(s["category"])}</span>',
                            unsafe_allow_html=True,
                        )
                    with c2:
                        if st.button("Remove", key=f"rm_{kind}_{active_user_id}_{s['id']}", use_container_width=True):
                            db.remove_user_skill(active_user_id, int(s["id"]), kind)
                            st.toast(f"Removed {s['name']}.", icon="🗑️")
                            st.rerun()

            with st.form(key=f"add_skill_{kind}_{active_user_id}", clear_on_submit=True):
                ac1, ac2 = st.columns([1.6, 1.0])
                with ac1:
                    new_skill = st.text_input(
                        f"Add skill ({kind})",
                        placeholder="e.g., Figma Basics, Spoken Kannada...",
                        label_visibility="collapsed",
                    )
                with ac2:
                    new_cat = st.selectbox(
                        "Category",
                        options=db.CATEGORIES,
                        label_visibility="collapsed",
                        key=f"cat_{kind}_{active_user_id}",
                    )
                if st.form_submit_button(f"Add to {title}", use_container_width=True):
                    if not new_skill.strip():
                        st.warning("Enter a skill name first.")
                    else:
                        db.add_user_skill(active_user_id, new_skill, new_cat, kind)
                        st.toast(f"Added {new_skill.strip()}!", icon="✨")
                        st.rerun()

            st.caption(f"Existing catalog examples: {', '.join(all_skill_names[:8])}...")

        _render_skill_manager("teach", "Skills I Can Teach", "sl-pill-indigo")
        st.markdown("<div style='height:0.65rem'></div>", unsafe_allow_html=True)
        _render_skill_manager("learn", "Skills I Want to Learn", "sl-pill-amber")

    st.divider()
    st.markdown("#### Onboard a New Demo Member (Live Stage Demo)")
    st.caption("Creates a fresh neighbor in SQLite with 3 starter Skill Credits and switches directly to their profile.")

    with st.form(key="create_member_form", clear_on_submit=True):
        nc1, nc2, nc3 = st.columns(3)
        with nc1:
            new_name = st.text_input("Full Name", placeholder="e.g., Kavya Rao")
        with nc2:
            new_role = st.text_input("Role", placeholder="e.g., High School Student")
        with nc3:
            new_hood = st.text_input("Neighborhood", placeholder="e.g., BTM Layout")

        new_bio = st.text_input("Short Bio", placeholder="What brings you to SkillLoop?")

        sc1, sc2 = st.columns(2)
        with sc1:
            init_teach = st.text_input("Initial Skill to Teach", placeholder="e.g., Spoken Hindi")
            init_teach_cat = st.selectbox("Teach Category", options=db.CATEGORIES, key="new_teach_cat")
        with sc2:
            init_learn = st.text_input("Initial Skill to Learn", placeholder="e.g., Python Basics")
            init_learn_cat = st.selectbox("Learn Category", options=db.CATEGORIES, key="new_learn_cat")

        create_btn = st.form_submit_button("Create New Demo Member", type="primary")
        if create_btn:
            try:
                teach_pairs = [(init_teach, init_teach_cat)] if init_teach.strip() else []
                learn_pairs = [(init_learn, init_learn_cat)] if init_learn.strip() else []
                new_uid = db.create_user(
                    name=new_name,
                    role=new_role or "Community Member",
                    neighborhood=new_hood or "Community Hub",
                    bio=new_bio,
                    initial_credits=3,
                    teach_skills=teach_pairs,
                    learn_skills=learn_pairs,
                )
                st.session_state["active_user_id"] = new_uid
                st.session_state.pop("user_switcher_select", None)
                st.toast(f"Welcome {new_name.strip()}! Switched to new profile.", icon="🎉")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
