"""
app.py — Smart Satellite Communication Knowledge Assistant
Streamlit frontend — talks to Flask API on :5000 OR calls watsonx directly.
"""

import time
import requests
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime

# ── Page config (MUST be first Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="🛰️ Satellite Communication Assistant",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": None,
        "Report a bug": None,
        "About": "Smart Satellite Communication Knowledge Assistant — powered by IBM watsonx.ai",
    },
)

# ── Constants ─────────────────────────────────────────────────────────────────
WATSONX_API_KEY    = "EeJSqTWaKW6DWDYLy3Dtja5O4-3ADXb08vD0_cqEZj8K"
WATSONX_PROJECT_ID = "76c9083c-af6a-4340-8c49-7f1e69bba787"
WATSONX_URL        = "https://us-south.ml.cloud.ibm.com"
MODEL_ID           = "ibm/granite-13b-chat-v2"
IAM_URL            = "https://iam.cloud.ibm.com/identity/token"
FLASK_API_URL      = "http://localhost:5000"

SYSTEM_PROMPT = """You are an expert in satellite communication systems. You provide detailed, accurate, and helpful information about:
- Satellite technology and orbital mechanics (LEO, MEO, GEO, HEO)
- RF communications, antenna design, and frequency planning
- Protocols: DVB-S2, DVB-S2X, CCSDS, TCP/IP over satellite
- Signal propagation, link budget analysis, and atmospheric effects
- Ground station operations and tracking systems
- Modulation and coding: BPSK, QPSK, 8PSK, 16APSK, LDPC, Turbo codes
- Frequency bands: L, S, C, X, Ku, Ka, Q/V bands
- Security and encryption in space communication systems
- Satellite internet constellations: Starlink, OneWeb, Kuiper
- Space mission planning and spacecraft subsystems

Always be precise, professional, and use technical terminology where appropriate. Format responses with headers and bullet points for clarity."""

QUICK_TOPICS = {
    "🌍 Orbital Types":       "Explain LEO, MEO, GEO, and HEO satellite orbits in detail including altitude ranges, use cases, and trade-offs.",
    "📡 Frequency Bands":     "What are the main frequency bands used in satellite communication? Explain L, S, C, X, Ku, Ka, and Q/V bands with their applications and advantages.",
    "📺 DVB-S2 Standard":     "Explain the DVB-S2 standard in detail including modulation schemes, FEC coding, ACM/VCM features, and improvements over DVB-S.",
    "🔭 CCSDS Protocol":      "How does the CCSDS (Consultative Committee for Space Data Systems) protocol work in deep space and near-Earth communication?",
    "📊 Link Budget":         "Explain satellite link budget calculation step by step including EIRP, free-space path loss, G/T ratio, C/N, and Eb/No.",
    "🏭 Ground Stations":     "What is the role of a ground station in satellite communication? Explain components, tracking systems, and operational aspects.",
    "🌐 Signal Propagation":  "Explain signal propagation effects on satellite links including rain fade, atmospheric absorption, scintillation, and Faraday rotation.",
    "📶 VSAT Technology":     "What is VSAT? Explain how VSAT networks work including hub architecture, return channel, MF-TDMA, and applications.",
    "🚀 Satellite Internet":  "Explain modern satellite internet constellations like Starlink and OneWeb — their architecture, orbit design, inter-satellite links, and performance.",
    "🔐 Encryption":          "How is data encrypted and secured in satellite communication systems? Cover TRANSEC, COMSEC, AES, and key management.",
    "〰️ Doppler Effect":      "Explain the Doppler shift phenomenon in satellite communications and how it is compensated in LEO systems.",
    "🎛️ MODCOD Schemes":      "What are MODCOD schemes in DVB-S2? Explain adaptive coding and modulation and how it optimizes link efficiency.",
}

