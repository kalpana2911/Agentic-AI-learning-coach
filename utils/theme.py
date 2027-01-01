"""Theme Management Utility for AI Personalized Learning Coach.

Provides Dark / Light mode palettes, CSS injection, and theme-aware style generators.
"""
from typing import Dict, Any


THEME_DARK = "dark"
THEME_LIGHT = "light"
AVAILABLE_THEMES = [THEME_DARK, THEME_LIGHT]

THEME_PALETTES: Dict[str, Dict[str, str]] = {
    THEME_DARK: {
        "bg_primary": "#0b0f19",          # Deep slate navy
        "bg_secondary": "#111827",        # Surface slate 900
        "sidebar_bg": "#0c1220",          # Distinct Slate 950 sidebar
        "card_bg": "#131c2e",             # Sleek dark navy card
        "card_border": "rgba(99, 102, 241, 0.22)", # Modern indigo border
        "card_hover_border": "rgba(99, 102, 241, 0.55)", # Active indigo hover
        "text_primary": "#f8fafc",        # Pure crisp Slate 50
        "text_secondary": "#e2e8f0",      # High-contrast Slate 200
        "text_muted": "#94a3b8",          # Slate 400
        "accent": "#6366f1",              # Indigo 500
        "accent_hover": "#4f46e5",        # Indigo 600
        "accent_glow": "rgba(99, 102, 241, 0.35)",
        "badge_bg": "#10b981",            # Emerald 500
        "badge_text": "#ffffff",
        "card_shadow": "0 8px 24px -4px rgba(0, 0, 0, 0.45)",
        "input_bg": "#131c2e",
        "input_border": "rgba(255, 255, 255, 0.12)",
        "code_bg": "#090d16",
        "gradient_primary": "linear-gradient(135deg, #6366f1 0%, #4f46e5 100%)",
        "gradient_card": "linear-gradient(145deg, #131c2e 0%, #0d1424 100%)",
    },
    THEME_LIGHT: {
        "bg_primary": "#f8fafc",          # Slate 50
        "bg_secondary": "#ffffff",        # Pure White
        "sidebar_bg": "#ffffff",
        "card_bg": "#ffffff",
        "card_border": "#e2e8f0",         # Slate 200
        "card_hover_border": "#4f46e5",   # Indigo 600
        "text_primary": "#0f172a",        # Slate 900
        "text_secondary": "#334155",      # Slate 700
        "text_muted": "#64748b",          # Slate 500
        "accent": "#4f46e5",              # Indigo 600
        "accent_hover": "#4338ca",        # Indigo 700
        "accent_glow": "rgba(79, 70, 229, 0.2)",
        "badge_bg": "#059669",            # Emerald 600
        "badge_text": "#ffffff",
        "card_shadow": "0 8px 24px -2px rgba(15, 23, 42, 0.08)",
        "input_bg": "#f8fafc",
        "input_border": "#cbd5e1",
        "code_bg": "#f1f5f9",
        "gradient_primary": "linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%)",
        "gradient_card": "linear-gradient(180deg, #ffffff 0%, #f8fafc 100%)",
    },
}


def normalize_theme(theme_choice: str) -> str:
    """Normalize any theme label (e.g. '🌙 Dark Mode', 'dark', 'light') to 'dark' or 'light'."""
    if not theme_choice:
        return THEME_DARK
    choice_lower = theme_choice.strip().lower()
    if "light" in choice_lower:
        return THEME_LIGHT
    return THEME_DARK


def get_theme_palette(theme: str = THEME_DARK) -> Dict[str, str]:
    """Return dictionary of color hex codes for the specified theme."""
    normalized = normalize_theme(theme)
    return THEME_PALETTES.get(normalized, THEME_PALETTES[THEME_DARK])


