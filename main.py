from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from starlette.middleware.sessions import SessionMiddleware

from authlib.integrations.starlette_client import OAuth
from dotenv import load_dotenv
from email.mime.text import MIMEText
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from bs4 import BeautifulSoup

from langgraph.types import Command

from email_prac import workflow

import base64
import os
import uuid
import html


# =========================================================
# ENVIRONMENT
# =========================================================

load_dotenv()


# =========================================================
# FASTAPI
# =========================================================

app = FastAPI()


app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv(
        "SECRET_KEY",
        "dev-secret-key"
    )
)


# =========================================================
# GOOGLE OAUTH
# =========================================================

oauth = OAuth()


oauth.register(
    name="google",

    client_id=os.getenv(
        "GOOGLE_CLIENT_ID"
    ),

    client_secret=os.getenv(
        "GOOGLE_CLIENT_SECRET"
    ),

    server_metadata_url=(
        "https://accounts.google.com/"
        ".well-known/openid-configuration"
    ),

    client_kwargs={
    "scope": (
        "openid email profile "
        "https://www.googleapis.com/auth/gmail.readonly "
        "https://www.googleapis.com/auth/gmail.send"
    )
}
)


# =========================================================
# BASE64 DECODER
# =========================================================

def decode_gmail_data(data):

    if not data:
        return ""

    try:

        return base64.urlsafe_b64decode(
            data + "=" * (-len(data) % 4)
        ).decode(
            "utf-8",
            errors="ignore"
        )

    except Exception:

        return ""


# =========================================================
# EMAIL BODY EXTRACTION
# =========================================================

def extract_email_body(message):

    payload = message.get(
        "payload",
        {}
    )


    # -----------------------------------------------------
    # Recursive MIME parser
    # -----------------------------------------------------

    def find_parts(part):

        mime_type = part.get(
            "mimeType",
            ""
        )

        body_data = (
            part.get("body", {})
            .get("data")
        )


        # Plain text
        if (
            mime_type == "text/plain"
            and body_data
        ):

            return (
                decode_gmail_data(
                    body_data
                ),
                "text/plain"
            )


        # HTML
        if (
            mime_type == "text/html"
            and body_data
        ):

            return (
                decode_gmail_data(
                    body_data
                ),
                "text/html"
            )


        # Nested MIME parts
        for child in part.get(
            "parts",
            []
        ):

            result = find_parts(
                child
            )

            if result[0]:
                return result


        return "", ""


    body, mime_type = find_parts(
        payload
    )


    if not body:
        return ""


    # -----------------------------------------------------
    # Convert HTML → plain text
    # -----------------------------------------------------

    if mime_type == "text/html":

        soup = BeautifulSoup(
            body,
            "html.parser"
        )

        # Remove things that are useless
        # to the LLM
        for tag in soup(
            [
                "script",
                "style",
                "head",
                "noscript"
            ]
        ):

            tag.decompose()


        body = soup.get_text(
            separator="\n",
            strip=True
        )


    # -----------------------------------------------------
    # Safety cleanup
    # -----------------------------------------------------

    body = html.unescape(
        body
    )

    body = body.replace(
        "\r",
        ""
    )

    body = "\n".join(
        line.strip()
        for line in body.splitlines()
        if line.strip()
    )


    return body.strip()


# =========================================================
# HOME
# =========================================================

@app.get(
    "/",
    response_class=HTMLResponse
)
async def home():

    return """
    <!DOCTYPE html>

    <html>

    <head>

        <title>AI Email Assistant</title>

        <style>

            body {
                font-family: Arial, sans-serif;
                background: #f5f7fb;
                margin: 0;
                padding: 60px 20px;
            }

            .container {
                max-width: 800px;
                margin: auto;
            }

            .card {
                background: white;
                padding: 40px;
                border-radius: 16px;
                box-shadow: 0 5px 25px rgba(0,0,0,0.08);
                text-align: center;
            }

            h1 {
                margin-bottom: 10px;
            }

            .subtitle {
                color: #666;
                line-height: 1.6;
            }

            .login-btn {
                display: inline-block;
                margin-top: 25px;
                padding: 13px 25px;
                background: #2563eb;
                color: white;
                text-decoration: none;
                border-radius: 8px;
                font-weight: bold;
            }

        </style>

    </head>


    <body>

        <div class="container">

            <div class="card">

                <h1>
                    AI Email Assistant
                </h1>

                <p class="subtitle">
                    AI-powered email classification,
                    reply generation and human approval.
                </p>

                <a
                    class="login-btn"
                    href="/login"
                >
                    Login with Google
                </a>

            </div>

        </div>

    </body>

    </html>
    """