FREQ_BAND_DATA = {
    "Band": ["L", "S", "C", "X", "Ku", "Ka", "Q/V"],
    "Freq (GHz)": ["1–2", "2–4", "4–8", "8–12", "12–18", "26.5–40", "40–75"],
    "Use Case": ["Mobile, GPS", "Weather, Mobile", "Broadcast, VSAT", "Military, SAR", "DTH, VSAT", "HTS, Broadband", "Future HTS"],
    "Rain Sensitivity": ["Very Low", "Low", "Low", "Medium", "Medium", "High", "Very High"],
}

ORBIT_DATA = {
    "Orbit": ["LEO", "MEO", "GEO", "HEO"],
    "Altitude (km)": [550, 10000, 35786, 40000],
    "Latency (ms)": [20, 70, 600, 300],
    "Coverage": [15, 45, 100, 60],
}


# ── Custom CSS ────────────────────────────────────────────────────────────────
def inject_css():
    st.markdown("""
<style>
/* ── Global ── */
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@300;400;600;700&family=IBM+Plex+Mono&display=swap');

html, body, [class*="css"] {
    font-family: 'IBM Plex Sans', -apple-system, sans-serif !important;
}

/* ── App background ── */
.stApp {
    background: linear-gradient(135deg, #07090f 0%, #0d1b2e 50%, #0a1628 100%) !important;
    background-attachment: fixed !important;
}

/* ── Hide default header/footer ── */
#MainMenu { visibility: hidden; }
footer    { visibility: hidden; }
header    { visibility: hidden; }

/* ── Main header banner ── */
.hero-header {
    background: linear-gradient(135deg, #0d1f3c 0%, #0a1628 60%, #102040 100%);
    border: 1px solid #1e3a5f;
    border-radius: 16px;
    padding: 28px 36px;
    margin-bottom: 24px;
    display: flex;
    align-items: center;
    gap: 20px;
    box-shadow: 0 4px 32px rgba(26,115,232,0.18);
    position: relative;
    overflow: hidden;
}
.hero-header::before {
    content: "";
    position: absolute;
    top: -60%; left: -20%;
    width: 500px; height: 500px;
    background: radial-gradient(circle, rgba(26,115,232,0.08) 0%, transparent 70%);
    pointer-events: none;
}
.hero-icon { font-size: 52px; flex-shrink: 0; animation: orbit 10s linear infinite; }
@keyframes orbit { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
.hero-title { font-size: 26px; font-weight: 700; color: #e6edf3; margin: 0; letter-spacing: 0.3px; }
.hero-subtitle { font-size: 14px; color: #8b949e; margin-top: 4px; }
.hero-badge {
    margin-left: auto;
    background: rgba(26,115,232,0.15);
    border: 1px solid rgba(26,115,232,0.4);
    border-radius: 20px;
    padding: 6px 16px;
    color: #4f9cf9;
    font-size: 12px;
    font-weight: 600;
    white-space: nowrap;
}

/* ── Status pill ── */
.status-pill {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 5px 14px;
    border-radius: 20px;
    font-size: 12px; font-weight: 600;
    margin-bottom: 12px;
}
.status-ok   { background: rgba(63,185,80,0.15); border: 1px solid rgba(63,185,80,0.4); color: #3fb950; }
.status-err  { background: rgba(248,81,73,0.15); border: 1px solid rgba(248,81,73,0.4); color: #f85149; }
.status-wait { background: rgba(210,153,34,0.15); border: 1px solid rgba(210,153,34,0.4); color: #d29922; }

/* ── Chat messages ── */
.chat-msg {
    padding: 14px 18px;
    border-radius: 12px;
    margin: 8px 0;
    font-size: 14px;
    line-height: 1.7;
    animation: fadeSlide 0.3s ease;
    border: 1px solid transparent;
}
@keyframes fadeSlide {
    from { opacity: 0; transform: translateY(8px); }
    to   { opacity: 1; transform: translateY(0);   }
}
.user-msg {
    background: linear-gradient(135deg, #1a73e8, #0d5cbf);
    color: #fff;
    margin-left: 60px;
    border-color: rgba(255,255,255,0.1);
}
.bot-msg {
    background: #131922;
    color: #e6edf3;
    margin-right: 60px;
    border-color: #1e3a5f;
}
.msg-meta {
    font-size: 11px;
    opacity: 0.6;
    margin-bottom: 5px;
    display: flex;
    align-items: center;
    gap: 6px;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: #0d1117 !important;
    border-right: 1px solid #1e3a5f !important;
}
[data-testid="stSidebar"] .stMarkdown h3 {
    color: #4f9cf9;
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 1px;
    border-bottom: 1px solid #1e3a5f;
    padding-bottom: 6px;
}

/* ── Buttons ── */
.stButton > button {
    background: #131922 !important;
    color: #8b949e !important;
    border: 1px solid #1e3a5f !important;
    border-radius: 20px !important;
    font-size: 12px !important;
    padding: 4px 14px !important;
    transition: all 0.2s ease !important;
}
.stButton > button:hover {
    background: #1e2d44 !important;
    color: #4f9cf9 !important;
    border-color: #1a73e8 !important;
    transform: translateX(3px);
}

/* ── Primary send button ── */
div[data-testid="stFormSubmitButton"] > button {
    background: linear-gradient(135deg, #1a73e8, #0d5cbf) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-size: 15px !important;
    font-weight: 700 !important;
    padding: 10px 32px !important;
    box-shadow: 0 0 16px rgba(26,115,232,0.4) !important;
    transition: all 0.2s ease !important;
}
div[data-testid="stFormSubmitButton"] > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 4px 20px rgba(26,115,232,0.55) !important;
}

/* ── Text input ── */
.stTextArea textarea {
    background: #131922 !important;
    border: 1.5px solid #1e3a5f !important;
    border-radius: 10px !important;
    color: #e6edf3 !important;
    font-family: 'IBM Plex Sans', sans-serif !important;
    font-size: 14px !important;
}
.stTextArea textarea:focus {
    border-color: #1a73e8 !important;
    box-shadow: 0 0 0 3px rgba(26,115,232,0.25) !important;
}

/* ── Sliders ── */
.stSlider > div > div > div > div {
    background: #1a73e8 !important;
}

/* ── Info/metric cards ── */
.metric-card {
    background: #131922;
    border: 1px solid #1e3a5f;
    border-radius: 10px;
    padding: 14px 18px;
    text-align: center;
}
.metric-value { font-size: 22px; font-weight: 700; color: #4f9cf9; }
.metric-label { font-size: 11px; color: #8b949e; text-transform: uppercase; letter-spacing: 0.8px; margin-top: 4px; }

/* ── Expander ── */
.streamlit-expanderHeader {
    background: #131922 !important;
    border: 1px solid #1e3a5f !important;
    border-radius: 8px !important;
    color: #8b949e !important;
}

/* ── Tables ── */
.stDataFrame { border: 1px solid #1e3a5f !important; border-radius: 8px !important; }

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] { background: #0d1117; border-bottom: 1px solid #1e3a5f; gap: 2px; }
.stTabs [data-baseweb="tab"] { color: #8b949e; border-radius: 6px 6px 0 0; }
.stTabs [aria-selected="true"] { color: #4f9cf9 !important; background: #131922 !important; }

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-track { background: #07090f; }
::-webkit-scrollbar-thumb { background: #1e3a5f; border-radius: 4px; }
</style>
""", unsafe_allow_html=True)


