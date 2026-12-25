"""Custom dark-mode-friendly CSS and HTML card helpers for SkillLoop."""

from __future__ import annotations

import html

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --sl-bg: #0b1020;
    --sl-surface: #121a2d;
    --sl-surface-2: #172138;
    --sl-border: rgba(148, 163, 184, 0.16);
    --sl-border-strong: rgba(20, 184, 166, 0.42);
    --sl-text: #f1f5f9;
    --sl-muted: #94a3b8;
    --sl-teal: #14b8a6;
    --sl-teal-soft: rgba(20, 184, 166, 0.14);
    --sl-indigo: #818cf8;
    --sl-indigo-soft: rgba(99, 102, 241, 0.15);
    --sl-amber: #fbbf24;
    --sl-amber-soft: rgba(245, 158, 11, 0.14);
    --sl-rose: #fb7185;
    --sl-rose-soft: rgba(244, 63, 94, 0.13);
    --sl-green: #34d399;
    --sl-green-soft: rgba(16, 185, 129, 0.14);
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

.stApp {
    background: radial-gradient(circle at 12% 0%, rgba(20, 184, 166, 0.08), transparent 36%),
                radial-gradient(circle at 88% 8%, rgba(99, 102, 241, 0.09), transparent 38%),
                var(--sl-bg);
    color: var(--sl-text);
}

section[data-testid="stSidebar"] {
    background: #0e1526;
    border-right: 1px solid var(--sl-border);
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 1.5rem;
}

.block-container {
    padding-top: 2rem !important;
    padding-bottom: 3rem;
    max-width: 1180px;
}

/* Keep header & toolbar containers transparent & click-through so the sidebar expand button stays usable */
header[data-testid="stHeader"],
[data-testid="stToolbar"] {
    background: transparent !important;
    pointer-events: none;
}

/* Hide Streamlit's right-side toolbar items (Share, Star, Fork, GitHub icons, Deploy, Menu) */
[data-testid="stToolbarActions"],
.stAppDeployButton,
[data-testid="stDecoration"],
[data-testid="stMainMenu"] {
    display: none !important;
}

/* Re-enable visibility and clicks on the sidebar expand button */
button[data-testid="stExpandSidebarButton"],
div[data-testid="collapsedControl"] {
    pointer-events: auto !important;
    visibility: visible !important;
    display: flex !important;
}

/* Hide the bottom-right "Manage app" button on Streamlit Community Cloud */
div[data-testid="manage-app-button"],
._profileContainer_gzau3_53 {
    display: none !important;
}

/* Hide the default Streamlit footer */
footer {
    visibility: hidden !important;
}

#MainMenu { visibility: hidden; }

/* Navigation Tabs */
div[data-baseweb="tab-list"] {
    gap: 0.4rem;
    border-bottom: 1px solid var(--sl-border);
    padding-bottom: 0.25rem;
    margin-bottom: 1.25rem;
}

button[data-baseweb="tab"] {
    border-radius: 10px !important;
    padding: 0.55rem 1rem !important;
    color: var(--sl-muted) !important;
    font-weight: 600 !important;
    font-size: 0.92rem !important;
    border: 1px solid transparent !important;
    background: transparent !important;
    transition: all 0.15s ease;
}

button[data-baseweb="tab"]:hover {
    color: var(--sl-text) !important;
    background: rgba(148, 163, 184, 0.08) !important;
}

button[data-baseweb="tab"][aria-selected="true"] {
    color: #f8fafc !important;
    background: var(--sl-teal-soft) !important;
    border-color: var(--sl-border-strong) !important;
}

div[data-baseweb="tab-highlight"] {
    display: none !important;
}

/* Brand & Sidebar Card */
.sl-brand {
    display: flex;
    align-items: center;
    gap: 0.65rem;
    margin-bottom: 1rem;
}

.sl-brand-mark {
    width: 38px;
    height: 38px;
    border-radius: 11px;
    background: linear-gradient(135deg, #14b8a6, #6366f1);
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 800;
    color: #ffffff;
    font-size: 1.05rem;
    flex-shrink: 0;
    box-shadow: 0 6px 18px rgba(20, 184, 166, 0.28);
}

.sl-brand-title {
    font-size: 1.2rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: var(--sl-text);
    line-height: 1.1;
}

.sl-brand-sub {
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--sl-teal);
    font-weight: 600;
}

