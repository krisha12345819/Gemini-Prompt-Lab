"""app.py - Prompt Lab ✨ (Streamlit, dark glass design). Run:  streamlit run app.py"""
import os
import datetime
import pandas as pd
import streamlit as st
import llm_utils as lu

FEEDBACK_FILE = "feedback.csv"
COLS = ["timestamp", "tab", "technique", "model", "temperature", "input",
        "output", "rating", "comment"]
GOAL = 15  # the assignment needs 15+ ratings

st.set_page_config(page_title="Prompt Lab", page_icon="🧪", layout="wide")

# ------------------------------- 3 colour themes ----------------------------
PALETTES = {
    "🌌 Midnight Neon": {"bg": "radial-gradient(circle at 15% 0%, #2a1b5e 0%, #0f0c29 45%, #0a0a18 100%)",
                         "side": "#0d0b24", "a1": "#22d3ee", "a2": "#a855f7"},
    "🍬 Candy Pop":     {"bg": "radial-gradient(circle at 85% 0%, #5b1a4a 0%, #1a0f2e 50%, #110a20 100%)",
                         "side": "#1b0f2b", "a1": "#ff5fa2", "a2": "#ffb86b"},
    "🌊 Ocean Mint":    {"bg": "radial-gradient(circle at 10% 0%, #0b4f6c 0%, #0a2540 50%, #071a2e 100%)",
                         "side": "#081d33", "a1": "#2dd4bf", "a2": "#60a5fa"},
}

CSS = """
<style>
.stApp {background: __BG__; color: #f1f0ff;}
[data-testid="stSidebar"] {background: __SIDE__; border-right: 1px solid rgba(255,255,255,.08);}
[data-testid="stHeader"] {background: transparent;}

/* hero */
.hero {text-align:center; padding: 1.6rem 1rem 1rem;}
.hero .title {font-size: 3.2rem; font-weight: 900; line-height: 1.1;
    background: linear-gradient(90deg, __A1__, __A2__); -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;}
.hero .sub {font-size: 1.1rem; opacity: .85; margin-top: .4rem;}
.chip {display:inline-block; padding:.25rem .9rem; margin:.7rem .25rem 0; border-radius:999px;
    background: rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.18); font-size:.85rem;}

/* pill tabs */
.stTabs [data-baseweb="tab-list"] {gap:.4rem; background: rgba(255,255,255,.06); padding:.35rem;
    border-radius:999px; justify-content:center;}
.stTabs [data-baseweb="tab"] {border-radius:999px; padding:.5rem 1.3rem; font-weight:700; color:#d8d6ff;}
.stTabs [aria-selected="true"] {background: linear-gradient(90deg, __A1__, __A2__); color:#0b0b1a !important;}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {display:none;}

/* glass metric cards (text colours forced so they are always readable) */
div[data-testid="stMetric"] {background: rgba(255,255,255,.07); border:1px solid rgba(255,255,255,.15);
    padding:.9rem 1.1rem; border-radius:18px; backdrop-filter: blur(10px);}
div[data-testid="stMetricLabel"] * {color:#cfcdf5 !important; font-weight:600;}
div[data-testid="stMetricValue"] * {color:#ffffff !important; font-weight:800;}

/* glass containers: forms and expanders */
[data-testid="stForm"], [data-testid="stExpander"] {background: rgba(255,255,255,.05);
    border:1px solid rgba(255,255,255,.14); border-radius:18px;}

/* buttons */
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
    background: linear-gradient(90deg, __A1__, __A2__); color:#0b0b1a; border:none;
    border-radius:999px; font-weight:800; padding:.5rem 1.6rem;}
.stButton > button:hover, .stFormSubmitButton > button:hover {filter: brightness(1.12);}

/* result badge */
.result {font-size:2.2rem; font-weight:900; text-align:center; padding:1.2rem; border-radius:20px;
    margin:.8rem 0; letter-spacing:.05em;}
.result.positive {background:rgba(34,197,94,.15); color:#86efac; border:2px solid #22c55e;
    box-shadow:0 0 30px rgba(34,197,94,.35);}
.result.negative {background:rgba(239,68,68,.15); color:#fca5a5; border:2px solid #ef4444;
    box-shadow:0 0 30px rgba(239,68,68,.35);}
.result.neutral {background:rgba(99,102,241,.18); color:#c7d2fe; border:2px solid #818cf8;
    box-shadow:0 0 30px rgba(129,140,248,.35);}
</style>
"""

# ----------------------------- feedback helpers -----------------------------
def save_feedback(row):
    pd.DataFrame([row], columns=COLS).to_csv(
        FEEDBACK_FILE, mode="a", header=not os.path.exists(FEEDBACK_FILE), index=False)


