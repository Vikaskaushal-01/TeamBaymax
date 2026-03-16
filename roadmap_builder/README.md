# 🗺️ DevMap — AI-Powered Learning Platform

> **Learn Smarter. Master Faster.**

DevMap is an AI-powered learning platform that generates personalized roadmaps, detects knowledge gaps through adaptive quizzes, and provides an NLP-powered tutor — helping engineering students master any topic efficiently.

---

## 🚀 Features

| Feature | Description |
|---------|-------------|
| 🗺️ **Smart Roadmaps** | AI-generated, timeline-based learning paths with curated YouTube & web resources |
| 🎯 **Knowledge Gap Detection** | Adaptive quizzes that analyze mistakes to identify weak subtopics |
| 🤖 **NLP Chatbot** | Context-aware AI tutor that remembers conversations and adapts to your gaps |
| 📄 **Document Intelligence** | Upload PDFs/DOCX → get instant summaries, notes, and auto-generated quizzes |
| 📊 **Analytics Dashboard** | Track quiz scores, study streaks, and weak topics with interactive charts |
| 💾 **Persistent Memory** | All data saved across sessions via `memory.json` |

---

## 🛠 Tech Stack

- **Frontend:** Streamlit (Python)
- **AI/LLM:** Groq API + Llama 3.3 70B Versatile
- **Data Viz:** Plotly
- **Persistence:** JSON-based file storage
- **Deployment:** Streamlit Cloud / Heroku / Railway

---

## 📦 Project Structure

```
DevMap/
├── .streamlit/
│   ├── config.toml          # Theme & server config
│   └── secrets.toml         # API keys (for Streamlit Cloud)
├── app.py                   # Main application
├── memory_store.py          # Persistence module
├── memory.json              # Dynamic data store
├── requirements.txt         # Python dependencies
├── .env                     # Local API keys
├── .gitignore               # Git ignore rules
├── Procfile                 # Heroku deployment
├── runtime.txt              # Python version
└── README.md                # This file
```

---

## ⚡ Quick Start (Local)

```bash
# 1. Clone the repo
git clone https://github.com/yourusername/devmap.git
cd devmap

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure API key
# Edit .env file and add your Groq API key:
# GROQ_API_KEY=gsk_your_key_here

# 5. Run the app
streamlit run app.py
```

---

## ☁️ Deploy to Streamlit Cloud

1. Push your code to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your GitHub repo
4. Set **Main file path** to `app.py`
5. Add your `GROQ_API_KEY` in **Secrets** (Settings → Secrets):
   ```toml
   [general]
   GROQ_API_KEY = "gsk_your_key_here"
   GROQ_MODEL_NAME = "llama-3.3-70b-versatile"
   ```
6. Click **Deploy**

---

## 🚂 Deploy to Railway

1. Push code to GitHub
2. Go to [railway.app](https://railway.app)
3. New Project → Deploy from GitHub
4. Add environment variable: `GROQ_API_KEY`
5. Railway auto-detects the `Procfile`

---

## 🔑 Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GROQ_API_KEY` | Your Groq API key | ✅ Yes |
| `GROQ_MODEL_NAME` | LLM model name | Optional (defaults to `llama-3.3-70b-versatile`) |

---

## 📸 Screenshots

*Coming soon*

---

## 📄 License

MIT License — free to use, modify, and distribute.

---

Built with ❤️ using Streamlit + Groq AI