.sl-sidebar-card {
    background: linear-gradient(180deg, #141d32 0%, #101729 100%);
    border: 1px solid var(--sl-border);
    border-radius: 14px;
    padding: 1rem;
    margin-top: 0.5rem;
    margin-bottom: 1rem;
}

.sl-avatar {
    width: 42px;
    height: 42px;
    border-radius: 12px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    font-size: 0.92rem;
    color: #0b1020;
    flex-shrink: 0;
}

.sl-avatar-sm {
    width: 34px;
    height: 34px;
    border-radius: 10px;
    font-size: 0.8rem;
}

.sl-user-row {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    margin-bottom: 0.85rem;
}

.sl-user-name {
    font-weight: 700;
    color: var(--sl-text);
    font-size: 0.98rem;
    line-height: 1.2;
}

.sl-user-meta {
    color: var(--sl-muted);
    font-size: 0.78rem;
    margin-top: 0.15rem;
}

.sl-mini-stats {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.55rem;
    margin-bottom: 0.75rem;
}

.sl-mini-stat {
    background: rgba(11, 16, 32, 0.55);
    border: 1px solid var(--sl-border);
    border-radius: 10px;
    padding: 0.5rem 0.65rem;
}

.sl-mini-stat-label {
    font-size: 0.68rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--sl-muted);
}

.sl-mini-stat-value {
    font-size: 1.22rem;
    font-weight: 800;
    color: var(--sl-text);
    margin-top: 0.1rem;
}

.sl-mini-stat-value.credits {
    color: var(--sl-amber);
}

/* Pills & Badges */
.sl-pill-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.35rem;
    margin-top: 0.45rem;
}

.sl-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.25rem;
    padding: 0.2rem 0.58rem;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 600;
    border: 1px solid var(--sl-border);
    background: rgba(148, 163, 184, 0.09);
    color: #e2e8f0;
    line-height: 1.4;
}

.sl-pill-teal {
    background: var(--sl-teal-soft);
    border-color: rgba(20, 184, 166, 0.38);
    color: #5eead4;
}

.sl-pill-indigo {
    background: var(--sl-indigo-soft);
    border-color: rgba(99, 102, 241, 0.38);
    color: #a5b4fc;
}

.sl-pill-amber {
    background: var(--sl-amber-soft);
    border-color: rgba(245, 158, 11, 0.38);
    color: #fcd34d;
}

.sl-pill-green {
    background: var(--sl-green-soft);
    border-color: rgba(16, 185, 129, 0.38);
    color: #6ee7b7;
}

.sl-pill-rose {
    background: var(--sl-rose-soft);
    border-color: rgba(244, 63, 94, 0.38);
    color: #fda4af;
}

/* Hero Banner */
.sl-hero {
    background: linear-gradient(135deg, rgba(20, 184, 166, 0.14) 0%, rgba(18, 26, 45, 0.96) 52%, rgba(99, 102, 241, 0.15) 100%);
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 18px;
    padding: 2rem 2.2rem;
    margin-bottom: 1.35rem;
}

.sl-hero-eyebrow {
    display: inline-block;
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #5eead4;
    background: rgba(20, 184, 166, 0.12);
    border: 1px solid rgba(20, 184, 166, 0.32);
    padding: 0.25rem 0.7rem;
    border-radius: 999px;
    margin-bottom: 0.9rem;
}

.sl-hero h1 {
    font-size: 2.05rem;
    line-height: 1.18;
    font-weight: 800;
    letter-spacing: -0.025em;
    color: #f8fafc;
    margin: 0 0 0.65rem 0;
}

.sl-hero p {
    font-size: 1rem;
    line-height: 1.6;
    color: #cbd5e1;
    margin: 0 0 1rem 0;
    max-width: 780px;
}

/* Metric Cards */
.sl-metrics-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 1rem;
    margin: 1rem 0 1.3rem 0;
}

.sl-metric-card {
    background: var(--sl-surface);
    border: 1px solid var(--sl-border);
    border-radius: 14px;
    padding: 1.1rem 1.25rem;
}

.sl-metric-label {
    font-size: 0.76rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--sl-muted);
}

.sl-metric-value {
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    color: #f8fafc;
    line-height: 1.15;
    margin-top: 0.2rem;
}