def load_feedback():
    if os.path.exists(FEEDBACK_FILE):
        return pd.read_csv(FEEDBACK_FILE)
    return pd.DataFrame(columns=COLS)


def rating_form(form_key, tab, technique, user_input, output, temperature):
    """⭐ rating form. Saves one row to feedback.csv."""
    with st.form(form_key):
        st.markdown("#### ⭐ How good was this answer?")
        rating = st.radio("Rating", [1, 2, 3, 4, 5], index=3, horizontal=True,
                          format_func=lambda n: "⭐" * n, label_visibility="collapsed")
        comment = st.text_input("💬 Comment (optional)")
        if st.form_submit_button("🚀 Submit rating"):
            save_feedback({
                "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
                "tab": tab, "technique": technique, "model": lu.MODEL_ID,
                "temperature": temperature, "input": user_input[:300],
                "output": output[:500], "rating": rating, "comment": comment})
            st.toast("Thanks for your feedback! 🎉", icon="💖")
            st.success("✅ Feedback saved to feedback.csv")


# --------------------------------- sidebar ----------------------------------
n_ratings = len(load_feedback())
with st.sidebar:
    st.markdown("## 🧪 Prompt Lab")
    theme = st.selectbox("🎨 Theme", list(PALETTES))
    st.progress(min(n_ratings / GOAL, 1.0), text=f"🎯 Ratings goal: {n_ratings}/{GOAL}")
    st.caption("Built with 🐍 Python · 🎈 Streamlit · ✨ Gemini")
    st.info("🔐 Free-tier content may be used by Google. Please do not type personal data.")

p = PALETTES[theme]
st.markdown(CSS.replace("__BG__", p["bg"]).replace("__SIDE__", p["side"])
            .replace("__A1__", p["a1"]).replace("__A2__", p["a2"]), unsafe_allow_html=True)