# ── IAM + watsonx direct call (fallback if Flask not running) ─────────────────
@st.cache_data(ttl=3000, show_spinner=False)
def _get_iam_token_cached(_key: str) -> str:
    resp = requests.post(
        IAM_URL,
        data={"grant_type": "urn:ibm:params:oauth:grant-type:apikey", "apikey": _key},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def call_watsonx_direct(prompt: str, temperature: float, max_tokens: int) -> str:
    token    = _get_iam_token_cached(WATSONX_API_KEY)
    endpoint = f"{WATSONX_URL}/ml/v1/text/generation?version=2023-05-29"
    r = requests.post(
        endpoint,
        json={
            "model_id":   MODEL_ID,
            "input":      prompt,
            "parameters": {
                "decoding_method":    "greedy",
                "max_new_tokens":     max_tokens,
                "temperature":        temperature,
                "repetition_penalty": 1.1,
                "stop_sequences":     ["Human:", "\n\nHuman:"],
            },
            "project_id": WATSONX_PROJECT_ID,
        },
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type":  "application/json",
            "Accept":        "application/json",
        },
        timeout=60,
    )
    r.raise_for_status()
    data = r.json()
    return (data.get("results") or [{}])[0].get("generated_text", "").strip() or "No response generated."


def call_watsonx(prompt: str, temperature: float, max_tokens: int) -> dict:
    """Try Flask proxy first, fall back to direct call."""
    try:
        r = requests.post(
            f"{FLASK_API_URL}/generate",
            json={"prompt": prompt, "temperature": temperature, "max_tokens": max_tokens},
            timeout=65,
        )
        r.raise_for_status()
        return r.json()
    except requests.ConnectionError:
        # Flask not running — call watsonx directly
        text = call_watsonx_direct(prompt, temperature, max_tokens)
        return {"response": text, "model": MODEL_ID, "input_tokens": 0, "output_tokens": 0}