.sl-metric-sub {
    font-size: 0.78rem;
    color: var(--sl-teal);
    margin-top: 0.2rem;
}

/* 3-Step Strip */
.sl-steps-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 1rem;
    margin: 0.5rem 0 1.25rem 0;
}

.sl-step-card {
    background: var(--sl-surface);
    border: 1px solid var(--sl-border);
    border-radius: 14px;
    padding: 1.1rem 1.2rem;
}

.sl-step-num {
    width: 28px;
    height: 28px;
    border-radius: 8px;
    background: var(--sl-teal-soft);
    border: 1px solid rgba(20, 184, 166, 0.35);
    color: #5eead4;
    font-weight: 800;
    font-size: 0.85rem;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 0.6rem;
}

.sl-step-title {
    font-weight: 700;
    color: #f8fafc;
    font-size: 0.98rem;
    margin-bottom: 0.25rem;
}

.sl-step-desc {
    color: var(--sl-muted);
    font-size: 0.85rem;
    line-height: 1.5;
}

/* Generic Surface Cards */
.sl-card {
    background: var(--sl-surface);
    border: 1px solid var(--sl-border);
    border-radius: 14px;
    padding: 1.15rem 1.25rem;
    margin-bottom: 0.65rem;
}

.sl-card-reciprocal {
    background: linear-gradient(135deg, rgba(20, 184, 166, 0.08) 0%, #121a2d 62%);
    border: 1px solid rgba(20, 184, 166, 0.38);
}

.sl-card-oneway {
    background: var(--sl-surface);
    border: 1px solid rgba(245, 158, 11, 0.26);
}

.sl-card-head {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 1rem;
    margin-bottom: 0.55rem;
}

.sl-reason-box {
    background: rgba(11, 16, 32, 0.6);
    border: 1px solid var(--sl-border);
    border-left: 3px solid var(--sl-teal);
    border-radius: 9px;
    padding: 0.55rem 0.8rem;
    font-size: 0.88rem;
    font-weight: 600;
    color: #e2e8f0;
    margin: 0.6rem 0;
}

.sl-reason-box.oneway {
    border-left-color: var(--sl-amber);
}

.sl-bio {
    color: var(--sl-muted);
    font-size: 0.86rem;
    line-height: 1.48;
    margin: 0.35rem 0 0.5rem 0;
}

.sl-section-title {
    font-size: 1.12rem;
    font-weight: 700;
    color: #f8fafc;
    margin: 0.9rem 0 0.3rem 0;
    display: flex;
    align-items: center;
    gap: 0.5rem;
}

.sl-section-sub {
    color: var(--sl-muted);
    font-size: 0.86rem;
    margin-bottom: 0.8rem;
}

.sl-disclaimer {
    background: rgba(245, 158, 11, 0.1);
    border: 1px solid rgba(245, 158, 11, 0.35);
    border-left: 4px solid #f59e0b;
    border-radius: 12px;
    padding: 0.85rem 1.05rem;
    color: #fde68a;
    font-size: 0.9rem;
    line-height: 1.5;
    margin-bottom: 1.15rem;
}

.sl-quote {
    margin-top: 0.55rem;
    padding: 0.55rem 0.85rem;
    background: rgba(11, 16, 32, 0.58);
    border-left: 3px solid var(--sl-indigo);
    border-radius: 8px;
    color: #e2e8f0;
    font-style: italic;
    font-size: 0.87rem;
}

.sl-sdg-item {
    background: rgba(11, 16, 32, 0.5);
    border: 1px solid var(--sl-border);
    border-radius: 11px;
    padding: 0.72rem 0.85rem;
    margin-bottom: 0.55rem;
}

.sl-sdg-title {
    font-size: 0.84rem;
    font-weight: 700;
    color: #f8fafc;
}

.sl-sdg-desc {
    font-size: 0.79rem;
    color: var(--sl-muted);
    margin-top: 0.15rem;
    line-height: 1.42;
}

.sl-empty {
    background: var(--sl-surface);
    border: 1px dashed rgba(148, 163, 184, 0.28);
    border-radius: 14px;
    padding: 1.4rem;
    text-align: center;
    color: var(--sl-muted);
    font-size: 0.9rem;
    margin: 0.5rem 0 1rem 0;
}

.sl-ledger-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.55rem 0.75rem;
    border-bottom: 1px solid var(--sl-border);
    font-size: 0.86rem;
}

