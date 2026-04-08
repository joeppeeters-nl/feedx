HH_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Montserrat', sans-serif;
}

/* Pagina achtergrond */
.stApp {
    background-color: #f2f4f6;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #070733;
}
[data-testid="stSidebar"] * {
    color: #FFFFFF !important;
}
[data-testid="stSidebar"] .stRadio label {
    color: #FFFFFF !important;
    font-weight: 500;
}

/* Cards via containers */
[data-testid="stVerticalBlock"] > [data-testid="stVerticalBlock"] {
    background: #FFFFFF;
    border-radius: 8px;
    padding: 1.5rem;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    border: 1px solid #e2e8f0;
}

/* Koppen */
h1, h2, h3 {
    font-family: 'Montserrat', sans-serif;
    color: #070733;
    font-weight: 700;
}

/* Primaire knop (geel) */
.stButton > button[kind="primary"] {
    background-color: #fce512;
    color: #070733;
    font-family: 'Montserrat', sans-serif;
    font-weight: 600;
    border: none;
    border-radius: 7px;
    padding: 0.5rem 1.5rem;
}
.stButton > button[kind="primary"]:hover {
    background-color: #e6d010;
    color: #070733;
}

/* Secundaire knop (navy) */
.stButton > button[kind="secondary"],
.stButton > button {
    background-color: #070733;
    color: #FFFFFF;
    font-family: 'Montserrat', sans-serif;
    font-weight: 600;
    border: none;
    border-radius: 7px;
    padding: 0.5rem 1.5rem;
}
.stButton > button:hover {
    background-color: #0f0f5a;
    color: #FFFFFF;
}

/* Metric cards */
[data-testid="stMetric"] {
    background: #FFFFFF;
    border-radius: 8px;
    padding: 1rem;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    border: 1px solid #e2e8f0;
}
[data-testid="stMetricLabel"] {
    color: #5E5E7A !important;
    font-weight: 500;
}
[data-testid="stMetricValue"] {
    color: #070733 !important;
    font-weight: 700;
}

/* Divider */
hr {
    border-color: #e2e8f0;
}

/* Info/success/warning blokken */
.stAlert {
    border-radius: 7px;
    font-family: 'Montserrat', sans-serif;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    background-color: transparent;
    gap: 8px;
}
.stTabs [data-baseweb="tab"] {
    background-color: #FFFFFF;
    border-radius: 7px 7px 0 0;
    color: #070733;
    font-weight: 600;
    font-family: 'Montserrat', sans-serif;
}
.stTabs [aria-selected="true"] {
    background-color: #fce512 !important;
    color: #070733 !important;
}

/* Selectbox & inputs */
.stSelectbox > div, .stNumberInput > div, .stTextInput > div {
    border-radius: 7px;
}

/* Badge / tag stijl voor labels */
.hh-badge {
    display: inline-block;
    background: #fce512;
    color: #070733;
    font-weight: 600;
    font-size: 0.75rem;
    padding: 2px 10px;
    border-radius: 4px;
    margin-bottom: 0.5rem;
}

.hh-card {
    background: #FFFFFF;
    border-radius: 8px;
    padding: 1.5rem;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    border: 1px solid #e2e8f0;
    margin-bottom: 1rem;
}
</style>
"""

CHART_COLORS = {
    "primary": "#070733",
    "accent": "#fce512",
    "blue1": "#70B8FF",
    "blue2": "#C2E0FF",
    "purple1": "#BB99FF",
    "salmon1": "#FA8072",
    "brown1": "#CA9C73",
    "yellow_sec": "#FEF286",
    "blue_sec": "#5E5E7A",
}