def check_flask() -> bool:
    try:
        r = requests.get(f"{FLASK_API_URL}/health", timeout=2)
        return r.ok
    except Exception:
        return False


# ── Build conversation prompt ─────────────────────────────────────────────────
def build_prompt(user_msg: str) -> str:
    prompt = f"{SYSTEM_PROMPT}\n\n"
    history = st.session_state.get("messages", [])[-10:]
    for m in history:
        if m["role"] == "user":
            prompt += f"Human: {m['content']}\n"
        else:
            prompt += f"Assistant: {m['content']}\n"
    prompt += f"Human: {user_msg}\nAssistant:"
    return prompt


# ── Charts ────────────────────────────────────────────────────────────────────
def orbit_chart():
    fig = go.Figure()
    colors = ["#1a73e8", "#3fb950", "#d29922", "#f85149"]
    for i, row in enumerate(ORBIT_DATA["Orbit"]):
        fig.add_trace(go.Scatterpolar(
            r=[ORBIT_DATA["Altitude (km)"][i] / 400],
            theta=[i * 90],
            mode="markers+text",
            marker=dict(size=18, color=colors[i], opacity=0.9),
            text=[row],
            textposition="top center",
            textfont=dict(color="#e6edf3", size=11),
            name=row,
        ))
    fig.update_layout(
        polar=dict(
            bgcolor="#0d1117",
            radialaxis=dict(visible=False),
            angularaxis=dict(visible=False),
        ),
        paper_bgcolor="#0d1117",
        plot_bgcolor="#0d1117",
        font=dict(color="#8b949e"),
        height=220,
        margin=dict(l=20, r=20, t=30, b=10),
        legend=dict(font=dict(color="#8b949e", size=10), bgcolor="#0d1117"),
        title=dict(text="Orbit Comparison", font=dict(color="#4f9cf9", size=13), x=0.5),
    )
    return fig


def latency_chart():
    fig = go.Figure(go.Bar(
        x=ORBIT_DATA["Orbit"],
        y=ORBIT_DATA["Latency (ms)"],
        marker=dict(
            color=["#1a73e8", "#3fb950", "#f85149", "#d29922"],
            line=dict(color="#1e3a5f", width=1),
        ),
        text=ORBIT_DATA["Latency (ms)"],
        textposition="auto",
        textfont=dict(color="#e6edf3"),
    ))
    fig.update_layout(
        paper_bgcolor="#0d1117",
        plot_bgcolor="#131922",
        font=dict(color="#8b949e"),
        height=220,
        margin=dict(l=20, r=20, t=30, b=10),
        title=dict(text="Latency by Orbit (ms)", font=dict(color="#4f9cf9", size=13), x=0.5),
        xaxis=dict(gridcolor="#1e3a5f"),
        yaxis=dict(gridcolor="#1e3a5f"),
    )
    return fig


