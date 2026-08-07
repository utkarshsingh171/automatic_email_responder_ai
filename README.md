# 📧 AI Email Responder

An AI-powered email assistant that reads Gmail emails, understands whether a reply is needed, and generates a suitable response.

## 🚀 Features

- 🔐 Gmail login using Google OAuth
- 📩 Fetches emails from Gmail
- 🔐 Guardrails
- 🤖 AI-based email classification
- ✅ Categorizes emails into:
  - `should_reply`
  - `no_reply_needed`
- ✍️ Generates an AI reply
- 👤 Human-in-the-loop approval
- 📤 Sends the reply only after approval
- ⚡ Built using LangGraph and FastAPI

## 🔄 Workflow

```text
Gmail
  ↓
Fetch Email
  ↓
Guardrails
  ↓
AI Classification
  ↓
Should Reply?
 ┌───────────────┐
 │               │
No              Yes
 ↓               ↓
Ignore      Generate Reply
                ↓
        Human Approval
          ↓          ↓
       Approve     Decline
          ↓          ↓
      Send Email   Stop

```
🛠️ Tech Stack
Python
FastAPI
LangGraph
LangChain
Guardrails
HITL
Gmail API
Google OAuth
Ollama / LLM
HTML, CSS
📸 Screenshots

## Screenshots

### 1. Localhost

The application running locally on `localhost`.

<img width="891" height="343" alt="Localhost" src="https://github.com/user-attachments/assets/d0e6e561-31ae-46d8-adec-a4c7e532a4d1" />

### 2. Gmail OAuth

Google OAuth authentication used to connect the Gmail account.

<img width="1446" height="581" alt="Gmail OAuth" src="https://github.com/user-attachments/assets/43d4dbc6-0efd-490d-bee5-19c53d2e92db" />

### 3. No Response Required

Emails that do not require a reply are automatically identified by the system.

<img width="908" height="494" alt="No Response Required" src="https://github.com/user-attachments/assets/411a5952-ee60-449f-86fd-bc406d63603a" />

### 4. Response Required

Emails that require a reply are identified and shown to the user for review.

<img width="1171" height="784" alt="Response Required" src="https://github.com/user-attachments/assets/2dc92e0a-a518-4ccb-9e91-5e836577f38c" />

### 5. AI-Generated Email Response

The AI generates a suggested response based on the received email.

<img width="1190" height="613" alt="AI Generated Email Response" src="https://github.com/user-attachments/assets/abb56050-38c2-4d28-847d-cbe1c0e98de2" />

### 6. Decline Email

The user can decline the AI-generated response. The email is not sent.

<img width="937" height="812" alt="Decline Email" src="https://github.com/user-attachments/assets/da07ae34-3811-463e-bcd8-36760ccf8496" />

### 7. Approve Email

The user can approve the AI-generated response. After approval, the email is sent through Gmail.

<img width="757" height="611" alt="Approve Email" src="https://github.com/user-attachments/assets/a8504146-ddc9-4fd6-a473-e075c2c97a71" />



> ⚠️ **Note:** Gmail OAuth is currently restricted to my email address as the only test user in Google Cloud Console. Other users cannot sign in unless their email is added as a test user.


⚙️ How to Run
1. Clone the repository
git clone https://github.com/utkarshsingh171/automatic_email_responder_ai.git
cd automatic_email_responder_ai
2. Install dependencies
pip install -r requirements.txt
3. Add environment variables

Create a .env file and add your required API keys/configuration.

4. Run the application
uvicorn main:app --reload

Open the URL shown in the terminal.

🔒 Security

Keep your API keys, OAuth credentials, and .env file private.

👨‍💻 Author
Utkarsh Singh






GitHub: https://github.com/utkarshsingh171

