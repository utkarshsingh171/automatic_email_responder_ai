# 📧 Automatic Email Responder AI

An AI-powered email assistant that automatically reads your latest Gmail email, determines whether a response is required, and generates a professional draft reply using a Large Language Model (LLM).

Built using **LangGraph**, **LangChain**, **FastAPI**, **Google Gmail API**, and **Ollama (Llama 3.2)**.

---

## 🚀 Features

- 🔐 Google OAuth 2.0 authentication
- 📥 Fetches the latest Gmail message
- 🤖 AI classifies emails into:
  - `Should Reply`
  - `No Reply Needed`
- ✍️ Generates professional email replies
- 🧠 Uses structured LLM output for reliable classification
- ⚡ LangGraph workflow for decision making
- 🌐 FastAPI web interface

---

## 🏗️ Architecture

```text
Google Login
      │
      ▼
 Gmail API
      │
      ▼
 Read Latest Email
      │
      ▼
 LangGraph Workflow
      │
      ├──────────────┐
      ▼              ▼
Should Reply?     No Reply Needed
      │
      ▼
Generate AI Reply
      │
      ▼
 Display Response
```

---

## 🛠 Tech Stack

- Python
- LangGraph
- LangChain
- FastAPI
- Ollama
- Llama 3.2
- Gmail API
- Google OAuth
- Pydantic
- Authlib

---

## 📂 Project Structure

```
.
├── main.py                     # FastAPI application
├── email_ai_agent_latest.py    # LangGraph workflow
├── requirements.txt
└── README.md
```

---

## ⚙️ Installation

```bash
git clone https://github.com/yourusername/automatic_email_responder_ai.git

cd automatic_email_responder_ai

pip install -r requirements.txt
```

Install Ollama

```bash
ollama pull llama3.2:3b
```

Create a `.env` file

```env
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
REDIRECT_URI=
SECRET_KEY=
```

Run

```bash
uvicorn main:app --reload
```

---

## 🧠 Workflow

1. User logs in with Google.
2. Gmail API fetches the latest email.
3. LangGraph classifies the email.
4. If a reply is required:
   - AI generates a professional response.
5. Otherwise:
   - Email is marked as "No Reply Needed."

---

## 📸 Sample Output

```text
Subject:
Interview Invitation

Category:
Should Reply

Generated Reply:

Dear Hiring Team,

Thank you for reaching out regarding the interview opportunity...
```

---

## 🔮 Future Improvements

- Reply directly from the application
- Multiple email support
- Email prioritization
- RAG-based personalized replies
- Calendar integration
- Meeting scheduling
- Human approval before sending
- Multi-account support

---

## 📚 Skills Demonstrated

- AI Agents
- LangGraph Workflows
- LLM Integration
- Structured Output
- Prompt Engineering
- Gmail API
- OAuth Authentication
- FastAPI Development
- Workflow Automation

---

## ⭐ If you found this project useful, consider giving it a star!