# =========================================================
# LOGIN
# =========================================================

@app.get("/login")
async def login(
    request: Request
):

    return await oauth.google.authorize_redirect(

        request,

        os.getenv(
            "REDIRECT_URI"
        ),

        prompt="consent select_account",

        access_type="offline"
    )


# =========================================================
# GOOGLE CALLBACK
# =========================================================

@app.get(
    "/auth/google/callback"
)
async def google_callback(
    request: Request
):

    # -----------------------------------------------------
    # Get OAuth token
    # -----------------------------------------------------

    token = await oauth.google.authorize_access_token(
        request
    )
    request.session["access_token"] = token["access_token"]

    # -----------------------------------------------------
    # Gmail credentials
    # -----------------------------------------------------

    creds = Credentials(
        token=token["access_token"]
    )


    gmail = build(
        "gmail",
        "v1",
        credentials=creds
    )


    # -----------------------------------------------------
    # GET LATEST EMAIL
    # -----------------------------------------------------

    result = (
        gmail.users()
        .messages()
        .list(
            userId="me",
            maxResults=1
        )
        .execute()
    )


    messages = result.get(
        "messages",
        []
    )


    if not messages:

        return HTMLResponse(
            "<h2>No emails found.</h2>"
        )


    latest = messages[0]


    # -----------------------------------------------------
    # GET COMPLETE EMAIL
    # -----------------------------------------------------

    message = (
        gmail.users()
        .messages()
        .get(
            userId="me",
            id=latest["id"],
            format="full"
        )
        .execute()
    )


    # -----------------------------------------------------
    # HEADERS
    # -----------------------------------------------------

    headers = message.get(
        "payload",
        {}
    ).get(
        "headers",
        []
    )


    sender = ""
    subject = ""


    for header in headers:

        name = header.get(
            "name",
            ""
        ).lower()

        value = header.get(
            "value",
            ""
        )


        if name == "from":

            sender = value


        elif name == "subject":

            subject = value


    # -----------------------------------------------------
    # BODY
    # -----------------------------------------------------

    body = extract_email_body(
        message
    )


    # -----------------------------------------------------
    # LANGGRAPH THREAD
    # -----------------------------------------------------

    graph_thread_id = str(
        uuid.uuid4()
    )


    config = {
        "configurable": {
            "thread_id": graph_thread_id
        }
    }


    # -----------------------------------------------------
    # GRAPH STATE
    # -----------------------------------------------------

    state = {

        "email_id":
            latest["id"],

        "thread_id":
            latest.get(
                "threadId",
                latest["id"]
            ),

        "sender":
            sender,

        "subject":
            subject,

        "review":
            body,

        "category":
            "no_reply_needed",

        "reply_needed":
            False,

        "generated_reply":
            "",

        "message":
            "",

        "human_approved":
            False
    }


    # -----------------------------------------------------
    # RUN GRAPH
    # -----------------------------------------------------

    result = workflow.invoke(
        state,
        config=config
    )


    # -----------------------------------------------------
    # HITL INTERRUPTED
    # -----------------------------------------------------

    if "__interrupt__" in result:

        # Get latest state from checkpoint
        snapshot = workflow.get_state(
            config
        )

        saved_state = snapshot.values


        reply = saved_state.get(
            "generated_reply",
            result.get(
                "generated_reply",
                ""
            )
        )


        return HTMLResponse(
            hitl_page(
                thread_id=graph_thread_id,
                sender=sender,
                subject=subject,
                email_body=body,
                reply=reply
            )
        )


    # -----------------------------------------------------
    # NORMAL RESULT
    # -----------------------------------------------------

    return HTMLResponse(

        result_page(

            subject=subject,

            sender=sender,

            category=result.get(
                "category",
                ""
            ),

            reply=result.get(
                "generated_reply",
                ""
            ),

            message=result.get(
                "message",
                ""
            )
        )
    )


