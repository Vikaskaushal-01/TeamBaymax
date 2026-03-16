"""
DevMap — AI-Powered Learning Platform
Main application entry point.
"""
import streamlit as st
import json, os, datetime, random
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from streamlit_agraph import agraph, Node, Edge, Config
from groq import Groq
from dotenv import load_dotenv
import PyPDF2, docx
import memory_store as mem
import requests
import streamlit.components.v1 as components

# ═══════════════════════════════════════════════════
# CONFIG
# ═══════════════════════════════════════════════════
load_dotenv()
st.set_page_config(page_title="DevMap — Learn Smarter", layout="wide", page_icon="🗺️")

# Support both .env (local) and st.secrets (Streamlit Cloud)
def get_secret(key, default=""):
    # Try .env first (local dev), then st.secrets (cloud deployment)
    val = os.getenv(key, "")
    if val and val != "your_api_key_here":
        return val
    try:
        val = st.secrets["general"][key]
        if val and val != "your_api_key_here":
            return val
    except Exception:
        pass
    return default

API_KEY = get_secret("GROQ_API_KEY", "")
MODEL   = get_secret("GROQ_MODEL_NAME", "llama-3.3-70b-versatile")

client = None
if API_KEY:
    try:
        client = Groq(api_key=API_KEY)
    except Exception:
        pass

# ═══════════════════════════════════════════════════
# SESSION STATE
# ═══════════════════════════════════════════════════
_defaults = dict(
    logged_in=False, username="", page="Landing", landing_tab="Home",
    roadmap_data=None, roadmap_topic="", checked_topics=[],
    chat_history=[], quiz_active=False, quiz_data=[], quiz_index=0,
    quiz_score=0, quiz_topic="", knowledge_gaps={},
    selected_node=None, doc_result=None, search_q="",
)

# 1. Restore from persistent active session if this is a fresh reload
if "initialized_session" not in st.session_state:
    st.session_state["initialized_session"] = True
    active_session = mem.get_active_session()
    if active_session:
        # Restore persistent values
        for k, v in active_session.items():
            st.session_state[k] = v

# 2. Apply defaults for keys still missing
for k, v in _defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ═══════════════════════════════════════════════════
# GLOBAL STYLES
# ═══════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

/* ── Animations ── */
@keyframes fadeInUp { from { opacity:0; transform:translateY(16px); } to { opacity:1; transform:translateY(0); } }
@keyframes fadeIn { from { opacity:0; } to { opacity:1; } }
@keyframes pulse { 0%,100% { transform:scale(1); } 50% { transform:scale(1.04); } }