# ── Session state init ────────────────────────────────────────────────────────
def init_state():
    defaults = {
        "messages":    [],
        "total_tokens": 0,
        "query_count":  0,
        "temperature":  0.7,
        "max_tokens":   800,
        "flask_ok":     None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


# ══════════════════════════════════════════════════════════════════════════════
# MAIN APP
# ══════════════════════════════════════════════════════════════════════════════
def main():
    inject_css()
    init_state()

    # ── Check Flask status once ──
    if st.session_state.flask_ok is None:
        st.session_state.flask_ok = check_flask()

    # ════════════════════════════
    # SIDEBAR
    # ════════════════════════════
    with st.sidebar:
        st.markdown("### 🛰️ Satellite Assistant")
        st.caption("IBM watsonx.ai · Granite 13B")

        # Status
        if st.session_state.flask_ok:
            st.markdown('<div class="status-pill status-ok">⬤ &nbsp;Flask API Connected</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="status-pill status-wait">⬤ &nbsp;Direct Mode (no Flask)</div>', unsafe_allow_html=True)

        st.divider()

        # ── Model Settings ──
        st.markdown("### ⚙️ Model Settings")
        temp = st.slider(
            "Temperature", 0.0, 1.0,
            value=st.session_state.temperature,
            step=0.05,
            help="Higher = more creative. Lower = more deterministic.",
        )
        st.session_state.temperature = temp

        max_tok = st.slider(
            "Max Tokens", 100, 2000,
            value=st.session_state.max_tokens,
            step=50,
            help="Maximum response length in tokens.",
        )
        st.session_state.max_tokens = max_tok

        st.divider()

        # ── Quick Topics ──
        st.markdown("### ⚡ Quick Topics")
        for label, query in QUICK_TOPICS.items():
            if st.button(label, key=f"chip_{label}", use_container_width=True):
                st.session_state["_pending_query"] = query

        st.divider()

        # ── Stats ──
        st.markdown("### 📊 Session Stats")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"""
            <div class="metric-card">
              <div class="metric-value">{st.session_state.query_count}</div>
              <div class="metric-label">Queries</div>
            </div>""", unsafe_allow_html=True)
        with col2:
            st.markdown(f"""
            <div class="metric-card">
              <div class="metric-value">{st.session_state.total_tokens}</div>
              <div class="metric-label">Tokens</div>
            </div>""", unsafe_allow_html=True)

        st.divider()

        # ── Model Info ──
        st.markdown("### ℹ️ Model Info")
        st.markdown(f"""
        | Field | Value |
        |---|---|
        | Model | `granite-13b-chat-v2` |
        | Region | `us-south` |
        | Provider | IBM watsonx.ai |
        """)

        # ── Clear conversation ──
        st.divider()
        if st.button("🗑️ Clear Conversation", use_container_width=True):
            st.session_state.messages    = []
            st.session_state.total_tokens = 0
            st.session_state.query_count  = 0
            st.rerun()

    # ════════════════════════════
    # MAIN AREA — TABS
    # ════════════════════════════
    # Hero header
    st.markdown("""
    <div class="hero-header">
      <div class="hero-icon">🛰️</div>
      <div>
        <div class="hero-title">Smart Satellite Communication Knowledge Assistant</div>
        <div class="hero-subtitle">Powered by IBM watsonx.ai · Granite 13B Chat · Expert in satellite technology</div>
      </div>
      <div class="hero-badge">🤖 IBM watsonx.ai</div>
    </div>
    """, unsafe_allow_html=True)

    tab_chat, tab_ref, tab_charts = st.tabs(["💬 Chat", "📚 Reference Data", "📈 Visualizations"])

    # ════════════════════════════
    # TAB 1 — CHAT
    # ════════════════════════════
    with tab_chat:

        # Handle quick-topic injection
        pending = st.session_state.pop("_pending_query", None)

        # Display messages
        chat_placeholder = st.container()
        with chat_placeholder:
            if not st.session_state.messages:
                st.markdown("""
                <div class="chat-msg bot-msg">
                  <div class="msg-meta">🛰️ Satellite Assistant &nbsp;·&nbsp; Ready</div>
                  <strong>👋 Welcome to the Smart Satellite Communication Knowledge Assistant!</strong><br><br>
                  I'm powered by <strong>IBM watsonx.ai</strong> and specialized in satellite communications. I can help you with:<br><br>
                  🛰️ <strong>Orbital mechanics</strong> — LEO, MEO, GEO orbit design<br>
                  📡 <strong>RF communications</strong> — link budgets, frequency planning<br>
                  🌐 <strong>Protocols</strong> — DVB-S2, CCSDS, TCP/IP over satellite<br>
                  🔐 <strong>Security</strong> — encryption and key management<br>
                  📊 <strong>Analysis</strong> — link budget, MODCOD, throughput<br>
                  🚀 <strong>Mission planning</strong> — ground station operations<br><br>
                  <em>Select a Quick Topic from the sidebar or type your question below!</em>
                </div>
                """, unsafe_allow_html=True)
            else:
                for msg in st.session_state.messages:
                    ts   = msg.get("time", "")
                    role = msg["role"]
                    if role == "user":
                        st.markdown(f"""
                        <div class="chat-msg user-msg">
                          <div class="msg-meta">👤 You &nbsp;·&nbsp; {ts}</div>
                          {msg["content"]}
                        </div>""", unsafe_allow_html=True)
                    else:
                        st.markdown(f"""
                        <div class="chat-msg bot-msg">
                          <div class="msg-meta">🛰️ Satellite Assistant &nbsp;·&nbsp; {ts}
                          {'&nbsp;·&nbsp; 📋 ' + str(msg.get("tokens", 0)) + ' tokens' if msg.get("tokens") else ''}
                          </div>
                          {msg["content"]}
                        </div>""", unsafe_allow_html=True)

        # Input form
        st.markdown("<br>", unsafe_allow_html=True)
        with st.form("chat_form", clear_on_submit=True):
            user_input = st.text_area(
                "Your question:",
                value=pending or "",
                placeholder="Ask anything about satellite communication technology...",
                height=90,
                label_visibility="collapsed",
                key="chat_input",
            )
            col_send, col_hint = st.columns([1, 5])
            with col_send:
                submitted = st.form_submit_button("📡 Send", use_container_width=True)
            with col_hint:
                st.markdown('<span style="color:#484f58;font-size:12px;">Press <b>Send</b> or Ctrl+Enter</span>', unsafe_allow_html=True)

        # Process send
        if submitted and user_input.strip():
            query = user_input.strip()
            ts    = datetime.now().strftime("%H:%M")

            # Append user message
            st.session_state.messages.append({"role": "user", "content": query, "time": ts})
            st.session_state.query_count += 1

            # Build prompt and call API
            prompt = build_prompt(query)
            with st.spinner("🛰️ Satellite Assistant is thinking…"):
                try:
                    result  = call_watsonx(prompt, st.session_state.temperature, st.session_state.max_tokens)
                    answer  = result.get("response", "No response.")
                    tokens  = result.get("output_tokens", 0)
                    st.session_state.total_tokens += tokens
                    st.session_state.messages.append({
                        "role":    "assistant",
                        "content": answer,
                        "time":    datetime.now().strftime("%H:%M"),
                        "tokens":  tokens,
                    })
                except Exception as e:
                    st.session_state.messages.append({
                        "role":    "assistant",
                        "content": f"⚠️ **Error:** {e}\n\nPlease verify your watsonx credentials and try again.",
                        "time":    datetime.now().strftime("%H:%M"),
                        "tokens":  0,
                    })
            st.rerun()

        elif pending and not submitted:
            # Quick topic fired — auto-submit
            query = pending.strip()
            ts    = datetime.now().strftime("%H:%M")
            st.session_state.messages.append({"role": "user", "content": query, "time": ts})
            st.session_state.query_count += 1
            prompt = build_prompt(query)
            with st.spinner("🛰️ Satellite Assistant is thinking…"):
                try:
                    result  = call_watsonx(prompt, st.session_state.temperature, st.session_state.max_tokens)
                    answer  = result.get("response", "No response.")
                    tokens  = result.get("output_tokens", 0)
                    st.session_state.total_tokens += tokens
                    st.session_state.messages.append({
                        "role":    "assistant",
                        "content": answer,
                        "time":    datetime.now().strftime("%H:%M"),
                        "tokens":  tokens,
                    })
                except Exception as e:
                    st.session_state.messages.append({
                        "role":    "assistant",
                        "content": f"⚠️ **Error:** {e}",
                        "time":    datetime.now().strftime("%H:%M"),
                        "tokens":  0,
                    })
            st.rerun()

    # ════════════════════════════
    # TAB 2 — REFERENCE DATA
    # ════════════════════════════
    with tab_ref:
        st.markdown("### 📡 Frequency Band Reference")
        df_freq = pd.DataFrame(FREQ_BAND_DATA)
        st.dataframe(df_freq, use_container_width=True, hide_index=True)

        st.markdown("---")
        st.markdown("### 🌍 Orbit Comparison")
        df_orbit = pd.DataFrame(ORBIT_DATA)
        st.dataframe(df_orbit, use_container_width=True, hide_index=True)

        st.markdown("---")
        st.markdown("### 📋 DVB-S2 MODCOD Reference")
        modcod_data = {
            "MODCOD": [
                "QPSK 1/4", "QPSK 1/3", "QPSK 2/5", "QPSK 1/2", "QPSK 3/5",
                "QPSK 2/3", "QPSK 3/4", "QPSK 4/5", "QPSK 5/6", "QPSK 8/9",
                "8PSK 3/5", "8PSK 2/3", "8PSK 3/4", "8PSK 5/6", "8PSK 8/9",
                "16APSK 2/3", "16APSK 3/4", "16APSK 4/5", "16APSK 5/6", "16APSK 8/9",
            ],
            "Spectral Eff. (bit/s/Hz)": [
                0.49, 0.66, 0.79, 0.99, 1.19,
                1.32, 1.49, 1.59, 1.65, 1.77,
                1.98, 2.23, 2.48, 2.75, 2.97,
                2.64, 2.97, 3.17, 3.30, 3.52,
            ],
            "Min Es/N0 (dB)": [
                -2.35, -1.24, -0.30, 1.00, 2.23,
                3.10, 4.03, 4.68, 5.18, 6.20,
                5.50, 6.62, 7.91, 9.35, 10.69,
                8.97, 10.21, 11.03, 11.61, 12.89,
            ],
        }
        df_mod = pd.DataFrame(modcod_data)
        st.dataframe(df_mod, use_container_width=True, hide_index=True)

        st.markdown("---")
        st.markdown("### 🔗 Link Budget Formula Reference")
        st.markdown("""
        | Parameter | Formula | Unit |
        |---|---|---|
        | EIRP | Tx Power (dBW) + Antenna Gain (dBi) | dBW |
        | Free Space Path Loss | 92.4 + 20·log(f_GHz) + 20·log(d_km) | dB |
        | Received Power | EIRP − FSPL + Rx Antenna Gain | dBW |
        | Noise Power | k (dBW/K/Hz) + T_sys (dBK) + BW (dBHz) | dBW |
        | C/N | Received Power − Noise Power | dB |
        | G/T | Rx Gain (dBi) − System Noise Temp (dBK) | dB/K |
        | Eb/No | C/N + 10·log(BW/Bit Rate) | dB |
        """)

    # ════════════════════════════
    # TAB 3 — VISUALIZATIONS
    # ════════════════════════════
    with tab_charts:
        st.markdown("### 📊 Satellite Communication Visualizations")

        col1, col2 = st.columns(2)
        with col1:
            st.plotly_chart(orbit_chart(), use_container_width=True, config={"displayModeBar": False})
        with col2:
            st.plotly_chart(latency_chart(), use_container_width=True, config={"displayModeBar": False})

        st.markdown("---")

        # Frequency spectrum bar chart
        st.markdown("#### 📡 Frequency Band Spectrum (GHz)")
        freq_ranges = {
            "Band":  ["L", "S", "C", "X", "Ku", "Ka"],
            "Start": [1, 2, 4, 8, 12, 26.5],
            "End":   [2, 4, 8, 12, 18, 40],
        }
        fig_freq = go.Figure()
        colors = ["#1a73e8", "#3fb950", "#7c5cd8", "#d29922", "#4f9cf9", "#f85149"]
        for i, band in enumerate(freq_ranges["Band"]):
            w = freq_ranges["End"][i] - freq_ranges["Start"][i]
            fig_freq.add_trace(go.Bar(
                x=[w], y=[band],
                base=[freq_ranges["Start"][i]],
                orientation="h",
                marker=dict(color=colors[i], opacity=0.85, line=dict(color="#07090f", width=1)),
                name=band,
                text=[f'{freq_ranges["Start"][i]}–{freq_ranges["End"][i]} GHz'],
                textposition="inside",
                textfont=dict(color="#fff", size=11),
            ))
        fig_freq.update_layout(
            barmode="overlay",
            paper_bgcolor="#0d1117",
            plot_bgcolor="#131922",
            font=dict(color="#8b949e"),
            height=280,
            margin=dict(l=20, r=20, t=20, b=20),
            xaxis=dict(title="Frequency (GHz)", gridcolor="#1e3a5f", color="#8b949e"),
            yaxis=dict(gridcolor="#1e3a5f", color="#8b949e"),
            showlegend=False,
        )
        st.plotly_chart(fig_freq, use_container_width=True, config={"displayModeBar": False})

        st.markdown("---")

        # MODCOD Spectral Efficiency chart
        st.markdown("#### 🎛️ DVB-S2 MODCOD Spectral Efficiency")
        df_m = pd.DataFrame(modcod_data)
        fig_modcod = go.Figure(go.Scatter(
            x=df_m["Min Es/N0 (dB)"],
            y=df_m["Spectral Eff. (bit/s/Hz)"],
            mode="markers+text",
            marker=dict(
                size=10,
                color=df_m["Spectral Eff. (bit/s/Hz)"],
                colorscale="Blues",
                showscale=True,
                colorbar=dict(title="Efficiency", tickfont=dict(color="#8b949e"), titlefont=dict(color="#8b949e")),
            ),
            text=df_m["MODCOD"],
            textposition="top right",
            textfont=dict(size=9, color="#8b949e"),
        ))
        fig_modcod.update_layout(
            paper_bgcolor="#0d1117",
            plot_bgcolor="#131922",
            font=dict(color="#8b949e"),
            height=320,
            margin=dict(l=20, r=20, t=20, b=20),
            xaxis=dict(title="Min Es/N0 (dB)", gridcolor="#1e3a5f", color="#8b949e"),
            yaxis=dict(title="Spectral Efficiency (bit/s/Hz)", gridcolor="#1e3a5f", color="#8b949e"),
        )
        st.plotly_chart(fig_modcod, use_container_width=True, config={"displayModeBar": False})


if __name__ == "__main__":
    main()