# =========================================================
# HITL APPROVE
# =========================================================

@app.post("/approve/{thread_id}")
async def approve(thread_id: str, request: Request):

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    # Resume LangGraph
    result = workflow.invoke(
        Command(
            resume={"approved": True}
        ),
        config=config
    )

    # Get data from graph
    state = workflow.get_state(config).values

    reply = state.get("generated_reply", "")
    sender = state.get("sender", "")
    subject = state.get("subject", "")

    # Gmail credentials
    creds = Credentials(
        token=request.session["access_token"]
    )

    gmail = build(
        "gmail",
        "v1",
        credentials=creds
    )

    # Create email
    email = MIMEText(reply)
    email["to"] = sender
    email["subject"] = (
        subject if subject.lower().startswith("re:")
        else "Re: " + subject
    )

    # Encode email
    raw = base64.urlsafe_b64encode(
        email.as_bytes()
    ).decode()

    # Send email
    gmail.users().messages().send(
        userId="me",
        body={"raw": raw}
    ).execute()

    return HTMLResponse("""
        <html>
        <body style="
            font-family: Arial;
            text-align: center;
            padding: 80px;
        ">
            <h1>✓ Reply Sent</h1>

            <p>
                Your approved AI reply has been sent successfully.
            </p>

            <a href="/">
                Back to Home
            </a>
        </body>
        </html>
    """)

# =========================================================
# HITL REJECT
# =========================================================

@app.post(
    "/reject/{thread_id}"
)
async def reject(
    thread_id: str
):

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }


    result = workflow.invoke(

        Command(
            resume={
                "approved": False
            }
        ),

        config=config
    )


    snapshot = workflow.get_state(
        config
    )

    state = snapshot.values


    return HTMLResponse(

        approval_result_page(

            approved=False,

            subject=state.get(
                "subject",
                ""
            ),

            reply=state.get(
                "generated_reply",
                ""
            )
        )
    )


# =========================================================
# HITL PAGE
# =========================================================

def hitl_page(
    thread_id,
    sender,
    subject,
    email_body,
    reply
):

    return f"""

    <!DOCTYPE html>

    <html>

    <head>

        <title>Human Review</title>

        <style>

            body {{
                font-family: Arial, sans-serif;
                background: #f5f7fb;
                margin: 0;
                padding: 40px 20px;
            }}

            .container {{
                max-width: 850px;
                margin: auto;
            }}

            .card {{
                background: white;
                padding: 25px;
                border-radius: 14px;
                margin-bottom: 20px;
                box-shadow: 0 5px 20px rgba(0,0,0,0.08);
            }}

            h1 {{
                margin-top: 0;
            }}

            .warning {{
                background: #fff7ed;
                color: #9a3412;
                padding: 15px;
                border-radius: 8px;
                margin-top: 15px;
            }}

            .label {{
                font-weight: bold;
                margin-bottom: 8px;
                color: #444;
            }}

            .email {{
                white-space: pre-wrap;
                background: #f8fafc;
                padding: 15px;
                border-radius: 8px;
                line-height: 1.5;
                max-height: 400px;
                overflow-y: auto;
            }}

            .reply {{
                white-space: pre-wrap;
                background: #eff6ff;
                padding: 18px;
                border-radius: 8px;
                line-height: 1.6;
            }}

            .buttons {{
                display: flex;
                gap: 15px;
                margin-top: 25px;
            }}

            button {{
                border: none;
                padding: 13px 28px;
                border-radius: 8px;
                font-size: 16px;
                cursor: pointer;
                font-weight: bold;
            }}

            .approve {{
                background: #16a34a;
                color: white;
            }}

            .reject {{
                background: #dc2626;
                color: white;
            }}

        </style>

    </head>


    <body>

        <div class="container">


            <div class="card">

                <h1>
                    Human Review Required
                </h1>

                <p>
                    The AI has generated a reply.
                    Please review it before approving.
                </p>

                <div class="warning">

                    The workflow is paused until
                    you choose Approve or Decline.

                </div>

            </div>


            <div class="card">

                <div class="label">
                    From
                </div>

                <p>
                    {html.escape(sender)}
                </p>


                <div class="label">
                    Subject
                </div>

                <p>
                    {html.escape(subject)}
                </p>

            </div>


            <div class="card">

                <div class="label">
                    Original Email
                </div>

                <div class="email">
                    {html.escape(email_body)}
                </div>

            </div>


            <div class="card">

                <div class="label">
                    AI Generated Reply
                </div>

                <div class="reply">
                    {html.escape(reply)}
                </div>


                <div class="buttons">


                    <form
                        method="post"
                        action="/approve/{thread_id}"
                    >

                        <button
                            class="approve"
                            type="submit"
                        >
                            ✓ Approve
                        </button>

                    </form>


                    <form
                        method="post"
                        action="/reject/{thread_id}"
                    >

                        <button
                            class="reject"
                            type="submit"
                        >
                            ✕ Decline
                        </button>

                    </form>


                </div>

            </div>

        </div>

    </body>

    </html>

    """


