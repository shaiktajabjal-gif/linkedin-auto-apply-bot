"""
LinkedIn Auto-Apply AI Assistant
Streamlit UI for profile setup, job search, and automated Easy Apply.
"""

import streamlit as st
import threading
import time
import os
from dotenv import load_dotenv
from openai import OpenAI
from linkedin_bot import LinkedInBot

load_dotenv()

# ── Page Config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LinkedIn Auto-Apply Bot",
    page_icon="🤖",
    layout="wide",
)

# ── CSS ────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { background-color: #0a0e1a; }
    [data-testid="stSidebar"] { background-color: #0d1117; border-right: 1px solid #21262d; }

    .title { font-size: 32px; font-weight: 800;
        background: linear-gradient(135deg, #0077b5, #00a0dc);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .subtitle { color: #8b949e; font-size: 14px; margin-bottom: 20px; }

    .stat-card {
        background: #161b22; border: 1px solid #21262d;
        border-radius: 12px; padding: 20px; text-align: center;
    }
    .stat-number { font-size: 36px; font-weight: 800; }
    .stat-label { color: #8b949e; font-size: 13px; margin-top: 4px; }
    .green { color: #3fb950; }
    .yellow { color: #d29922; }
    .red { color: #f85149; }
    .blue { color: #58a6ff; }

    .job-card {
        background: #161b22; border: 1px solid #21262d;
        border-radius: 10px; padding: 14px; margin: 8px 0;
        transition: border-color 0.2s;
    }
    .job-card:hover { border-color: #0077b5; }

    .log-box {
        background: #0d1117; border: 1px solid #21262d;
        border-radius: 8px; padding: 14px; height: 320px;
        overflow-y: auto; font-family: monospace; font-size: 12px; color: #c9d1d9;
    }

    .stButton > button {
        background: linear-gradient(135deg, #0077b5, #00a0dc);
        color: white; border: none; border-radius: 8px;
        font-weight: 600; font-size: 14px;
        transition: opacity 0.2s;
    }
    .stButton > button:hover { opacity: 0.85; color: white; }

    .section-header {
        color: #0077b5; font-size: 12px; font-weight: 700;
        text-transform: uppercase; letter-spacing: 1px; margin-bottom: 8px;
    }

    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea,
    .stSelectbox > div > div {
        background: #161b22 !important; color: #c9d1d9 !important;
        border: 1px solid #21262d !important; border-radius: 8px !important;
    }
    hr { border-color: #21262d; }

    .badge-applied { background: #1a3a2a; color: #3fb950; padding: 3px 10px; border-radius: 20px; font-size: 12px; }
    .badge-skipped { background: #2d2a1a; color: #d29922; padding: 3px 10px; border-radius: 20px; font-size: 12px; }
    .badge-failed  { background: #3a1a1a; color: #f85149; padding: 3px 10px; border-radius: 20px; font-size: 12px; }
</style>
""", unsafe_allow_html=True)

# ── Session State ──────────────────────────────────────────────────────────────
def init():
    defaults = {
        "profile": {},
        "profile_saved": False,
        "jobs_found": [],
        "jobs_selected": [],
        "log_lines": [],
        "running": False,
        "stats": {"applied": 0, "skipped": 0, "failed": 0},
        "ai_messages": [],
        "openai_key": os.getenv("OPENAI_API_KEY", ""),
        "linkedin_email": os.getenv("LINKEDIN_EMAIL", ""),
        "linkedin_pass": os.getenv("LINKEDIN_PASSWORD", ""),
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init()

def add_log(msg: str):
    ts = time.strftime("%H:%M:%S")
    st.session_state.log_lines.append(f"[{ts}] {msg}")
    if len(st.session_state.log_lines) > 200:
        st.session_state.log_lines = st.session_state.log_lines[-200:]

# ── AI Job Advisor ─────────────────────────────────────────────────────────────
def ai_suggest(profile: dict, question: str) -> str:
    key = st.session_state.openai_key
    if not key or key == "your_openai_api_key_here":
        return "⚠️ Add your OpenAI API key in the sidebar to get AI suggestions."
    try:
        client = OpenAI(api_key=key)
        system = f"""You are a career advisor AI. The user has this profile:
- Name: {profile.get('name','')}
- Degree: {profile.get('degree','')} in {profile.get('field','')}
- University: {profile.get('university','')}
- Skills: {profile.get('skills','')}
- Experience: {profile.get('years_experience','0')} years
- Target domain: {profile.get('domain','')}
- Location: {profile.get('city','')}

Give specific, actionable advice. Format clearly with bullet points."""

        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": question}
            ],
            max_tokens=800, temperature=0.7
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"❌ AI Error: {e}"

# ── Background Apply Thread ────────────────────────────────────────────────────
def run_apply_bot(jobs_to_apply: list, profile: dict, email: str, password: str):
    st.session_state.running = True
    st.session_state.stats = {"applied": 0, "skipped": 0, "failed": 0}
    add_log("🚀 Starting LinkedIn bot...")

    bot = LinkedInBot(email=email, password=password, profile=profile, headless=False)

    try:
        bot.start_browser()
        add_log("🌐 Browser launched.")

        if not bot.login():
            add_log("❌ Login failed. Check credentials in sidebar.")
            return

        add_log(f"✅ Logged in as {email}")

        for job in jobs_to_apply:
            add_log(f"📋 Applying: {job['title']} @ {job['company']}...")
            result = bot.apply_to_job(job)
            st.session_state.stats[result] += 1

            if result == "applied":
                add_log(f"✅ Applied: {job['title']} @ {job['company']}")
            elif result == "skipped":
                add_log(f"⏭️ Skipped: {job['title']} @ {job['company']}")
            else:
                add_log(f"❌ Failed: {job['title']} @ {job['company']}")

            time.sleep(random.uniform(3, 6))

        bot.print_summary()
        add_log(f"\n🏁 Done! Applied: {st.session_state.stats['applied']} | "
                f"Skipped: {st.session_state.stats['skipped']} | "
                f"Failed: {st.session_state.stats['failed']}")

    except Exception as e:
        add_log(f"❌ Bot error: {e}")
    finally:
        bot.quit()
        st.session_state.running = False

import random

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="title">🤖 AutoApply</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">LinkedIn Easy Apply Bot</div>', unsafe_allow_html=True)

    # Credentials
    st.markdown('<div class="section-header">🔐 Credentials</div>', unsafe_allow_html=True)
    linkedin_email = st.text_input("LinkedIn Email", value=st.session_state.linkedin_email, placeholder="your@email.com")
    linkedin_pass  = st.text_input("LinkedIn Password", value=st.session_state.linkedin_pass, type="password", placeholder="••••••••")
    openai_key     = st.text_input("OpenAI API Key (optional)", value=st.session_state.openai_key, type="password", placeholder="sk-...")

    if linkedin_email: st.session_state.linkedin_email = linkedin_email
    if linkedin_pass:  st.session_state.linkedin_pass  = linkedin_pass
    if openai_key:     st.session_state.openai_key     = openai_key

    st.markdown("---")

    # Profile
    st.markdown('<div class="section-header">👤 Your Profile</div>', unsafe_allow_html=True)
    with st.form("profile_form"):
        name       = st.text_input("Full Name", placeholder="Rahul Sharma")
        degree     = st.selectbox("Degree", ["Select...", "High School", "Diploma", "B.Tech/B.E.", "BCA", "B.Sc", "BBA", "B.Com", "BA", "M.Tech", "MCA", "M.Sc", "MBA", "PhD", "Other"])
        field      = st.text_input("Field / Major", placeholder="Computer Science")
        university = st.text_input("University", placeholder="e.g. VIT, IIT, Osmania")
        skills     = st.text_area("Skills", placeholder="Python, SQL, Machine Learning, Excel", height=70)
        years_exp  = st.selectbox("Years of Experience", ["0 (Fresher)", "1", "2", "3", "4", "5+"])
        city       = st.text_input("Current City", placeholder="Hyderabad")
        phone      = st.text_input("Phone Number", placeholder="+91 9876543210")
        exp_salary = st.text_input("Expected Salary (LPA)", placeholder="e.g. 6")
        domain     = st.selectbox("Target Domain", ["Select...", "Software/IT", "Data Science/AI", "Web Development", "Mechanical", "Civil", "Electrical", "Finance", "Marketing", "HR", "Healthcare", "Sales", "Any"])
        notice     = st.selectbox("Notice Period", ["Immediate", "15 Days", "30 Days", "60 Days", "90 Days"])

        saved = st.form_submit_button("💾 Save Profile", use_container_width=True)

    if saved:
        if not name or degree == "Select...":
            st.error("Please fill in at least Name and Degree.")
        else:
            st.session_state.profile = {
                "name": name, "degree": degree, "field": field,
                "university": university, "skills": skills,
                "years_experience": years_exp.split(" ")[0],
                "city": city, "phone": phone,
                "expected_salary": exp_salary,
                "domain": domain, "notice_period": notice,
            }
            st.session_state.profile_saved = True
            st.success(f"✅ Profile saved!")

# ── Main Area ──────────────────────────────────────────────────────────────────
st.markdown('<div class="title">💼 LinkedIn Auto-Apply Bot</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Search jobs on LinkedIn and auto-apply with one click based on your education & skills.</div>', unsafe_allow_html=True)

# Stats row
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-number blue">{len(st.session_state.jobs_found)}</div>
        <div class="stat-label">Jobs Found</div></div>""", unsafe_allow_html=True)
with col2:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-number green">{st.session_state.stats['applied']}</div>
        <div class="stat-label">Applied</div></div>""", unsafe_allow_html=True)
with col3:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-number yellow">{st.session_state.stats['skipped']}</div>
        <div class="stat-label">Skipped</div></div>""", unsafe_allow_html=True)
with col4:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-number red">{st.session_state.stats['failed']}</div>
        <div class="stat-label">Failed</div></div>""", unsafe_allow_html=True)

st.markdown("---")

# Two column layout
left, right = st.columns([1.2, 1])

# ── LEFT: Job Search + Apply ───────────────────────────────────────────────────
with left:
    st.markdown("### 🔍 Search & Apply Jobs")

    if not st.session_state.profile_saved:
        st.warning("⚠️ Please fill in your profile in the sidebar first.")
    else:
        p = st.session_state.profile

        # Auto-generate job titles from profile
        domain_jobs = {
            "Software/IT":      ["Software Engineer", "Backend Developer", "Full Stack Developer", "Java Developer", "Python Developer"],
            "Data Science/AI":  ["Data Analyst", "Data Scientist", "Machine Learning Engineer", "Business Analyst", "AI Engineer"],
            "Web Development":  ["Frontend Developer", "React Developer", "Web Developer", "UI Developer", "Angular Developer"],
            "Finance":          ["Financial Analyst", "Accountant", "Investment Analyst", "Credit Analyst", "Finance Executive"],
            "Marketing":        ["Digital Marketing Executive", "SEO Analyst", "Content Writer", "Social Media Manager", "Marketing Analyst"],
            "HR":               ["HR Executive", "Recruiter", "HR Manager", "Talent Acquisition", "HR Generalist"],
            "Healthcare":       ["Medical Officer", "Clinical Research Associate", "Pharmacist", "Healthcare Analyst", "Nurse"],
            "Sales":            ["Sales Executive", "Business Development Executive", "Inside Sales", "Account Manager", "Sales Manager"],
            "Mechanical":       ["Mechanical Engineer", "Design Engineer", "Production Engineer", "Quality Engineer", "CAD Engineer"],
            "Civil":            ["Civil Engineer", "Site Engineer", "Structural Engineer", "Project Engineer", "AutoCAD Engineer"],
            "Electrical":       ["Electrical Engineer", "Power Systems Engineer", "Instrumentation Engineer", "PLC Engineer", "EV Engineer"],
        }

        suggested = domain_jobs.get(p.get("domain", "Any"), ["Software Engineer", "Data Analyst", "Business Analyst"])

        search_col1, search_col2 = st.columns(2)
        with search_col1:
            job_title = st.selectbox("Job Title", suggested + ["Custom..."], key="job_title_select")
            if job_title == "Custom...":
                job_title = st.text_input("Enter custom job title", placeholder="e.g. Python Developer")
        with search_col2:
            location = st.text_input("Location", value=p.get("city", "India"), placeholder="Hyderabad, India")

        easy_only = st.checkbox("Easy Apply only (recommended)", value=True)
        max_apply = st.slider("Max jobs to apply", min_value=1, max_value=20, value=5)

        search_btn = st.button("🔍 Search Jobs on LinkedIn", use_container_width=True)

        if search_btn:
            if not st.session_state.linkedin_email or not st.session_state.linkedin_pass:
                st.error("❌ Enter LinkedIn credentials in the sidebar.")
            else:
                with st.spinner(f"Searching '{job_title}' jobs in '{location}'..."):
                    bot = LinkedInBot(
                        email=st.session_state.linkedin_email,
                        password=st.session_state.linkedin_pass,
                        profile=st.session_state.profile
                    )
                    bot.start_browser()
                    if bot.login():
                        jobs = bot.search_jobs(job_title, location, easy_apply_only=easy_only)
                        st.session_state.jobs_found = jobs[:max_apply]
                        bot.quit()
                        st.success(f"Found {len(st.session_state.jobs_found)} jobs!")
                    else:
                        st.error("❌ Login failed. Check credentials.")
                        bot.quit()

        # Show found jobs with checkboxes
        if st.session_state.jobs_found:
            st.markdown(f"**{len(st.session_state.jobs_found)} jobs found — select which to apply:**")
            selected = []
            for i, job in enumerate(st.session_state.jobs_found):
                checked = st.checkbox(
                    f"**{job['title']}** at **{job['company']}** — {job['location']}",
                    value=True, key=f"job_{i}"
                )
                if checked:
                    selected.append(job)
            st.session_state.jobs_selected = selected

            st.markdown(f"*{len(selected)} jobs selected*")

            apply_btn = st.button(
                f"🚀 Auto-Apply to {len(selected)} Selected Jobs",
                use_container_width=True,
                disabled=st.session_state.running or len(selected) == 0
            )

            if apply_btn and selected:
                if not st.session_state.linkedin_email or not st.session_state.linkedin_pass:
                    st.error("❌ Enter LinkedIn credentials in the sidebar.")
                else:
                    add_log(f"Starting auto-apply for {len(selected)} jobs...")
                    t = threading.Thread(
                        target=run_apply_bot,
                        args=(selected, st.session_state.profile,
                              st.session_state.linkedin_email,
                              st.session_state.linkedin_pass),
                        daemon=True
                    )
                    t.start()
                    st.info("🤖 Bot is running! Watch the live log on the right →")
                    st.rerun()

# ── RIGHT: Live Log + AI Advisor ──────────────────────────────────────────────
with right:
    # Live log
    st.markdown("### 📡 Live Application Log")
    status = "🟢 Running..." if st.session_state.running else "⚪ Idle"
    st.markdown(f"**Status:** {status}")

    log_content = "\n".join(st.session_state.log_lines[-50:]) if st.session_state.log_lines else "Waiting for bot to start..."
    st.markdown(f'<div class="log-box"><pre>{log_content}</pre></div>', unsafe_allow_html=True)

    if st.session_state.running:
        if st.button("🔄 Refresh Log", use_container_width=True):
            st.rerun()

    if st.button("🗑️ Clear Log", use_container_width=True):
        st.session_state.log_lines = []
        st.rerun()

    st.markdown("---")

    # AI Career Advisor
    st.markdown("### 🤖 AI Career Advisor")
    if not st.session_state.profile_saved:
        st.info("Save your profile to get AI career advice.")
    else:
        quick_q = st.selectbox("Quick question", [
            "What jobs best match my profile?",
            "How can I improve my resume for these roles?",
            "What skills should I learn to get hired faster?",
            "Write a cover letter for my target role.",
            "What salary should I expect?",
            "Custom question...",
        ])

        if quick_q == "Custom question...":
            question = st.text_input("Your question", placeholder="Ask anything about your job search...")
        else:
            question = quick_q

        if st.button("💬 Ask AI Advisor", use_container_width=True):
            with st.spinner("AI thinking..."):
                answer = ai_suggest(st.session_state.profile, question)
            st.markdown(f"""
<div style="background:#161b22; border:1px solid #21262d; border-radius:10px; padding:14px; margin-top:10px; color:#c9d1d9; font-size:14px; line-height:1.6;">
{answer}
</div>""", unsafe_allow_html=True)

st.markdown("---")
st.markdown("""
<div style="text-align:center; color:#484f58; font-size:12px;">
⚠️ This bot applies only to LinkedIn <b>Easy Apply</b> jobs. Use responsibly — excessive automation may trigger LinkedIn's anti-bot detection.
Your credentials are stored locally only and never sent anywhere.
</div>
""", unsafe_allow_html=True)
