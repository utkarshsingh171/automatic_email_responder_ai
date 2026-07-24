from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from starlette.middleware.sessions import SessionMiddleware

from authlib.integrations.starlette_client import OAuth
from dotenv import load_dotenv

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from email_ai_agent_latest import workflow

import base64
import os

load_dotenv()

app = FastAPI()

# ---------------------------------------------------

app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SECRET_KEY"),
    same_site="lax",
    https_only=False,
)

# ---------------------------------------------------

oauth = OAuth()

oauth.register(
    name="google",
    client_id=os.getenv("GOOGLE_CLIENT_ID"),
    client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={
        "scope": (
            "openid "
            "email "
            "profile "
            "https://www.googleapis.com/auth/gmail.readonly"
        )
    },
)

# ---------------------------------------------------

def extract_email_body(message):

    payload = message["payload"]

    if "parts" in payload:

        for part in payload["parts"]:

            if part["mimeType"] == "text/plain":

                data = part["body"].get("data")

                if data:

                    return base64.urlsafe_b64decode(
                        data
                    ).decode()

    else:

        data = payload["body"].get("data")

        if data:

            return base64.urlsafe_b64decode(
                data
            ).decode()

    return ""

# ---------------------------------------------------

@app.get("/")
async def home():

    return HTMLResponse("""

    <h2>InboxAI MVP</h2>

    <a href="/login">

    <button>

    Login with Google

    </button>

    </a>

    """)

# ---------------------------------------------------

@app.get("/login")
async def login(request: Request):

    return await oauth.google.authorize_redirect(

        request,

        os.getenv("REDIRECT_URI"),

        prompt="consent select_account",

        access_type="offline",

        include_granted_scopes="true"

    )

# ---------------------------------------------------

@app.get("/auth/google/callback")
async def auth(request: Request):

    token = await oauth.google.authorize_access_token(request)

    user = token["userinfo"]

    creds = Credentials(

        token=token["access_token"]

    )

    gmail = build(

        "gmail",

        "v1",

        credentials=creds

    )

    results = gmail.users().messages().list(

        userId="me",

        maxResults=1

    ).execute()

    messages = results.get("messages", [])

    if not messages:

        return {

            "success": False,

            "message": "Inbox Empty"

        }

    latest = messages[0]

    message = gmail.users().messages().get(

        userId="me",

        id=latest["id"],

        format="full"

    ).execute()

    headers = message["payload"].get("headers", [])

    subject = ""

    sender = ""

    for h in headers:

        if h["name"] == "Subject":

            subject = h["value"]

        elif h["name"] == "From":

            sender = h["value"]

    body = extract_email_body(message)

    graph_state = {

        "email_id": latest["id"],

        "thread_id": latest["threadId"],

        "sender": sender,

        "subject": subject,

        "review": body

    }

    result = workflow.invoke(graph_state)

    return {

        "user": user,

        "email": {

            "subject": subject,

            "sender": sender,

            "body": body

        },

        "category": result["category"],

        "generated_reply": result.get("generated_reply", "")

    }