# ---------------------------------- header ----------------------------------
st.markdown(f"""
<div class="hero">
  <div class="title">🧪 Prompt Lab</div>
  <div class="sub">Test prompts ✍️ · tune settings 🎛️ · learn from feedback 🔁</div>
  <span class="chip">🤖 {lu.MODEL_ID}</span>
  <span class="chip">⭐ {n_ratings} ratings</span>
  <span class="chip">🔒 key stays in .env</span>
</div>
""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(
    ["🎛️ Playground", "🐦 Tweet Classifier", "📊 Feedback Dashboard", "ℹ️ About"])

# ------------------------------ Tab 1: Playground ---------------------------
with tab1:
    left, right = st.columns([2, 1], gap="large")
    with right:
        st.markdown("##### ⚙️ Settings")
        technique = st.selectbox("🧠 Prompting technique", lu.GENERIC_TECHNIQUES)
        temperature = st.slider("🌡️ Temperature", 0.0, 2.0, 1.0, 0.1)
        top_p = st.slider("🎯 Top-P", 0.0, 1.0, 0.95, 0.05)
        use_top_k = st.checkbox("🔢 Send top-K (some models reject it)")
        top_k = st.slider("🔢 Top-K", 1, 100, 40, disabled=not use_top_k)
        max_tokens = st.slider("📏 Max output tokens", 50, 2048, 500, 50)
    with left:
        text = st.text_area("💭 Your prompt", "Explain what a neural network is.", height=160)
        if st.button("▶️ Run"):
            if not text.strip():
                st.warning("⚠️ Please type a prompt first.")
            else:
                system, prompt = lu.build_generic_prompt(technique, text.strip())
                with st.spinner("🤖 Gemini is thinking..."):
                    res = lu.ask(prompt, system=system, temperature=temperature,
                                 top_p=top_p, top_k=top_k if use_top_k else None,
                                 max_tokens=max_tokens)
                st.session_state["pg"] = {"res": res, "text": text, "tech": technique,
                                          "temp": temperature}

        if "pg" in st.session_state:
            pg = st.session_state["pg"]
            res = pg["res"]
            if res["error"]:
                st.error(f"❌ API error: {res['error']}")
            else:
                st.markdown("#### 💬 Answer")
                st.write(res["text"] or "(empty answer - try more max tokens)")
                m1, m2, m3 = st.columns(3)
                m1.metric("⏱️ Latency (s)", res["latency"])
                m2.metric("📥 Input tokens", res["in_tokens"])
                m3.metric("📤 Output tokens", res["out_tokens"])
                rating_form("pg_form", "Playground", pg["tech"], pg["text"],
                            res["text"], pg["temp"])

# --------------------------- Tab 2: Tweet Classifier ------------------------
with tab2:
    examples = {
        "✍️ Type my own": "",
        "😡 Delay complaint": "@SkyAir my flight was delayed 3 hours and nobody told us why!",
        "😊 Happy passenger": "Thank you @SkyAir for the smooth flight and the lovely crew!",
        "😐 Plain question": "What time does check-in open at terminal 2?",
        "🙃 Sarcasm": "Oh great, another cancelled flight. Best airline ever.",
    }
    c1, c2 = st.columns(2)
    choice = c1.selectbox("✨ Try an example", list(examples))
    tech = c2.selectbox("🧠 Technique", lu.TECHNIQUES, index=2)
    tweet = st.text_area("🐦 Airline tweet", examples[choice] or "@SkyAir loved the new seats!",
                         height=100, max_chars=1000)
    if st.button("🔍 Classify"):
        with st.spinner("🤖 Classifying..."):
            res = lu.classify_safe(tweet, tech, temperature=0)
        st.session_state["tw"] = {"res": res, "tweet": tweet, "tech": tech}

    if "tw" in st.session_state:
        tw = st.session_state["tw"]
        res = tw["res"]
        if res["error"]:
            st.error(f"❌ {res['error']}")
        elif res["label"] is None:
            st.warning(f"🤔 Invalid answer from model: {res['text'][:200]}")
        else:
            icon = {"positive": "😊", "negative": "😠", "neutral": "😐"}[res["label"]]
            st.markdown(f'<div class="result {res["label"]}">{icon} {res["label"].upper()}</div>',
                        unsafe_allow_html=True)
            m1, m2, m3 = st.columns(3)
            m1.metric("⏱️ Latency (s)", res["latency"])
            m2.metric("📥 Input tokens", res["in_tokens"])
            m3.metric("📤 Output tokens", res["out_tokens"])
        with st.expander("🔎 Show the prompt that was sent"):
            st.code(res.get("prompt", ""), language="text")
        if not res["error"]:
            rating_form("tw_form", "Tweet Classifier", tw["tech"], tw["tweet"],
                        str(res["label"]), 0)

# ------------------------- Tab 3: Feedback Dashboard ------------------------
with tab3:
    fb = load_feedback()
    if fb.empty:
        st.info("📭 No ratings yet. Rate something in the other tabs! ⭐")
    else:
        fb["positive"] = fb["rating"] >= 4  # 4 or 5 stars = positive 👍
        a, b, c = st.columns(3)
        a.metric("⭐ Total ratings", len(fb))
        b.metric("👍 Positive rate", f"{fb['positive'].mean() * 100:.0f}%")
        c.metric("📈 Average rating", f"{fb['rating'].mean():.2f} / 5")

        stats = fb.groupby("technique").agg(
            ratings=("rating", "count"), avg_rating=("rating", "mean"),
            positive_rate=("positive", "mean")).round(2)
        worst = stats["avg_rating"].idxmin()
        st.warning(f"📉 Lowest-rated technique: **{worst}** "
                   f"(avg {stats.loc[worst, 'avg_rating']}) - improve this prompt next! 🔁")

        g1, g2 = st.columns(2)
        with g1:
            st.markdown("**👍 Positive rate (%) by technique**")
            st.bar_chart((stats["positive_rate"] * 100).round(1), color=p["a1"])
        with g2:
            st.markdown("**⭐ Average rating by technique**")
            st.bar_chart(stats["avg_rating"], color=p["a2"])

        st.markdown("**📋 Summary table**")
        st.dataframe(stats, use_container_width=True)
        st.markdown("**🗂️ All feedback**")
        st.dataframe(fb.drop(columns="positive"), use_container_width=True)
        st.download_button("⬇️ Download feedback.csv", fb.drop(columns="positive").to_csv(index=False),
                           file_name="feedback.csv", mime="text/csv")

# ------------------------------- Tab 4: About -------------------------------
with tab4:
    st.markdown(f"""
**🧪 Prompt Lab** compares prompting techniques and sampling settings with Gemini,
and learns from user ratings (a **feedback loop** 🔁).

| 🧩 Part | 📝 Details |
|---|---|
| 🤖 Model | `{lu.MODEL_ID}` |
| 🛠️ Stack | Python, Streamlit, google-genai, python-dotenv |
| 🔁 Feedback loop | Rate ⭐ → Dashboard 📊 → find lowest technique 📉 → improve prompt ✍️ → re-test |
| 🔒 Security | API key lives only in `.env` (never shown, never committed) |
| ⚠️ Privacy | Free-tier content may be used by Google: no personal data |

Made with 💜 for Generative AI PR 1.
""")
