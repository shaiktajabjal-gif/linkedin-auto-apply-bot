# 🤖 LinkedIn Auto-Apply Bot

An AI-powered bot that automatically searches and applies to LinkedIn **Easy Apply** jobs based on your education and skills.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🔍 Smart Job Search | Searches LinkedIn for jobs matching your degree & domain |
| ✅ Auto-Apply | Automatically fills forms and submits Easy Apply applications |
| 📋 Job Selection | Review found jobs and pick which ones to apply to |
| 📡 Live Log | Real-time log of every application attempt |
| 🤖 AI Advisor | GPT-powered career advice based on your profile |
| 📊 Stats Dashboard | Track applied / skipped / failed counts |

---

## 🚀 Setup

### 1. Add credentials to `.env`
```
LINKEDIN_EMAIL=your_linkedin_email@gmail.com
LINKEDIN_PASSWORD=your_linkedin_password
OPENAI_API_KEY=sk-your-key-here   # optional, for AI advice
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the app
```bash
streamlit run app.py
```

---

## 📖 How to Use

1. **Fill your profile** in the sidebar (degree, skills, city, phone)
2. Enter your **LinkedIn email & password**
3. Select a **job title** and **location**
4. Click **Search Jobs** — the bot opens Chrome and searches LinkedIn
5. **Check/uncheck** jobs you want to apply to
6. Click **Auto-Apply** — the bot fills forms and submits applications
7. Watch the **Live Log** for real-time updates

---

## ⚠️ Important Notes

- Works only with **Easy Apply** jobs (the LinkedIn blue button)
- If LinkedIn shows a **security/captcha** check, solve it manually — the bot will wait
- Chrome must be installed on your machine
- Do not apply to too many jobs too fast — LinkedIn may temporarily restrict your account
- Your credentials never leave your machine

---

## 📁 Project Structure

```
LinkedIn_AutoApply/
├── app.py            ← Streamlit UI
├── linkedin_bot.py   ← Selenium automation engine
├── .env              ← Your credentials (never commit this)
├── requirements.txt  ← Dependencies
├── apply_log.txt     ← Auto-generated log of all applications
└── README.md
```
