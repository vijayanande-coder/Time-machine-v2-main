import streamlit as st


def inject_futuristic_css() -> None:
    """Apply the dark digital-twin theme, glassmorphic cards, and subtle animations."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;700&display=swap');

        :root {
            --tm-bg: #070B14;
            --tm-surface: rgba(15, 23, 42, 0.72);
            --tm-border: rgba(56, 189, 248, 0.20);
            --tm-cyan: #38BDF8;
            --tm-emerald: #34D399;
            --tm-violet: #A78BFA;
            --tm-amber: #FBBF24;
            --tm-text: #E2E8F0;
            --tm-muted: #94A3B8;
        }

        .stApp {
            background: radial-gradient(circle at 12% 10%, rgba(56, 189, 248, 0.11), transparent 36%),
                        radial-gradient(circle at 88% 18%, rgba(167, 139, 250, 0.10), transparent 34%),
                        linear-gradient(180deg, #060A12 0%, #0B1120 100%);
            color: var(--tm-text);
            font-family: 'Inter', sans-serif;
        }

        h1, h2, h3, h4 {
            font-family: 'Space Grotesk', 'Inter', sans-serif !important;
            letter-spacing: -0.02em;
        }

        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #080D1A 0%, #0D1526 100%);
            border-right: 1px solid rgba(56, 189, 248, 0.16);
        }

        .tm-hero {
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.88), rgba(15, 23, 42, 0.55));
            border: 1px solid rgba(56, 189, 248, 0.26);
            border-radius: 16px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1rem;
            box-shadow: 0 10px 30px rgba(2, 6, 23, 0.45);
            animation: tmFadeIn 0.45s ease-out;
        }

        .tm-card {
            background: var(--tm-surface);
            border: 1px solid var(--tm-border);
            border-radius: 14px;
            padding: 1rem 1.15rem;
            margin-bottom: 0.75rem;
            backdrop-filter: blur(8px);
            transition: transform 0.2s ease, border-color 0.2s ease;
        }
        .tm-card:hover {
            transform: translateY(-2px);
            border-color: rgba(56, 189, 248, 0.48);
        }

        .tm-kpi-label {
            font-size: 0.74rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: var(--tm-muted);
            margin-bottom: 0.25rem;
        }
        .tm-kpi-value {
            font-family: 'Space Grotesk', sans-serif;
            font-size: 1.55rem;
            font-weight: 700;
            color: #F8FAFC;
        }
        .tm-kpi-sub {
            font-size: 0.78rem;
            color: var(--tm-cyan);
            margin-top: 0.2rem;
        }

        .tm-badge {
            display: inline-block;
            padding: 0.18rem 0.62rem;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            border: 1px solid transparent;
        }
        .tm-badge-live {
            background: rgba(52, 211, 153, 0.14);
            color: #34D399;
            border-color: rgba(52, 211, 153, 0.35);
        }
        .tm-badge-demo {
            background: rgba(56, 189, 248, 0.14);
            color: #38BDF8;
            border-color: rgba(56, 189, 248, 0.35);
        }
        .tm-badge-sim {
            background: rgba(167, 139, 250, 0.14);
            color: #C4B5FD;
            border-color: rgba(167, 139, 250, 0.35);
        }
        .tm-badge-warn {
            background: rgba(251, 191, 36, 0.14);
            color: #FCD34D;
            border-color: rgba(251, 191, 36, 0.35);
        }

        .tm-agent-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.55rem 0.85rem;
            border-radius: 10px;
            background: rgba(15, 23, 42, 0.55);
            border: 1px solid rgba(148, 163, 184, 0.14);
            margin-bottom: 0.45rem;
        }

        @keyframes tmFadeIn {
            from { opacity: 0; transform: translateY(6px); }
            to { opacity: 1; transform: translateY(0); }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