.sl-ledger-row:last-child {
    border-bottom: none;
}

/* Form & expander polish */
div[data-testid="stExpander"] {
    background: rgba(18, 26, 45, 0.65);
    border: 1px solid var(--sl-border);
    border-radius: 12px;
    margin-bottom: 0.8rem;
}

button[kind="primary"] {
    background: linear-gradient(135deg, #0d9488, #14b8a6) !important;
    border: none !important;
    color: #ffffff !important;
    font-weight: 600 !important;
}

button[kind="secondary"] {
    border-color: var(--sl-border) !important;
    color: #e2e8f0 !important;
}

@media (max-width: 768px) {
    .sl-metrics-grid, .sl-steps-grid {
        grid-template-columns: 1fr;
    }
    .sl-hero h1 {
        font-size: 1.55rem;
    }
}
</style>
"""


def esc(text: object) -> str:
    return html.escape(str(text if text is not None else ""))


def render_pills(items: list[str], variant: str = "") -> str:
    cls = f"sl-pill {variant}".strip()
    return "".join(f'<span class="{cls}">{esc(item)}</span>' for item in items)


def render_sidebar_user_card(user: dict, badges: list[str]) -> str:
    badge_html = render_pills(badges, "sl-pill-teal") if badges else '<span class="sl-pill">Community Member</span>'
    return f"""
    <div class="sl-sidebar-card">
        <div class="sl-user-row">
            <div class="sl-avatar" style="background:{esc(user['avatar_color'])};">{esc(user['avatar_initials'])}</div>
            <div>
                <div class="sl-user-name">{esc(user['name'])}</div>
                <div class="sl-user-meta">{esc(user['role'])} · {esc(user['neighborhood'])}</div>
            </div>
        </div>
        <div class="sl-mini-stats">
            <div class="sl-mini-stat">
                <div class="sl-mini-stat-label">Skill Credits</div>
                <div class="sl-mini-stat-value credits">✦ {int(user['skill_credits'])}</div>
            </div>
            <div class="sl-mini-stat">
                <div class="sl-mini-stat-label">Completed</div>
                <div class="sl-mini-stat-value">{int(user.get('completed_count', 0))}</div>
            </div>
        </div>
        <div class="sl-mini-stat-label">Badges</div>
        <div class="sl-pill-row">{badge_html}</div>
    </div>
    """


def render_match_card(match: dict) -> str:
    u = match["user"]
    is_recip = match["is_reciprocal"]
    card_cls = "sl-card sl-card-reciprocal" if is_recip else "sl-card sl-card-oneway"
    badge = (
        '<span class="sl-pill sl-pill-teal">⇄ Two-Way Reciprocal</span>'
        if is_recip
        else '<span class="sl-pill sl-pill-amber">→ One-Way Match</span>'
    )
    reason_cls = "sl-reason-box" if is_recip else "sl-reason-box oneway"
    teach_pills = render_pills([f"{s['name']}" for s in match["all_they_teach"]], "sl-pill-indigo")
    learn_pills = render_pills([f"{s['name']}" for s in match["all_they_learn"]], "")
    return f"""
    <div class="{card_cls}">
        <div class="sl-card-head">
            <div class="sl-user-row" style="margin-bottom:0;">
                <div class="sl-avatar" style="background:{esc(u['avatar_color'])};">{esc(u['avatar_initials'])}</div>
                <div>
                    <div class="sl-user-name">{esc(u['name'])}</div>
                    <div class="sl-user-meta">{esc(u['role'])} · {esc(u['neighborhood'])} · ✦ {int(u['skill_credits'])} credits</div>
                </div>
            </div>
            <div>{badge}</div>
        </div>
        <div class="{reason_cls}">{esc(match['explanation'])}</div>
        <div class="sl-bio">{esc(u['bio'])}</div>
        <div style="font-size:0.74rem;color:#94a3b8;text-transform:uppercase;letter-spacing:0.05em;margin-top:0.55rem;">Teaches</div>
        <div class="sl-pill-row">{teach_pills}</div>
        <div style="font-size:0.74rem;color:#94a3b8;text-transform:uppercase;letter-spacing:0.05em;margin-top:0.55rem;">Wants to learn</div>
        <div class="sl-pill-row">{learn_pills}</div>
    </div>
    """