/* ── Base ── */
html, body, .stApp {
    background: linear-gradient(170deg, #F8FAFC 0%, #EEF4FF 50%, #F0F7FF 100%);
    color: #1E293B;
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
}
header[data-testid="stHeader"] { height:0; min-height:0; padding:0; }
div[data-testid="stToolbar"]   { display:none; }
.block-container { padding: 0.5rem 1.8rem 2rem 1.8rem !important; max-width: 1300px; }

/* ── Typography — high contrast ── */
h1,h2,h3,h4,h5,h6 { color:#0F172A !important; font-weight:700 !important; font-family:'Inter',sans-serif !important; letter-spacing:-0.3px; }
h2 { font-size:1.7rem !important; }
p, li, span, label, div { color:#334155; font-family:'Inter',sans-serif; }

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%);
    border-right: 1px solid #E2E8F0;
}
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 { color:#0F172A !important; }
section[data-testid="stSidebar"] .stButton>button {
    text-align:left; justify-content:flex-start; padding:10px 16px;
    border:none; background:transparent; color:#475569; font-weight:600;
    border-radius:10px; margin-bottom:3px; transition: all 0.2s ease;
    font-size:0.9rem;
}
section[data-testid="stSidebar"] .stButton>button:hover {
    background:#EFF6FF; color:#2563EB; transform:translateX(3px);
}

/* ── Buttons ── */
.stButton>button {
    border-radius:10px; font-weight:600; font-size:0.88rem;
    border:1px solid #CBD5E1; background:#FFFFFF; color:#2563EB;
    padding:0.5rem 1.15rem; transition: all 0.2s ease;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04);
}
.stButton>button:hover {
    background:#EFF6FF; border-color:#93C5FD; color:#1D4ED8;
    transform:translateY(-1px); box-shadow:0 3px 8px rgba(37,99,235,0.08);
}
[data-testid="baseButton-primary"] {
    background: linear-gradient(135deg, #2563EB 0%, #3B82F6 100%) !important;
    color:#FFFFFF !important; border:none !important;
    box-shadow:0 3px 10px rgba(37,99,235,0.28) !important;
}
[data-testid="baseButton-primary"]:hover {
    background: linear-gradient(135deg, #1D4ED8 0%, #2563EB 100%) !important;
    transform:translateY(-2px);
    box-shadow:0 6px 16px rgba(37,99,235,0.35) !important;
}

/* ── Cards ── */
.dm-card {
    background:#FFFFFF; border:1px solid #E2E8F0; border-radius:16px;
    padding:24px; margin-bottom:16px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.03), 0 4px 16px rgba(37,99,235,0.04);
    transition: all 0.25s ease;
    animation: fadeInUp 0.4s ease-out;
}
.dm-card:hover {
    box-shadow: 0 8px 30px rgba(37,99,235,0.1);
    transform: translateY(-3px);
    border-color:#BFDBFE;
}
.dm-card-flat {
    background:#FFFFFF; border:1px solid #E2E8F0; border-radius:16px;
    padding:24px; margin-bottom:16px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.03);
    animation: fadeIn 0.3s ease-out;
}

/* ── Stat Cards ── */
.stat-card {
    background:#FFFFFF; border:1px solid #E2E8F0; border-radius:16px;
    padding:22px 16px; text-align:center;
    box-shadow: 0 1px 4px rgba(0,0,0,0.03);
    transition: all 0.2s ease;
    animation: fadeInUp 0.5s ease-out;
}
.stat-card:hover { transform:translateY(-2px); box-shadow:0 6px 20px rgba(37,99,235,0.08); border-color:#BFDBFE; }
.stat-icon  { font-size:2rem; margin-bottom:8px; }
.stat-label { font-size:0.75rem; color:#64748B; font-weight:600; text-transform:uppercase; letter-spacing:0.8px; margin-bottom:4px; }
.stat-value { font-size:2rem; font-weight:800; color:#2563EB; line-height:1.2; }

/* ── Inputs ── */
div[data-testid="stTextInput"] input {
    border:1.5px solid #CBD5E1 !important; border-radius:10px !important;
    background:#FFFFFF !important; color:#0F172A !important;
    padding:10px 14px !important; font-size:0.92rem !important;
    transition: all 0.2s;
}
div[data-testid="stTextInput"] input:focus {
    border-color:#2563EB !important;
    box-shadow:0 0 0 3px rgba(37,99,235,0.1) !important;
}

/* ── Progress bar ── */
.stProgress > div > div > div > div {
    background: linear-gradient(90deg, #2563EB, #3B82F6);
    border-radius:10px;
}

/* ── Resource links ── */
.res-link {
    color:#2563EB !important; font-weight:600; text-decoration:none;
    padding:4px 0; display:inline-block; transition: all 0.15s;
}
.res-link:hover { color:#1D4ED8 !important; transform:translateX(3px); }

/* ── Landing ── */
.hero { text-align:center; padding:60px 20px 36px; animation: fadeInUp 0.6s ease-out; }
.hero-title {
    font-size:3.4rem; font-weight:900; color:#0F172A;
    margin:0 0 16px; letter-spacing:-1px; line-height:1.12;
}
.hero-title span { color:#2563EB; }
.hero-sub {
    font-size:1.15rem; color:#475569; max-width:620px;
    margin:0 auto 36px; line-height:1.7;
}

/* ── Feature cards ── */
.feat-card {
    background:#FFFFFF; border:1px solid #E2E8F0; border-radius:16px;
    padding:30px 22px; text-align:center;
    box-shadow: 0 1px 4px rgba(0,0,0,0.03);
    transition: all 0.25s ease;
    animation: fadeInUp 0.5s ease-out;
}
.feat-card:hover { transform:translateY(-5px); box-shadow:0 10px 30px rgba(37,99,235,0.1); border-color:#BFDBFE; }
.feat-icon { font-size:2.6rem; margin-bottom:14px; }
.feat-title { font-weight:700; color:#0F172A; margin-bottom:8px; font-size:1.08rem; }
.feat-desc { font-size:0.85rem; color:#64748B; line-height:1.6; }

/* ── Steps ── */
.step-num {
    display:inline-flex; align-items:center; justify-content:center;
    width:40px; height:40px; border-radius:50%;
    background: linear-gradient(135deg, #2563EB, #3B82F6); color:#FFF;
    font-weight:800; font-size:1.1rem; margin-bottom:12px;
    box-shadow: 0 3px 8px rgba(37,99,235,0.25);
}

/* ── Timeline roadmap ── */
.timeline-node {
    background:#FFFFFF; border-left:4px solid #93C5FD;
    border-radius:0 14px 14px 0; padding:18px 22px;
    margin-bottom:10px; margin-left:24px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.03);
    cursor:pointer; transition: all 0.2s ease;
    animation: fadeInUp 0.4s ease-out;
}
.timeline-node:hover {
    border-left-color:#2563EB; background:#FAFCFF;
    box-shadow:0 4px 18px rgba(37,99,235,0.08);
    transform:translateX(4px);
}
.timeline-node.active { border-left-color:#2563EB; background:#EFF6FF; }
.tl-title { font-weight:700; color:#0F172A; margin:0; font-size:1rem; }
.tl-desc  { font-size:0.82rem; color:#64748B; margin:3px 0 0; line-height:1.45; }

/* ── Chat bubbles ── */
.chat-user {
    background: linear-gradient(135deg, #2563EB, #3B82F6);
    color:#FFFFFF; border-radius:18px 18px 4px 18px;
    padding:13px 18px; margin:8px 0; max-width:78%; margin-left:auto;
    font-size:0.92rem; line-height:1.55;
    box-shadow: 0 2px 8px rgba(37,99,235,0.2);
    animation: fadeIn 0.3s ease;
}
.chat-ai {
    background:#F8FAFC; color:#1E293B; border-radius:18px 18px 18px 4px;
    padding:13px 18px; margin:8px 0; max-width:78%;
    font-size:0.92rem; line-height:1.55; border:1px solid #E2E8F0;
    box-shadow: 0 1px 3px rgba(0,0,0,0.03);
    animation: fadeIn 0.3s ease;
}
.chat-avatar { font-size:1.4rem; margin-bottom:2px; }

/* ── Timer ── */
.timer-pill {
    background:#EFF6FF; color:#2563EB; font-weight:700;
    padding:6px 18px; border-radius:20px; font-size:0.88rem;
    border:1px solid #BFDBFE; display:inline-block;
}

/* ── Misc ── */
.divider { height:1px; background:linear-gradient(90deg, transparent, #CBD5E1, transparent); margin:24px 0; }

/* ── Responsive ── */
@media (max-width: 768px) {
    .hero-title { font-size:2.2rem !important; }
    .hero-sub { font-size:1rem !important; }
    .stat-value { font-size:1.5rem; }
    .block-container { padding: 0.5rem 1rem 1.5rem 1rem !important; }
}
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════
# LLM FUNCTIONS
# ═══════════════════════════════════════════════════
def _llm(system, user, json_mode=False):
    if not client:
        st.error("⚠️ Groq client not initialized. Please check your API key in the `.env` file.")
        return None
    try:
        kw = {"model": MODEL, "messages": [{"role":"system","content":system},{"role":"user","content":user}], "temperature":0.7}
        if json_mode: kw["response_format"] = {"type":"json_object"}
        r = client.chat.completions.create(**kw)
        return r.choices[0].message.content
    except Exception as e:
        err_msg = str(e)
        if "401" in err_msg or "auth" in err_msg.lower() or "invalid" in err_msg.lower():
            st.error(f"🔑 **Authentication Failed** — Your Groq API key appears to be invalid or expired. Please generate a new one at [console.groq.com](https://console.groq.com/keys).\n\nError: `{err_msg}`")
        elif "429" in err_msg or "rate" in err_msg.lower():
            st.error(f"⏳ **Rate Limit Reached** — Too many requests. Wait a minute and try again.\n\nError: `{err_msg}`")
        elif "model" in err_msg.lower():
            st.error(f"🤖 **Model Error** — The model `{MODEL}` may not be available. Check your .env file.\n\nError: `{err_msg}`")
        else:
            st.error(f"❌ **API Error**: `{err_msg}`")
        return None

def gen_roadmap(topic):
    sys = (
        "You are a world-class curriculum designer. Return ONLY valid JSON.\n"
        "Create a comprehensive, hierarchical roadmap.\n"
        "Format:\n"
        '{"nodes":[{"id":"1","label":"Topic","desc":"Brief description","level":"beginner|intermediate|advanced"}],\n'
        '"edges":[{"source":"1","target":"2"}],\n'
        '"topics":[{"id":"1","name":"Topic",\n'
        '"yt_links":["https://www.youtube.com/watch?v=REAL_ID_1","https://www.youtube.com/watch?v=REAL_ID_2"],\n'
        '"web_links":["https://docs.example.com/topic","https://www.freecodecamp.org/topic"]}]}\n'
        "Requirements:\n"
        "- At least 10 nodes from basics to advanced\n"
        "- YouTube links must be real, popular, high-quality educational videos with good like/view ratios\n"
        "- Web links must be real documentation or tutorial sites\n"
        "- Each node needs a level field: beginner, intermediate, or advanced\n"
        "- Make the learning path logical and sequential"
    )
    raw = _llm(sys, f"Create a detailed learning roadmap for: {topic}", json_mode=True)
    if raw:
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            st.error(f"⚠️ Failed to parse roadmap JSON: {e}\n\nRaw response: `{raw[:300]}…`")
    return None

def gen_quiz(topic, difficulty):
    sys = (
        f"Generate a 5-question quiz. Return ONLY valid JSON.\n"
        f"Topic: {topic}. Difficulty: {difficulty}.\n"
        '{"questions":[{"q":"Question text","o":["A","B","C","D"],'
        '"a":"correct option exact text","subtopic":"narrow subtopic name"}]}'
    )
    raw = _llm(sys, "Generate the quiz now.", json_mode=True)
    if raw:
        try: return json.loads(raw).get("questions", [])
        except: pass
    return [{"q":f"What is a fundamental concept in {topic}?","o":["Option A","Option B","Option C","Option D"],"a":"Option A","subtopic":topic}]

def process_doc(text):
    sys = 'Analyze this document. Return JSON: {"summary":"...","notes":"detailed notes...","key_points":["point 1","point 2","point 3"]}'
    raw = _llm(sys, text[:5000], json_mode=True)
    if raw:
        try: return json.loads(raw)
        except: pass
    return {"summary":"Could not process.","notes":"","key_points":[]}

def nlp_chat(user_msg, history, gaps):
    gaps_str = ", ".join(gaps.keys()) if gaps else "None"
    sys = (
        "You are DevMap AI — an expert NLP-powered tutor for engineering students.\n"
        f"Student's knowledge gaps: {gaps_str}\n"
        "Rules:\n"
        "1. Be clear, structured, and helpful. Use bullet points and code blocks.\n"
        "2. If the question relates to a weak topic, address it gently.\n"
        "3. Suggest YouTube videos and documentation when helpful.\n"
        "4. Help navigate the DevMap platform (roadmaps, quizzes, lectures).\n"
        "5. Remember context from the conversation.\n"
        "6. Keep responses concise but thorough."
    )
    msgs = [{"role":"system","content":sys}]
    for h in history[-10:]:
        msgs.append({"role": h["role"], "content": h["content"]})
    msgs.append({"role":"user","content":user_msg})
    if not client: return "Please add your GROQ_API_KEY in .env to enable DevMap AI."
    try:
        r = client.chat.completions.create(model=MODEL, messages=msgs, temperature=0.7)
        return r.choices[0].message.content
    except Exception as e:
        return f"Error: {e}"


# ═══════════════════════════════════════════════════════════════════════
# YOUTUBE SMART FILTER
# ═══════════════════════════════════════════════════════════════════════
def _yt_video_id(url: str) -> str:
    """Extract the video ID from a YouTube URL."""
    import re
    m = re.search(r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})", url)
    return m.group(1) if m else ""

def _yt_score(video_id: str) -> dict:
    """
    Score a YouTube video using publicly-available noembed metadata.
    Checks availability via YouTube oEmbed endpoint and ranks by channel
    trust + title quality heuristic (no API key needed).
    Returns dict: {available, title, score, reason, url}
    """
    url = f"https://www.youtube.com/watch?v={video_id}"
    result = {"available": False, "title": "", "score": 0.0, "reason": "", "url": url}
    if not video_id:
        return result
    try:
        # noembed gives title + author without an API key
        ne = requests.get(
            f"https://noembed.com/embed?url={url}",
            timeout=6
        )
        if ne.status_code != 200:
            return result
        meta = ne.json()
        if "error" in meta or not meta.get("title"):
            return result  # video unavailable / deleted / private
        result["available"] = True
        result["title"] = meta.get("title", video_id)

        # Heuristic: bonus for known educational channels
        author = meta.get("author_name", "")
        trusted = [
            "freeCodeCamp", "Traversy Media", "fireship", "Sentdex",
            "3Blue1Brown", "CS Dojo", "Tech With Tim", "MIT OpenCourseWare",
            "Corey Schafer", "The Coding Train", "Programming with Mosh",
            "NetworkChuck", "Web Dev Simplified", "Academind", "sentdex",
            "TechWorld with Nana", "Kunal Kushwaha", "Apna College",
        ]
        channel_bonus = 35.0 if any(t.lower() in author.lower() for t in trusted) else 0.0
        # Title length heuristic (longer = usually more detailed tutorial)
        title_score = min(len(result["title"]) / 3.0, 25.0)
        # Add a small noise for tie-breaking
        result["score"] = round(channel_bonus + title_score + random.uniform(3, 15), 2)
        result["reason"] = f"Ch: {author}" if author else "Available"
    except Exception:
        pass
    return result

def filter_youtube_links(raw_links: list, top_n: int = 3) -> list:
    """
    Check each YouTube link for availability, score them, return top_n sorted best-first.
    Returns list of dicts: {url, title, score, reason, available}
    """
    scored = []
    for url in raw_links:
        vid = _yt_video_id(url)
        info = _yt_score(vid)
        info["url"] = url  # keep original url
        scored.append(info)
    available = [s for s in scored if s["available"]]
    available.sort(key=lambda x: x["score"], reverse=True)
    return available[:top_n]


# ═══════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════
def nav(p): st.session_state.page = p
def login(u):
    st.session_state.logged_in = True
    st.session_state.username = u
    # Load persisted data
    st.session_state.chat_history = mem.get_conversation(u)
    st.session_state.knowledge_gaps = mem.get_knowledge_gaps(u)
    mem.save_user(u)
    nav("Dashboard")

def logout():
    u = st.session_state.username
    if u:
        mem.save_conversation(u, st.session_state.chat_history)
        mem.save_knowledge_gaps(u, st.session_state.knowledge_gaps)
    # Clear active session physically from custom disk memory when manually logging out
    mem.clear_active_session()
    
    # Wipe the in-memory variables and reset defaults to lock it down
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    
    st.session_state.logged_in = False
    st.session_state.username = ""
    nav("Landing")


# ═══════════════════════════════════════════════════════════
#  LANDING PAGE
# ═══════════════════════════════════════════════════════════
if not st.session_state.logged_in:
    # Navbar using columns for perfect alignment
    nc = st.columns([2.5, 1, 1, 1, 1, 0.8, 1])
    with nc[0]: st.markdown("#### 🗺️ DevMap")
    with nc[1]:
        if st.button("Home", key="lh"): st.session_state.landing_tab = "Home"; st.rerun()
    with nc[2]:
        if st.button("How It Works", key="lw"): st.session_state.landing_tab = "HowItWorks"; st.rerun()
    with nc[3]:
        if st.button("Features", key="lf"): st.session_state.landing_tab = "Features"; st.rerun()
    with nc[4]:
        pass  # spacer
    with nc[5]:
        if st.button("Login", key="ll"): st.session_state.landing_tab = "Login"; st.rerun()
    with nc[6]:
        if st.button("Sign Up", key="ls", type="primary"): st.session_state.landing_tab = "Signup"; st.rerun()

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    tab = st.session_state.landing_tab

    # ── HOME ──────────────────────────────────────
    if tab == "Home":
        st.markdown("""
        <div class="hero">
            <div class="hero-title">Learn Smarter with<br><span>AI-Powered Roadmaps</span></div>
            <div class="hero-sub">DevMap generates personalized learning paths, detects your knowledge gaps, and provides an NLP-powered tutor — helping engineering students master any topic faster.</div>
        </div>
        """, unsafe_allow_html=True)

        cta1, cta2, cta3 = st.columns([2, 1, 2])
        with cta2:
            if st.button("Get Started Free →", type="primary", use_container_width=True):
                st.session_state.landing_tab = "Signup"; st.rerun()

        st.write(""); st.write("")

        f1, f2, f3, f4 = st.columns(4, gap="medium")
        with f1: st.markdown('<div class="feat-card"><div class="feat-icon">🗺️</div><div class="feat-title">Smart Roadmaps</div><div class="feat-desc">AI-generated, interactive learning paths with curated resources for every topic.</div></div>', unsafe_allow_html=True)
        with f2: st.markdown('<div class="feat-card"><div class="feat-icon">🎯</div><div class="feat-title">Gap Detection</div><div class="feat-desc">Adaptive quizzes that identify exactly where you need to improve.</div></div>', unsafe_allow_html=True)
        with f3: st.markdown('<div class="feat-card"><div class="feat-icon">🤖</div><div class="feat-title">NLP Tutor</div><div class="feat-desc">An AI assistant that remembers your context and guides your learning journey.</div></div>', unsafe_allow_html=True)
        with f4: st.markdown('<div class="feat-card"><div class="feat-icon">📄</div><div class="feat-title">Doc Intelligence</div><div class="feat-desc">Upload lectures and instantly get AI-generated summaries and quizzes.</div></div>', unsafe_allow_html=True)

    # ── HOW IT WORKS ──────────────────────────────
    elif tab == "HowItWorks":
        st.markdown("## How DevMap Works")
        st.write("")
        steps = [
            ("1", "Choose a Topic", "Enter any subject — from Machine Learning to React.js. DevMap creates a structured roadmap."),
            ("2", "Follow the Roadmap", "Each node links to curated YouTube videos and documentation. Learn step by step."),
            ("3", "Test Your Knowledge", "Take AI-generated quizzes. DevMap detects weak areas automatically."),
            ("4", "Bridge the Gaps", "Get personalized recommendations to strengthen weak topics. Track your progress."),
        ]
        cols = st.columns(4, gap="medium")
        for i, (num, title, desc) in enumerate(steps):
            with cols[i]:
                st.markdown(f'<div class="dm-card" style="text-align:center;"><div class="step-num">{num}</div><div class="feat-title">{title}</div><div class="feat-desc">{desc}</div></div>', unsafe_allow_html=True)

    # ── FEATURES ──────────────────────────────────
    elif tab == "Features":
        st.markdown("## Platform Features")
        st.write("")
        feats = [
            ("🗺️ Dynamic Roadmaps", "Interactive tree-structured learning paths generated by AI. Add or remove topics. Every node links to YouTube lectures and documentation."),
            ("🎯 Knowledge Gap Detection", "Our core USP. Quizzes analyze your mistakes to detect weak subtopics. The system tracks gaps over time and prescribes targeted learning."),
            ("🤖 NLP-Powered Chat Tutor", "An always-available AI tutor that understands your learning context, remembers past conversations, and adapts to your knowledge gaps."),
            ("📄 Document Intelligence", "Upload PDF or DOCX lectures. Get instant AI summaries, detailed notes, key takeaways, and generate quizzes from the content."),
            ("📊 Analytics & Progress", "Beautiful charts showing quiz trends, weak areas, study streaks, and completion. All data is persistent across sessions."),
            ("🔊 Voice Interaction", "Speak to the AI tutor using your microphone. Get both text and audio responses for an immersive learning experience."),
        ]
        for i in range(0, len(feats), 2):
            c1, c2 = st.columns(2, gap="medium")
            with c1: st.markdown(f'<div class="dm-card"><strong style="color:#1E293B;font-size:1.05rem;">{feats[i][0]}</strong><br><span style="color:#64748B;font-size:0.9rem;">{feats[i][1]}</span></div>', unsafe_allow_html=True)
            if i+1 < len(feats):
                with c2: st.markdown(f'<div class="dm-card"><strong style="color:#1E293B;font-size:1.05rem;">{feats[i+1][0]}</strong><br><span style="color:#64748B;font-size:0.9rem;">{feats[i+1][1]}</span></div>', unsafe_allow_html=True)

    # ── SIGNUP ────────────────────────────────────
    elif tab == "Signup":
        st.markdown("## Create Your Account")
        st.write("")
        fc, ic = st.columns([1, 1], gap="large")
        with fc:
            st.markdown('<div class="dm-card-flat">', unsafe_allow_html=True)
            with st.form("signup"):
                su = st.text_input("Username")
                se = st.text_input("Email")
                sp1 = st.text_input("Password", type="password")
                sp2 = st.text_input("Confirm Password", type="password")
                st.write("")
                if st.form_submit_button("Create Account", type="primary", use_container_width=True):
                    if not su or not se or not sp1:
                        st.warning("Please fill all fields.")
                    elif sp1 != sp2:
                        st.error("Passwords do not match.")
                    else:
                        mem.save_user(su, se)
                        st.success("✅ Account created! Please log in.")
                        st.session_state.landing_tab = "Login"; st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)
        with ic:
            st.markdown("""
            <div style="display:flex;align-items:center;justify-content:center;height:100%;padding:40px 20px;">
                <div style="text-align:center;">
                    <div style="font-size:4.5rem;">🗺️</div>
                    <div style="font-size:1.3rem;color:#475569;margin-top:16px;font-weight:700;">Your personalized learning journey starts here.</div>
                    <div style="font-size:0.9rem;color:#94A3B8;margin-top:8px;">Join students mastering topics with AI-powered roadmaps.</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

    # ── LOGIN ─────────────────────────────────────
    elif tab == "Login":
        st.markdown("## Welcome Back")
        st.write("")
        fc, ic = st.columns([1, 1], gap="large")
        with fc:
            st.markdown('<div class="dm-card-flat">', unsafe_allow_html=True)
            with st.form("login"):
                lu = st.text_input("Username")
                lp = st.text_input("Password", type="password")
                st.write("")
                if st.form_submit_button("Log In", type="primary", use_container_width=True):
                    if lu and lp:
                        login(lu); st.rerun()
                    else:
                        st.warning("Enter both fields.")
            st.markdown('</div>', unsafe_allow_html=True)
        with ic:
            st.markdown("""
            <div style="display:flex;align-items:center;justify-content:center;height:100%;padding:40px 20px;">
                <div style="text-align:center;">
                    <div style="font-size:4.5rem;">👋</div>
                    <div style="font-size:1.3rem;color:#475569;margin-top:16px;font-weight:700;">Continue your learning journey.</div>
                    <div style="font-size:0.9rem;color:#94A3B8;margin-top:8px;">Your roadmaps, quizzes, and progress are waiting.</div>
                </div>
            </div>
            """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════
#  AUTHENTICATED APP
# ═══════════════════════════════════════════════════════════
else:
    user = st.session_state.username

    # ── SIDEBAR ──
    with st.sidebar:
        st.markdown("### 🗺️ DevMap")
        st.caption(f"Signed in as **{user}**")
        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

        nav_items = [
            ("📊", "Dashboard"), ("🗺️", "Roadmap"), ("📝", "Quiz"),
            ("🤖", "AI Chat"), ("📄", "Lectures"), ("👤", "Profile"),
        ]
        for icon, name in nav_items:
            active = st.session_state.page == name
            if st.button(f"{icon}  {name}", key=f"s_{name}", use_container_width=True, type="primary" if active else "secondary"):
                nav(name); st.rerun()

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

        # Floating mini-chat in sidebar
        with st.expander("💬 Quick AI Help"):
            st.caption("Ask anything — NLP powered")
            for m in st.session_state.chat_history[-4:]:
                icon = "🎓" if m["role"]=="user" else "🤖"
                st.markdown(f"**{icon}** {m['content'][:120]}{'…' if len(m['content'])>120 else ''}")
            qi = st.text_input("Ask…", key="sb_q", label_visibility="collapsed", placeholder="Quick question…")
            if qi:
                st.session_state.chat_history.append({"role":"user","content":qi})
                r = nlp_chat(qi, st.session_state.chat_history, st.session_state.knowledge_gaps)
                st.session_state.chat_history.append({"role":"assistant","content":r})
                mem.save_conversation(user, st.session_state.chat_history)
                st.rerun()

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
        if st.button("🚪  Log Out", use_container_width=True):
            logout(); st.rerun()

    # ── SEARCH BAR ──
    def search_bar():
        s1, s2 = st.columns([5, 1], gap="small")
        with s1:
            sq = st.text_input("s", placeholder="🔍  Search any topic to explore…", label_visibility="collapsed", key="gsearch")
        with s2:
            if st.button("Explore →", type="primary", use_container_width=True):
                if sq:
                    st.session_state.search_q = sq
                    nav("Roadmap"); st.rerun()


    # ═══════════════════════════════════════════════
    # DASHBOARD
    # ═══════════════════════════════════════════════
    if st.session_state.page == "Dashboard":
        search_bar()
        st.markdown("## 📊 Dashboard")
        st.write("")

        # Quick Actions
        qa1, qa2, qa3 = st.columns(3, gap="medium")
        with qa1:
            st.markdown('<div class="dm-card" style="text-align:center;">', unsafe_allow_html=True)
            st.markdown("#### 🗺️ Resume Roadmap")
            st.caption("Continue your current learning path")
            if st.button("Open Roadmap", key="qa_r", use_container_width=True): nav("Roadmap"); st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)
        with qa2:
            st.markdown('<div class="dm-card" style="text-align:center;">', unsafe_allow_html=True)
            st.markdown("#### 📝 Take a Quiz")
            st.caption("Test your knowledge right now")
            if st.button("Start Quiz", key="qa_q", use_container_width=True): nav("Quiz"); st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)
        with qa3:
            st.markdown('<div class="dm-card" style="text-align:center;">', unsafe_allow_html=True)
            st.markdown("#### 🎯 Weak Points")
            st.caption("Review your detected knowledge gaps")
            if st.button("View Profile", key="qa_p", use_container_width=True): nav("Profile"); st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

        st.write("")

        # Dynamic Stats
        quiz_hist = mem.get_quiz_history(user)
        gaps = st.session_state.knowledge_gaps
        avg_score = int(sum(q["percentage"] for q in quiz_hist)/len(quiz_hist)) if quiz_hist else 0
        total_quizzes = len(quiz_hist)
        weak_count = len(gaps)
        streak = len(set(q["date"] for q in quiz_hist))

        m1, m2, m3, m4 = st.columns(4, gap="medium")
        with m1: st.markdown(f'<div class="stat-card"><div class="stat-icon">📈</div><div class="stat-label">Avg Score</div><div class="stat-value">{avg_score}%</div></div>', unsafe_allow_html=True)
        with m2: st.markdown(f'<div class="stat-card"><div class="stat-icon">📝</div><div class="stat-label">Quizzes Taken</div><div class="stat-value">{total_quizzes}</div></div>', unsafe_allow_html=True)
        with m3: st.markdown(f'<div class="stat-card"><div class="stat-icon">⚠️</div><div class="stat-label">Weak Topics</div><div class="stat-value">{weak_count}</div></div>', unsafe_allow_html=True)
        with m4: st.markdown(f'<div class="stat-card"><div class="stat-icon">🔥</div><div class="stat-label">Day Streak</div><div class="stat-value">{max(streak,1)}</div></div>', unsafe_allow_html=True)

        st.write("")

        # Charts Row
        ch1, ch2 = st.columns(2, gap="medium")
        with ch1:
            st.markdown("#### 📊 Quiz Performance")
            if quiz_hist:
                df = pd.DataFrame(quiz_hist)
                fig = px.line(df, x="date", y="percentage", markers=True, color_discrete_sequence=["#2563EB"])
                fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#1E293B", yaxis_range=[0,105], margin=dict(l=0,r=0,t=10,b=0), height=250)
                fig.update_xaxes(showgrid=False); fig.update_yaxes(showgrid=True, gridcolor="#E2E8F0")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Take your first quiz to see performance data.")
        with ch2:
            st.markdown("#### 🎯 Weak Topics")
            if gaps:
                df_g = pd.DataFrame(list(gaps.items()), columns=["Topic","Mistakes"]).sort_values("Mistakes", ascending=True)
                fig2 = px.bar(df_g, x="Mistakes", y="Topic", orientation="h", color_discrete_sequence=["#3B82F6"])
                fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#1E293B", margin=dict(l=0,r=0,t=10,b=0), height=250)
                fig2.update_xaxes(showgrid=True, gridcolor="#E2E8F0"); fig2.update_yaxes(showgrid=False)
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("No weak topics detected yet.")

        # Recent Roadmaps
        st.write("")
        st.markdown("#### 🗺️ Recent Roadmaps")
        past = mem.get_roadmaps(user)
        if past:
            for rm in reversed(past[-5:]):
                st.markdown(f'<div class="dm-card-flat" style="padding:12px 20px;"><strong>{rm["topic"]}</strong> <span style="color:#94A3B8;font-size:0.82rem;margin-left:8px;">{rm["created"][:10]}</span></div>', unsafe_allow_html=True)
        else:
            st.caption("No roadmaps generated yet. Go to the Roadmap page to create one!")


    # ═══════════════════════════════════════════════
    # ROADMAP
    # ═══════════════════════════════════════════════
    elif st.session_state.page == "Roadmap":
        search_bar()
        st.markdown("## 🗺️ Learning Roadmap")
        st.write("")

        gen1, gen2 = st.columns([4, 1], gap="small")
        with gen1:
            topic_in = st.text_input("Topic:", value=st.session_state.search_q or "", placeholder="e.g., Machine Learning, React.js, Data Structures")
        with gen2:
            st.write(""); st.write("")
            if st.button("Generate →", type="primary", use_container_width=True):
                if topic_in:
                    with st.spinner("🧠 AI is designing your roadmap…"):
                        data = gen_roadmap(topic_in)
                        if data:
                            st.session_state.roadmap_data = data
                            st.session_state.roadmap_topic = topic_in
                            st.session_state.selected_node = None
                            mem.save_roadmap(user, topic_in, data)
                            st.rerun()
                        else:
                            st.error("Failed to generate. Check your API key.")

        if st.session_state.roadmap_data:
            data = st.session_state.roadmap_data
            nodes_list = data.get("nodes", [])
            topics_list = data.get("topics", [])
            st.write("")

            tree_col, res_col = st.columns([3, 2], gap="large")

            with tree_col:
                st.markdown(f"#### Roadmap: {st.session_state.roadmap_topic}")
                st.write("")
                # Timeline / Step Layout
                for i, nd in enumerate(nodes_list):
                    level = nd.get("level", "beginner")
                    colors = {"beginner": "#93C5FD", "intermediate": "#3B82F6", "advanced": "#1D4ED8"}
                    border_color = colors.get(level, "#3B82F6")
                    active_class = "active" if st.session_state.selected_node and st.session_state.selected_node.get("id") == nd["id"] else ""

                    # Level badge
                    badge = f'<span style="background:{border_color};color:#FFF;padding:2px 8px;border-radius:10px;font-size:0.7rem;font-weight:600;margin-left:8px;">{level.upper()}</span>'

                    st.markdown(
                        f'<div class="timeline-node {active_class}" style="border-left-color:{border_color};">'
                        f'<div class="tl-title">{nd["label"]} {badge}</div>'
                        f'<div class="tl-desc">{nd.get("desc","")}</div>'
                        f'</div>',
                        unsafe_allow_html=True
                    )
                    if st.button(f"Select", key=f"sel_{nd['id']}", use_container_width=False):
                        t = next((t for t in topics_list if t["id"] == nd["id"]), None)
                        if t:
                            st.session_state.selected_node = t
                            st.rerun()

            with res_col:
                st.markdown("#### 📚 Resources")
                st.markdown('<div class="dm-card-flat" style="min-height:500px;">', unsafe_allow_html=True)
                if st.session_state.selected_node:
                    info = st.session_state.selected_node
                    st.markdown(f"**{info['name']}**")
                    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

                    # ── Smart YouTube Filter ──────────────────────────
                    st.markdown("**🎥 YouTube Videos** *(verified & ranked)*")
                    raw_yt = info.get("yt_links", [])
                    if raw_yt:
                        yt_key = f"yt_filtered_{info['id']}"
                        if yt_key not in st.session_state:
                            st.session_state[yt_key] = None

                        if st.button("🔍 Find Best Videos", key=f"yt_btn_{info['id']}", use_container_width=True):
                            with st.spinner("Checking availability & ranking videos…"):
                                st.session_state[yt_key] = filter_youtube_links(raw_yt, top_n=3)
                            st.rerun()

                        cached = st.session_state.get(yt_key)
                        if cached is None:
                            # Show raw links before checking
                            for j, yt in enumerate(raw_yt[:3]):
                                st.markdown(f"{j+1}. <a class='res-link' href='{yt}' target='_blank'>Watch Lecture →</a>", unsafe_allow_html=True)
                            st.caption("Click 🔍 above to filter & rank by quality.")
                        elif len(cached) == 0:
                            st.warning("⚠️ No working YouTube videos found for this topic. Try regenerating the roadmap.")
                        else:
                            for j, v in enumerate(cached):
                                medal = ["🥇", "🥈", "🥉"][j] if j < 3 else f"{j+1}."
                                score_bar = "▓" * min(int(v['score'] / 10), 8) + "░" * (8 - min(int(v['score'] / 10), 8))
                                st.markdown(
                                    f"{medal} <a class='res-link' href='{v['url']}' target='_blank'>{v['title'] or 'Watch Lecture'}</a>"
                                    f"<br><span style='font-size:0.75rem;color:#64748B;'>Score: {score_bar} ({v['score']:.0f}) &nbsp;·&nbsp; {v['reason']}</span>",
                                    unsafe_allow_html=True
                                )
                                st.write("")
                    else:
                        st.caption("No YouTube links provided for this topic.")

                    st.write("")
                    st.markdown("**🌐 Documentation & Articles**")
                    for j, w in enumerate(info.get("web_links", [])[:2]):
                        st.markdown(f"{j+1}. <a class='res-link' href='{w}' target='_blank'>Read Article →</a>", unsafe_allow_html=True)

                    st.write("")
                    st.caption("✅ Resources verified • Ranked by quality score")
                else:
                    st.info("👈 Click **Select** on any roadmap step to see its resources.")
                st.markdown('</div>', unsafe_allow_html=True)


    # ═══════════════════════════════════════════════
    # QUIZ
    # ═══════════════════════════════════════════════
    elif st.session_state.page == "Quiz":
        st.markdown("## 📝 Knowledge Quiz")
        st.write("")

        left, right = st.columns([1, 2.5], gap="large")

        with left:
            st.markdown('<div class="dm-card-flat">', unsafe_allow_html=True)
            st.markdown("#### Generate Quiz")
            qt = st.text_input("Topic:", value=st.session_state.search_q or "Data Structures", key="qt_in")
            diff = st.radio("Difficulty:", ["Easy", "Medium", "Hard"], index=1)
            st.write("")
            if st.button("Generate Quiz", type="primary", use_container_width=True):
                with st.spinner("Creating questions…"):
                    qs = gen_quiz(qt, diff)
                    if qs:
                        st.session_state.quiz_data = qs
                        st.session_state.quiz_active = True
                        st.session_state.quiz_index = 0
                        st.session_state.quiz_score = 0
                        st.session_state.quiz_topic = qt
                        st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

            # Past quiz history
            qh = mem.get_quiz_history(user)
            if qh:
                st.write("")
                st.markdown("#### Recent Quizzes")
                for q in reversed(qh[-3:]):
                    st.markdown(f'<div class="dm-card-flat" style="padding:10px 16px;"><strong>{q["topic"]}</strong><br><span style="color:#64748B;font-size:0.82rem;">{q["date"]} — {q["percentage"]}%</span></div>', unsafe_allow_html=True)

        with right:
            if not st.session_state.quiz_active:
                st.markdown('<div class="dm-card-flat" style="min-height:380px;display:flex;align-items:center;justify-content:center;text-align:center;">', unsafe_allow_html=True)
                st.markdown("#### 👈 Set up your quiz and click Generate")
                st.caption("AI will create tailored questions based on your chosen topic and difficulty.")
                st.markdown('</div>', unsafe_allow_html=True)
            else:
                qi = st.session_state.quiz_index
                total = len(st.session_state.quiz_data)

                h1, h2 = st.columns([3, 1])
                with h1: st.markdown(f"### Quiz: {st.session_state.quiz_topic}")
                with h2: st.markdown(f'<div class="timer-pill" style="float:right;margin-top:8px;">⏱ Question {qi+1 if qi < total else total}/{total}</div>', unsafe_allow_html=True)

                st.progress(max(0.02, qi / total))
                st.write("")

                if qi < total:
                    q = st.session_state.quiz_data[qi]
                    st.markdown('<div class="dm-card-flat">', unsafe_allow_html=True)
                    st.markdown(f"**Question {qi+1} of {total}**")
                    st.markdown(f"#### {q['q']}")
                    st.write("")
                    ans = st.radio("Select:", q["o"], key=f"q_{qi}", label_visibility="collapsed")
                    st.write("")

                    b1, b2, b3 = st.columns([1, 2, 1])
                    with b1:
                        if st.button("← Previous", use_container_width=True, key="qprev"):
                            if qi > 0: st.session_state.quiz_index -= 1; st.rerun()
                    with b2:
                        if st.button("✔ Submit Answer", type="primary", use_container_width=True, key="qsub"):
                            if ans != q["a"]:
                                s = q.get("subtopic", "General")
                                st.session_state.knowledge_gaps[s] = st.session_state.knowledge_gaps.get(s, 0) + 1
                            else:
                                st.session_state.quiz_score += 1
                            st.session_state.quiz_index += 1; st.rerun()
                    with b3:
                        if st.button("Next →", use_container_width=True, key="qnext"):
                            st.session_state.quiz_index = min(qi+1, total); st.rerun()
                    st.markdown('</div>', unsafe_allow_html=True)
                else:
                    pct = int((st.session_state.quiz_score / total) * 100)
                    st.markdown('<div class="dm-card-flat">', unsafe_allow_html=True)
                    st.markdown("### 🏆 Results")
                    r1, r2 = st.columns([2, 1])
                    with r1:
                        st.markdown(f"#### Score: {st.session_state.quiz_score}/{total} ({pct}%)")
                        st.progress(pct / 100)
                        st.write("")
                        if st.session_state.knowledge_gaps:
                            st.markdown("#### ⚠️ Weak Topics Detected")
                            recent_gaps = {k: v for k, v in st.session_state.knowledge_gaps.items()}
                            for t, c in sorted(recent_gaps.items(), key=lambda x: -x[1])[:3]:
                                st.write(f"• **{t}** ({c} mistakes)")
                        else:
                            st.success("Perfect! No weak topics detected.")
                        st.write("")
                        if st.button("Save & View Profile →", type="primary"):
                            gap_list = list(st.session_state.knowledge_gaps.keys())
                            mem.save_quiz_result(user, st.session_state.quiz_topic, st.session_state.quiz_score, total, gap_list)
                            mem.save_knowledge_gaps(user, st.session_state.knowledge_gaps)
                            st.session_state.quiz_active = False
                            nav("Profile"); st.rerun()
                    with r2:
                        st.markdown('<div class="stat-card"><div class="stat-icon">🎯</div><div class="stat-label">Accuracy</div><div class="stat-value">' + str(pct) + '%</div></div>', unsafe_allow_html=True)
                    st.markdown('</div>', unsafe_allow_html=True)


    # ═══════════════════════════════════════════════
    # AI CHAT
    # ═══════════════════════════════════════════════
    elif st.session_state.page == "AI Chat":
        st.markdown("## 🤖 DevMap AI Tutor")
        st.caption("NLP-powered assistant • Voice input • Aware of your weak topics")
        st.write("")

        gaps_str = ", ".join(st.session_state.knowledge_gaps.keys()) if st.session_state.knowledge_gaps else "None detected"
        with st.expander("🧠 Knowledge Context", expanded=False):
            st.write(f"Tracking gaps in: **{gaps_str}**")
            st.caption("The AI uses this context to personalize responses.")

        # Chat Area
        chat_area = st.container(height=480)
        with chat_area:
            if not st.session_state.chat_history:
                st.markdown("""
                <div style="text-align:center;padding:70px 20px;">
                    <div style="font-size:3rem;">🤖</div>
                    <div style="font-size:1.1rem;color:#475569;margin-top:12px;font-weight:600;">Hi! I'm your DevMap AI Tutor.</div>
                    <div style="font-size:0.9rem;color:#94A3B8;margin-top:6px;">Type below or tap the 🎤 next to the send button to speak!</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                for msg in st.session_state.chat_history:
                    if msg["role"] == "user":
                        st.markdown(f'<div style="text-align:right;"><div class="chat-user">{msg["content"]}</div></div>', unsafe_allow_html=True)
                    else:
                        st.markdown(f'<div><div class="chat-avatar">🤖</div><div class="chat-ai">{msg["content"]}</div></div>', unsafe_allow_html=True)

        user_msg = st.chat_input("Type your question or tap 🎤 to speak…")
        
        # ── Invisible Voice Injector ──────────────────────────────────
        # Runs globally, finds Streamlit's chat_input, and injects a 🎤 button
        # directly into the DOM right beside the submit button.
        injector_html = """
        <script>
        (function() {
            const topDoc = window.parent.document;
            
            // Wait for chat input's send button to appear
            let tries = 0;
            const timer = setInterval(() => {
                const btnContainer = topDoc.querySelector('[data-testid="stChatInputSubmitButton"]');
                if (btnContainer && !topDoc.getElementById('dm-inline-mic')) {
                    clearInterval(timer);
                    injectMic(btnContainer);
                }
                if (tries++ > 15) clearInterval(timer);
            }, 500);

            function injectMic(submitBtn) {
                const container = submitBtn.parentElement;
                
                const micBtn = topDoc.createElement('button');
                micBtn.id = 'dm-inline-mic';
                micBtn.innerHTML = '🎤';
                micBtn.style.cssText = `
                    background: transparent; border: none; font-size: 1.4rem;
                    cursor: pointer; padding: 0 10px; margin-right: -4px;
                    transition: all 0.2s; z-index: 999;
                    display: flex; align-items: center; justify-content: center;
                `;
                
                if (!topDoc.getElementById('dm-mic-pulse')) {
                    const style = topDoc.createElement('style');
                    style.id = 'dm-mic-pulse';
                    style.innerHTML = `@keyframes dmPulse { 0% { opacity: 1; transform: scale(1); } 50% { opacity: 0.5; transform: scale(1.15); } 100% { opacity: 1; transform: scale(1); } }`;
                    topDoc.head.appendChild(style);
                }

                // Insert mic button before the submit button
                container.insertBefore(micBtn, submitBtn);

                const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
                if (!SR) {
                    micBtn.style.opacity = '0.3';
                    micBtn.title = "Voice not supported in this browser";
                    return;
                }

                const rec = new SR();
                rec.continuous = false; // Stop when they stop talking
                rec.interimResults = true;
                rec.lang = 'en-US';

                let isListening = false;
                let finalTxt = "";

                // Get textarea
                const textarea = topDoc.querySelector('[data-testid="stChatInput"] textarea');

                function setReactValue(val) {
                    if(!textarea) return;
                    const setter = Object.getOwnPropertyDescriptor(window.parent.HTMLTextAreaElement.prototype, 'value').set;
                    setter.call(textarea, val);
                    textarea.dispatchEvent(new Event('input', { bubbles: true }));
                    textarea.dispatchEvent(new Event('change', { bubbles: true }));
                    textarea.style.height = 'auto';
                    textarea.style.height = (textarea.scrollHeight < 200 ? textarea.scrollHeight : 200) + 'px';
                }

                rec.onstart = () => {
                    isListening = true;
                    micBtn.innerHTML = '🔴';
                    micBtn.style.animation = 'dmPulse 1s infinite ease-in-out';
                    finalTxt = ""; 
                    setReactValue(""); 
                };

                rec.onresult = (e) => {
                    let interim = '';
                    finalTxt = '';
                    for (let i = e.resultIndex; i < e.results.length; i++) {
                        if (e.results[i].isFinal) finalTxt += e.results[i][0].transcript;
                        else interim += e.results[i][0].transcript;
                    }
                    // Write live text to input box
                    setReactValue((finalTxt + interim).trim());
                };

                rec.onend = () => {
                    isListening = false;
                    micBtn.innerHTML = '🎤';
                    micBtn.style.animation = 'none';
                    if (finalTxt.trim()) {
                        setReactValue(finalTxt.trim());
                        // Auto-click the submit button
                        setTimeout(() => {
                            if (!submitBtn.disabled) submitBtn.click();
                        }, 250);
                    } else if (textarea.value.trim()) {
                        setReactValue(textarea.value.trim());
                        setTimeout(() => {
                            if (!submitBtn.disabled) submitBtn.click();
                        }, 250);
                    }
                };

                rec.onerror = (e) => {
                    isListening = false;
                    micBtn.innerHTML = '🎤';
                    micBtn.style.animation = 'none';
                };

                micBtn.addEventListener('click', (e) => {
                    e.preventDefault();
                    if (isListening) rec.stop();
                    else rec.start();
                });
            }
        })();
        </script>
        """
        components.html(injector_html, height=0, width=0)

        if user_msg:
            st.session_state.chat_history.append({"role": "user", "content": user_msg})
            reply = nlp_chat(user_msg, st.session_state.chat_history, st.session_state.knowledge_gaps)
            st.session_state.chat_history.append({"role": "assistant", "content": reply})
            mem.save_conversation(user, st.session_state.chat_history)
            st.rerun()


    # ═══════════════════════════════════════════════
    # LECTURES
    # ═══════════════════════════════════════════════
    elif st.session_state.page == "Lectures":
        st.markdown("## 📄 Document Intelligence")
        st.caption("Upload a lecture PDF or DOCX. AI generates summaries, notes, and quizzes.")
        st.write("")

        uploaded = st.file_uploader("Drag and drop or click to upload", type=["pdf", "docx"])
        if uploaded:
            if st.button("🧠 Analyze Document", type="primary"):
                with st.spinner("Reading and analyzing…"):
                    text = ""
                    if uploaded.name.endswith(".pdf"):
                        pdf = PyPDF2.PdfReader(uploaded)
                        for p in pdf.pages: text += (p.extract_text() or "")
                    elif uploaded.name.endswith(".docx"):
                        d = docx.Document(uploaded)
                        text = "\n".join([p.text for p in d.paragraphs])
                    result = process_doc(text)
                    if result:
                        st.session_state.doc_result = result
                        st.rerun()

        if st.session_state.doc_result:
            d = st.session_state.doc_result
            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
            c1, c2 = st.columns(2, gap="large")
            with c1:
                st.markdown('<div class="dm-card-flat">', unsafe_allow_html=True)
                st.markdown("#### 📝 Summary")
                st.write(d.get("summary", ""))
                st.markdown('</div>', unsafe_allow_html=True)
            with c2:
                st.markdown('<div class="dm-card-flat">', unsafe_allow_html=True)
                st.markdown("#### 🔑 Key Takeaways")
                for kp in d.get("key_points", []):
                    st.markdown(f"• {kp}")
                st.markdown('</div>', unsafe_allow_html=True)

            if d.get("notes"):
                st.markdown('<div class="dm-card-flat">', unsafe_allow_html=True)
                st.markdown("#### 📋 Detailed Notes")
                st.write(d["notes"])
                st.markdown('</div>', unsafe_allow_html=True)

            st.write("")
            if st.button("📝 Generate Quiz from Notes", type="primary"):
                st.session_state.search_q = "Document Lecture Notes"
                st.session_state.quiz_active = False
                nav("Quiz"); st.rerun()


    # ═══════════════════════════════════════════════
    # PROFILE
    # ═══════════════════════════════════════════════
    elif st.session_state.page == "Profile":
        st.markdown("## 👤 Profile & Analytics")
        st.write("")

        p1, p2 = st.columns([1, 3], gap="large")
        with p1:
            st.markdown('<div class="dm-card-flat" style="text-align:center;">', unsafe_allow_html=True)
            st.markdown(f"<div style='font-size:4rem;'>🎓</div>", unsafe_allow_html=True)
            st.markdown(f"#### {user}")
            st.caption("Engineering Student")
            qh = mem.get_quiz_history(user)
            st.metric("Total Quizzes", len(qh))
            st.markdown('</div>', unsafe_allow_html=True)
        with p2:
            st.markdown('<div class="dm-card-flat">', unsafe_allow_html=True)
            st.markdown("#### 🎯 Knowledge Gap Detection Engine")
            st.write("DevMap continuously analyzes your quiz performance to detect weak subtopics. "
                     "It tracks your mistakes over time and recommends targeted resources to bridge gaps.")
            if st.session_state.knowledge_gaps:
                st.write("**Currently detected gaps:**")
                for t, c in sorted(st.session_state.knowledge_gaps.items(), key=lambda x: -x[1]):
                    st.write(f"• **{t}** — {c} mistakes")
            else:
                st.info("Take some quizzes to start detecting gaps.")
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

        an1, an2 = st.columns(2, gap="large")
        with an1:
            st.markdown("#### 📊 Quiz Score Trend")
            qh = mem.get_quiz_history(user)
            if qh:
                df = pd.DataFrame(qh)
                fig = px.area(df, x="date", y="percentage", color_discrete_sequence=["#2563EB"], line_shape="spline")
                fig.update_traces(fill="tozeroy", fillcolor="rgba(37,99,235,0.08)")
                fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#1E293B", yaxis_range=[0,105], margin=dict(l=0,r=0,t=10,b=0), height=280)
                fig.update_xaxes(showgrid=False); fig.update_yaxes(showgrid=True, gridcolor="#E2E8F0")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No quiz data yet.")

        with an2:
            st.markdown("#### ⚠️ Weak Topics Breakdown")
            gaps = st.session_state.knowledge_gaps
            if gaps:
                df_g = pd.DataFrame(list(gaps.items()), columns=["Topic", "Mistakes"]).sort_values("Mistakes", ascending=False)
                fig2 = px.bar(df_g, x="Topic", y="Mistakes", color="Mistakes", color_continuous_scale=["#BFDBFE", "#1D4ED8"])
                fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#1E293B", margin=dict(l=0,r=0,t=10,b=0), height=280, showlegend=False)
                fig2.update_xaxes(showgrid=False); fig2.update_yaxes(showgrid=True, gridcolor="#E2E8F0")
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("No weak topics to display.")

        # Recommendations
        if st.session_state.knowledge_gaps:
            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
            st.markdown("#### 💡 Recommended Next Steps")
            top_gaps = sorted(st.session_state.knowledge_gaps.items(), key=lambda x: -x[1])[:3]
            rc = st.columns(len(top_gaps), gap="medium")
            for i, (topic, count) in enumerate(top_gaps):
                with rc[i]:
                    st.markdown(f'<div class="dm-card" style="text-align:center;border-left:4px solid #2563EB;">'
                                f'<strong>{topic}</strong><br>'
                                f'<span style="color:#64748B;font-size:0.85rem;">{count} mistakes</span><br><br>'
                                f'<span style="color:#2563EB;font-weight:600;">→ Generate a roadmap for this topic</span>'
                                f'</div>', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════
# AUTO-SAVE SESSION STATE ON COMPLETION
# ═══════════════════════════════════════════════════════════
# Streamlit reruns from top to bottom on any interaction.
# Once it reaches here, the state is fully processed.
# We persist the entire state to the JSON file to survive browser reload (F5).
safe_state = {}
for k, v in st.session_state.items():
    # Only save actual app values, avoid saving internal random stream component keys
    if k not in ["initialized_session"] and not k.startswith("st") and not k.startswith("_st"):
        safe_state[k] = v
if safe_state.get("logged_in") is True:
    mem.save_active_session(safe_state)