# =========================================================
# RESULT PAGE
# =========================================================

def result_page(
    subject,
    sender,
    category,
    reply,
    message
):

    content = reply or message

    return f"""

    <!DOCTYPE html>

    <html>

    <head>

        <title>Email Result</title>

        <style>

            body {{
                font-family: Arial, sans-serif;
                background: #f5f7fb;
                padding: 40px 20px;
            }}

            .container {{
                max-width: 800px;
                margin: auto;
            }}

            .card {{
                background: white;
                padding: 30px;
                border-radius: 14px;
                box-shadow: 0 5px 20px rgba(0,0,0,0.08);
            }}

            .reply {{
                white-space: pre-wrap;
                background: #f8fafc;
                padding: 18px;
                border-radius: 8px;
                margin-top: 20px;
                line-height: 1.6;
            }}

        </style>

    </head>


    <body>

        <div class="container">

            <div class="card">

                <h1>
                    Email Result
                </h1>

                <p>
                    <b>From:</b>
                    {html.escape(sender)}
                </p>

                <p>
                    <b>Subject:</b>
                    {html.escape(subject)}
                </p>

                <p>
                    <b>Category:</b>
                    {html.escape(category)}
                </p>

                <div class="reply">
                    {html.escape(content)}
                </div>

            </div>

        </div>

    </body>

    </html>

    """


# =========================================================
# APPROVAL RESULT PAGE
# =========================================================

def approval_result_page(
    approved,
    subject,
    reply
):

    if approved:

        title = "Reply Approved"

        message = (
            "Human approval received."
        )

        status = "✓ Approved"

    else:

        title = "Reply Declined"

        message = (
            "The AI generated reply was rejected."
        )

        status = "✕ Declined"


    return f"""

    <!DOCTYPE html>

    <html>

    <head>

        <title>{title}</title>

        <style>

            body {{
                font-family: Arial, sans-serif;
                background: #f5f7fb;
                padding: 60px 20px;
            }}

            .container {{
                max-width: 700px;
                margin: auto;
            }}

            .card {{
                background: white;
                padding: 35px;
                border-radius: 14px;
                box-shadow: 0 5px 20px rgba(0,0,0,0.08);
            }}

            .status {{
                font-size: 24px;
                font-weight: bold;
                margin-bottom: 20px;
            }}

            .reply {{
                white-space: pre-wrap;
                background: #f8fafc;
                padding: 18px;
                border-radius: 8px;
                margin-top: 20px;
            }}

            .home {{
                display: inline-block;
                margin-top: 25px;
                padding: 12px 20px;
                background: #2563eb;
                color: white;
                text-decoration: none;
                border-radius: 8px;
            }}

        </style>

    </head>


    <body>

        <div class="container">

            <div class="card">

                <h1>
                    {title}
                </h1>

                <div class="status">
                    {status}
                </div>

                <p>
                    {message}
                </p>

                <p>
                    <b>Subject:</b>
                    {html.escape(subject)}
                </p>


                <div class="reply">

                    {html.escape(reply)}

                </div>


                <a
                    class="home"
                    href="/"
                >
                    Back to Home
                </a>

            </div>

        </div>

    </body>

    </html>

    """