def get_theme_css(theme: str = THEME_DARK) -> str:
    """
    Generate comprehensive, clean CSS to apply dark or light mode across Streamlit.
    Directly styles root app, sidebar, typography, cards, containers, buttons, and widgets.
    """
    p = get_theme_palette(theme)
    is_dark = normalize_theme(theme) == THEME_DARK

    card_bg_linear = "linear-gradient(145deg, #131c2e 0%, #0d1424 100%)" if is_dark else "linear-gradient(145deg, #ffffff, #f9fafb)"
    hero_bg = "linear-gradient(135deg, rgba(99, 102, 241, 0.16) 0%, rgba(124, 58, 237, 0.12) 50%, rgba(15, 23, 42, 0.6) 100%)" if is_dark else "linear-gradient(135deg, rgba(79, 70, 229, 0.08) 0%, rgba(124, 58, 237, 0.08) 50%, rgba(248, 250, 252, 0.8) 100%)"

    css = f"""
    <style id="app-dynamic-theme-style">
        :root {{
            --app-bg-primary: {p['bg_primary']};
            --app-bg-secondary: {p['bg_secondary']};
            --app-card-bg: {p['card_bg']};
            --app-card-border: {p['card_border']};
            --app-text-primary: {p['text_primary']};
            --app-text-secondary: {p['text_secondary']};
            --app-text-muted: {p['text_muted']};
            --app-accent: {p['accent']};
            --app-accent-hover: {p['accent_hover']};
            --app-card-shadow: {p['card_shadow']};
            --app-font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
        }}

        /* Global Layout & Consistent Max Width */
        .block-container {{
            padding-top: 1.8rem !important;
            padding-bottom: 3.5rem !important;
            padding-left: 2.2rem !important;
            padding-right: 2.2rem !important;
            max-width: 1320px !important;
            margin: 0 auto !important;
        }}

        /* App-wide background & smooth transition */
        .stApp {{
            background-color: {p['bg_primary']} !important;
            color: {p['text_primary']} !important;
            font-family: var(--app-font-family) !important;
            transition: background-color 0.25s ease, color 0.25s ease;
        }}

        /* Header styling */
        header[data-testid="stHeader"] {{
            background: {p['bg_primary']} !important;
            color: {p['text_primary']} !important;
        }}

        /* =====================================================================
FULL-WIDTH REDESIGN: COMPLETELY REMOVE SIDEBAR & COLLAPSE CONTROLS
           ===================================================================== */
        [data-testid="stSidebar"],
        [data-testid="stSidebarCollapsedControl"],
        section[data-testid="stSidebar"],
        button[data-testid="stSidebarCollapseButton"] {{
            display: none !important;
            visibility: hidden !important;
            width: 0 !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            border: none !important;
            overflow: hidden !important;
            pointer-events: none !important;
        }}

        /* Full-Width Main Content Layout */
        .block-container {{
            padding-top: 1.4rem !important;
            padding-bottom: 3.5rem !important;
            padding-left: 2.2rem !important;
            padding-right: 2.2rem !important;
            max-width: 1440px !important;
            width: 100% !important;
            margin: 0 auto !important;
        }}

        /* Popover Menu Styling */
        div[data-baseweb="popover"],
        [data-testid="stPopoverBody"] {{
            background-color: #131c2e !important;
            border: 1px solid rgba(99, 102, 241, 0.3) !important;
            border-radius: 12px !important;
            box-shadow: 0 14px 34px -4px rgba(0, 0, 0, 0.5) !important;
            padding: 16px !important;
        }}

        /* Subtle modern section dividers */
        hr {{
            border: 0 !important;
            height: 1px !important;
            background: linear-gradient(90deg, rgba(99, 102, 241, 0) 0%, rgba(99, 102, 241, 0.35) 50%, rgba(99, 102, 241, 0) 100%) !important;
            margin: 20px 0 !important;
        }}

        /* =====================================================================
            =====================================================================
           TYPOGRAPHY & READABILITY
           ===================================================================== */
        h1, h2, h3, h4, h5, h6 {{
            color: {p['text_primary']} !important;
            font-weight: 700 !important;
            letter-spacing: -0.02em !important;
        }}
        p, li, label, .stMarkdown p {{
            color: {p['text_secondary']} !important;
            line-height: 1.6 !important;
            font-size: 0.95rem !important;
        }}
        strong, b {{
            color: #ffffff !important;
            font-weight: 700 !important;
        }}
        .stCaption, small {{
            color: {p['text_muted']} !important;
            font-size: 0.84rem !important;
        }}
        code {{
            background: rgba(99, 102, 241, 0.12) !important;
            color: #a5b4fc !important;
            border: 1px solid rgba(99, 102, 241, 0.25) !important;
            border-radius: 4px !important;
            padding: 2px 6px !important;
            font-size: 0.88em !important;
        }}

        /* =====================================================================
           CARD CONTAINERS & STREAMLIT CONTAINER BORDERS
           ===================================================================== */
        [data-testid="stVerticalBlockBorderWrapper"] {{
            background: {card_bg_linear} !important;
            border: 1px solid {p['card_border']} !important;
            border-radius: 14px !important;
            box-shadow: {p['card_shadow']} !important;
            padding: 4px !important;
            transition: all 0.22s cubic-bezier(0.16, 1, 0.3, 1) !important;
        }}
        [data-testid="stVerticalBlockBorderWrapper"]:hover {{
            border-color: {p['card_hover_border']} !important;
            box-shadow: 0 12px 32px -4px rgba(99, 102, 241, 0.25) !important;
            transform: translateY(-2px) !important;
        }}

        .theme-card, .saas-card {{
            background: {card_bg_linear} !important;
            border: 1px solid {p['card_border']} !important;
            border-radius: 14px !important;
            padding: 22px !important;
            box-shadow: {p['card_shadow']} !important;
            margin-bottom: 18px !important;
            transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
        }}
        .theme-card:hover, .saas-card:hover {{
            border-color: {p['card_hover_border']} !important;
            box-shadow: 0 12px 30px -4px {p['accent_glow']} !important;
        }}

        /* Hero Welcome Banner */
        .saas-hero-card {{
            background: {hero_bg} !important;
            border: 1px solid rgba(99, 102, 241, 0.35) !important;
            border-left: 5px solid {p['accent']} !important;
            border-radius: 16px !important;
            padding: 24px 28px !important;
            margin-bottom: 22px !important;
            box-shadow: {p['card_shadow']} !important;
        }}

        /* =====================================================================
           KPI METRIC CARDS (UNIFORM SIZES & ALIGNMENT)
           ===================================================================== */
        [data-testid="stMetric"] {{
            background: {card_bg_linear} !important;
            border: 1px solid {p['card_border']} !important;
            border-radius: 12px !important;
            padding: 18px 20px !important;
            box-shadow: 0 6px 20px -4px rgba(0, 0, 0, 0.4) !important;
            min-height: 115px !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: center !important;
            transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease !important;
        }}
        [data-testid="stMetric"]:hover {{
            border-color: {p['card_hover_border']} !important;
            transform: translateY(-2px) !important;
            box-shadow: 0 10px 26px -4px {p['accent_glow']} !important;
        }}
        [data-testid="stMetricLabel"] {{
            color: {p['text_muted']} !important;
            font-size: 0.82rem !important;
            font-weight: 600 !important;
            text-transform: uppercase !important;
            letter-spacing: 0.05em !important;
        }}
        [data-testid="stMetricValue"] {{
            color: {p['text_primary']} !important;
            font-size: 1.85rem !important;
            font-weight: 800 !important;
            letter-spacing: -0.02em !important;
        }}

        .saas-metric-card {{
            background: {card_bg_linear} !important;
            border: 1px solid {p['card_border']} !important;
            border-radius: 14px !important;
            padding: 18px 20px !important;
            text-align: left;
            position: relative;
            overflow: hidden;
            box-shadow: {p['card_shadow']} !important;
            transition: transform 0.2s ease, border-color 0.2s ease;
        }}
        .saas-metric-card:hover {{
            transform: translateY(-2px);
            border-color: {p['card_hover_border']} !important;
        }}
        .saas-metric-title {{
            font-size: 0.85rem !important;
            font-weight: 600 !important;
            text-transform: uppercase !important;
            letter-spacing: 0.05em !important;
            color: {p['text_muted']} !important;
            margin-bottom: 6px !important;
        }}
        .saas-metric-value {{
            font-size: 1.85rem !important;
            font-weight: 800 !important;
            color: {p['text_primary']} !important;
            line-height: 1.2 !important;
            margin-bottom: 4px !important;
        }}
        .saas-metric-subtext {{
            font-size: 0.8rem !important;
            color: {p['text_muted']} !important;
        }}

        /* Role Selection Cards */
        .role-card {{
            background: {card_bg_linear} !important;
            border: 1px solid {p['card_border']} !important;
            border-radius: 16px !important;
            padding: 22px !important;
            height: 100% !important;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-shadow: {p['card_shadow']} !important;
            transition: all 0.25s ease;
            position: relative;
        }}
        .role-card:hover {{
            border-color: {p['accent']} !important;
            transform: translateY(-3px);
            box-shadow: 0 14px 32px -4px {p['accent_glow']} !important;
        }}
        .role-card-active {{
            border: 2px solid {p['accent']} !important;
            box-shadow: 0 0 0 3px {p['accent_glow']}, 0 14px 32px -4px {p['accent_glow']} !important;
        }}

        /* Quiz Stepper & Question Cards */
        .quiz-question-box {{
            background: {card_bg_linear} !important;
            border: 1px solid {p['card_border']} !important;
            border-radius: 16px !important;
            padding: 24px 28px !important;
            margin-bottom: 20px !important;
            box-shadow: {p['card_shadow']} !important;
        }}

        /* Chat / Coach Messenger */
        .chat-bubble-user {{
            background: {p['accent']} !important;
            color: #ffffff !important;
            border-radius: 16px 16px 4px 16px !important;
            padding: 14px 18px !important;
            margin-bottom: 12px !important;
            max-width: 80% !important;
            margin-left: auto !important;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15) !important;
        }}
        .chat-bubble-coach {{
            background: {p['card_bg']} !important;
            border: 1px solid {p['card_border']} !important;
            color: {p['text_primary']} !important;
            border-radius: 16px 16px 16px 4px !important;
            padding: 16px 20px !important;
            margin-bottom: 14px !important;
            max-width: 85% !important;
            box-shadow: {p['card_shadow']} !important;
        }}

        /* Badges & Pills */
        .skill-pill {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 0.78rem;
            font-weight: 600;
            margin: 3px 4px 3px 0;
            background: {p['input_bg']};
            color: {p['text_secondary']};
            border: 1px solid {p['card_border']};
        }}
        .skill-pill-active {{
            background: rgba(79, 70, 229, 0.18) !important;
            color: #818cf8 !important;
            border-color: #6366f1 !important;
        }}
        .skill-pill-mastered {{
            background: rgba(16, 185, 129, 0.18) !important;
            color: #34d399 !important;
            border-color: #10b981 !important;
        }}
        .skill-pill-missing {{
            background: rgba(239, 68, 68, 0.15) !important;
            color: #f87171 !important;
            border-color: #ef4444 !important;
        }}

        /* =====================================================================
           TABS STYLING & HORIZONTAL SCROLL
           ===================================================================== */
        [data-baseweb="tab-list"] {{
            display: flex !important;
            flex-wrap: nowrap !important;
            overflow-x: auto !important;
            overflow-y: hidden !important;
            -webkit-overflow-scrolling: touch !important;
            scrollbar-width: thin !important;
            scrollbar-color: rgba(99, 102, 241, 0.35) transparent !important;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08) !important;
            gap: 6px !important;
            padding: 4px 2px 2px 2px !important;
            margin-bottom: 20px !important;
        }}
        [data-baseweb="tab-list"]::-webkit-scrollbar {{
            height: 4px !important;
        }}
        [data-baseweb="tab-list"]::-webkit-scrollbar-track {{
            background: transparent !important;
        }}
        [data-baseweb="tab-list"]::-webkit-scrollbar-thumb {{
            background: rgba(99, 102, 241, 0.35) !important;
            border-radius: 4px !important;
        }}
        button[data-baseweb="tab"] {{
            white-space: nowrap !important;
            flex-shrink: 0 !important;
            color: {p['text_muted']} !important;
            font-weight: 600 !important;
            font-size: 0.90rem !important;
            padding: 10px 16px !important;
            border-radius: 8px 8px 0 0 !important;
            border-bottom: 2.5px solid transparent !important;
            transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1) !important;
            background: transparent !important;
            display: inline-flex !important;
            align-items: center !important;
            gap: 6px !important;
        }}
        button[data-baseweb="tab"]:hover {{
            color: {p['text_secondary']} !important;
            background: rgba(255, 255, 255, 0.04) !important;
            border-bottom-color: rgba(99, 102, 241, 0.4) !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{
            color: #ffffff !important;
            font-weight: 700 !important;
            border-bottom-color: {p['accent']} !important;
            border-bottom-width: 2.5px !important;
            background: rgba(99, 102, 241, 0.12) !important;
            box-shadow: inset 0 -2px 0 {p['accent']} !important;
        }}

        /* Expander and Dialog backgrounds */
        [data-testid="stExpander"] {{
            background-color: {p['card_bg']} !important;
            border: 1px solid {p['card_border']} !important;
            border-radius: 12px !important;
            box-shadow: {p['card_shadow']} !important;
            overflow: hidden !important;
        }}
        [data-testid="stExpander"] summary {{
            color: {p['text_primary']} !important;
            font-weight: 600 !important;
            font-size: 0.94rem !important;
            padding: 12px 16px !important;
        }}
        [data-testid="stExpander"] summary:hover {{
            color: #a5b4fc !important;
        }}

        /* =====================================================================
           INPUT FIELDS, TEXTAREAS & SELECTORS
           ===================================================================== */
        .stTextArea textarea,
        .stTextInput input,
        [data-testid="stTextArea"] textarea,
        [data-testid="stTextInput"] input,
        div[data-baseweb="base-input"] textarea,
        div[data-baseweb="base-input"] input,
        div[data-baseweb="textarea"] textarea,
        div[data-baseweb="input"] input,
        textarea,
        input[type="text"] {{
            background-color: {p['input_bg']} !important;
            color: {p['text_primary']} !important;
            -webkit-text-fill-color: {p['text_primary']} !important;
            border-color: {p['input_border']} !important;
            caret-color: {p['accent']} !important;
            font-size: 0.95rem !important;
            line-height: 1.5 !important;
            border-radius: 8px !important;
        }}

        /* Input & Textarea outer wrapper containers */
        [data-testid="stTextArea"] > div,
        [data-testid="stTextInput"] > div,
        div[data-baseweb="base-input"],
        div[data-baseweb="textarea"],
        div[data-baseweb="input"],
        div[data-baseweb="select"] > div {{
            background-color: {p['input_bg']} !important;
            border-color: {p['input_border']} !important;
            border-radius: 8px !important;
        }}

        /* Input focus outline */
        .stTextArea textarea:focus,
        .stTextInput input:focus,
        [data-testid="stTextArea"] textarea:focus,
        [data-testid="stTextInput"] input:focus,
        div[data-baseweb="base-input"]:focus-within,
        div[data-baseweb="select"]:focus-within {{
            border-color: {p['accent']} !important;
            box-shadow: 0 0 0 2px {p['accent_glow']} !important;
        }}

        /* Placeholder contrast */
        .stTextArea textarea::placeholder,
        .stTextInput input::placeholder,
        textarea::placeholder,
        input::placeholder {{
            color: {p['text_muted']} !important;
            -webkit-text-fill-color: {p['text_muted']} !important;
            opacity: 1 !important;
        }}

        /* =====================================================================
           BUTTONS & ACTION CALL-TO-ACTIONS
           ===================================================================== */
        /* Secondary Action Buttons */
        .stButton > button[kind="secondary"],
        .stButton > button:not([kind="primary"]),
        [data-testid="stBaseButton-secondary"] {{
            background-color: #1e293b !important;
            color: #f1f5f9 !important;
            border: 1px solid rgba(255, 255, 255, 0.12) !important;
            border-radius: 8px !important;
            font-weight: 500 !important;
            padding: 8px 18px !important;
            transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1) !important;
        }}
        .stButton > button[kind="secondary"]:hover,
        .stButton > button:not([kind="primary"]):hover,
        [data-testid="stBaseButton-secondary"]:hover {{
            border-color: {p['accent']} !important;
            background-color: #273549 !important;
            color: #ffffff !important;
            transform: translateY(-1.5px) !important;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.3) !important;
        }}

        /* Primary Action Buttons */
        .stButton > button[kind="primary"],
        [data-testid="stBaseButton-primary"],
        button[data-testid="stFormSubmitButton"] {{
            background: {p['gradient_primary']} !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            padding: 8px 20px !important;
            box-shadow: 0 4px 14px {p['accent_glow']} !important;
            transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1) !important;
        }}
        .stButton > button[kind="primary"]:hover,
        [data-testid="stBaseButton-primary"]:hover,
        button[data-testid="stFormSubmitButton"]:hover {{
            transform: translateY(-1.5px) !important;
            box-shadow: 0 6px 20px {p['accent_glow']} !important;
        }}

        /* Link Buttons (st.link_button) */
        [data-testid="stLinkButton"] > a {{
            background-color: #1e293b !important;
            color: #f1f5f9 !important;
            border: 1px solid rgba(99, 102, 241, 0.3) !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            font-size: 0.875rem !important;
            padding: 8px 16px !important;
            text-decoration: none !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            width: 100% !important;
            text-align: center !important;
            box-sizing: border-box !important;
            transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1) !important;
        }}
        [data-testid="stLinkButton"] > a:hover {{
            border-color: #6366f1 !important;
            background-color: #243248 !important;
            color: #ffffff !important;
            transform: translateY(-1.5px) !important;
            box-shadow: 0 4px 14px rgba(99, 102, 241, 0.25) !important;
        }}

        /* =====================================================================
           TABLES, DATAFRAMES & ALERTS
           ===================================================================== */
        [data-testid="stDataFrame"] {{
            border: 1px solid {p['card_border']} !important;
            border-radius: 10px !important;
            overflow: hidden !important;
        }}
        table {{
            width: 100% !important;
            border-collapse: separate !important;
            border-spacing: 0 !important;
            border: 1px solid rgba(99, 102, 241, 0.2) !important;
            border-radius: 10px !important;
            overflow: hidden !important;
            margin: 16px 0 !important;
        }}
        th {{
            background: #172033 !important;
            color: #f8fafc !important;
            font-weight: 700 !important;
            font-size: 0.86rem !important;
            text-transform: uppercase !important;
            letter-spacing: 0.04em !important;
            padding: 12px 16px !important;
            border-bottom: 1px solid rgba(99, 102, 241, 0.25) !important;
        }}
        td {{
            padding: 10px 16px !important;
            color: #cbd5e1 !important;
            font-size: 0.9rem !important;
            border-bottom: 1px solid rgba(255, 255, 255, 0.06) !important;
        }}
        tr:last-child td {{
            border-bottom: none !important;
        }}
        tr:hover td {{
            background: rgba(99, 102, 241, 0.05) !important;
        }}

        /* Status & Alert Pills */
        div[data-testid="stAlert"] {{
            border-radius: 12px !important;
            border: 1px solid rgba(255, 255, 255, 0.08) !important;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15) !important;
        }}
        div[data-testid="stAlert"] p {{
            color: #f8fafc !important;
            font-size: 0.92rem !important;
        }}

        /* Progress bar styling */
        div[data-testid="stProgress"] > div > div > div > div {{
            background: linear-gradient(90deg, #6366f1 0%, #a855f7 50%, #06b6d4 100%) !important;
            border-radius: 9999px !important;
            box-shadow: 0 0 10px rgba(99, 102, 241, 0.4) !important;
        }}
    </style>
    """
    return css.strip()
