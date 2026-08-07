from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from langchain_ollama import ChatOllama
from langchain_groq import ChatGroq
from typing import TypedDict, Literal
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()


from guardrails import (
    before_llm,
    human_approval,
    route_after_human
)


# =========================================================
# LLM
# =========================================================

llm = ChatGroq(
    model="llama-3.3-70b-versatile"
)


# =========================================================
# STRUCTURED OUTPUT
# =========================================================

class EmailCategory(BaseModel):

    category: Literal[
        "should_reply",
        "no_reply_needed"
    ] = Field(
        description="Whether the email genuinely requires a personal reply."
    )


classifier = llm.with_structured_output(EmailCategory)


# =========================================================
# GRAPH STATE
# =========================================================

class EmailState(TypedDict):

    email_id: str
    thread_id: str

    sender: str
    subject: str

    # Sanitized email
    review: str

    category: Literal[
        "should_reply",
        "no_reply_needed"
    ]

    reply_needed: bool

    generated_reply: str

    message: str

    human_approved: bool


# =========================================================
# CLASSIFY EMAIL
# =========================================================

def classify_email(state: EmailState):

    safe_email = before_llm(
        state["review"]
    )

    prompt = f"""
You are an email classification system.

Your job is ONLY to decide whether this email needs a personal reply.

Return ONLY one category:

should_reply
OR
no_reply_needed


IMPORTANT RULES:

Choose "no_reply_needed" for:

- Job alerts
- Indeed job alerts
- LinkedIn job alerts
- Internship alerts
- Recruitment newsletters
- Job recommendations
- Promotional emails
- Marketing emails
- Advertisements
- Newsletters
- OTP emails
- Verification emails
- Receipts
- Order confirmations
- Shipping notifications
- Automated notifications
- System notifications
- Subscription emails
- Unsubscribe emails
- Emails containing many unrelated job listings
- Emails that are clearly automated bulk messages


Choose "should_reply" ONLY when the sender appears to be
personally communicating with the user and expects a response.

Examples:

- A recruiter personally contacting the user
- A company asking a question
- A client asking for information
- A professor asking something
- A meeting request requiring a response
- A person requesting an action
- A personal/business conversation


VERY IMPORTANT:

An email containing job listings does NOT mean the user should reply.

If the email is an automated job alert containing multiple jobs,
classify it as:

no_reply_needed


Subject:
{state["subject"]}

Sender:
{state["sender"]}

Email:
{safe_email}
"""

    result = classifier.invoke(prompt)

    return {
        "category": result.category,
        "review": safe_email
    }


# =========================================================
# ROUTER
# =========================================================

def router(state: EmailState):

    if state["category"] == "should_reply":
        return "generate_reply"

    return "no_reply_needed"


# =========================================================
# NO REPLY NEEDED
# =========================================================

def no_reply_needed(state: EmailState):

    return {
        "reply_needed": False,
        "generated_reply": "",
        "message": "No reply needed."
    }


# =========================================================
# GENERATE REPLY
# =========================================================

def generate_reply(state: EmailState):

    safe_email = before_llm(
        state["review"]
    )

    prompt = f"""
You are a professional email assistant.

Write a SHORT, natural and professional email reply.

Your output will be shown directly to the user as a draft email.

IMPORTANT:

- Do NOT summarize the email.
- Do NOT explain the email.
- Do NOT analyze the email.
- Do NOT list information from the email.
- Do NOT mention that you are an AI.
- Do NOT talk about HTML.
- Do NOT talk about code.
- Do NOT invent facts.
- Do NOT invent dates, salaries, companies, experience, skills or commitments.
- Reply directly to the sender.
- Keep the response concise.
- If the email asks a question, answer only using information available in the email.
- If the email requests an action, acknowledge it without inventing completion.
- If the email is a job/recruitment message, respond professionally to the sender rather than summarizing job listings.

Sender:
{state["sender"]}

Subject:
{state["subject"]}

Email:
{safe_email}

Write ONLY the email reply.
"""

    response = llm.invoke(prompt)

    return {
        "reply_needed": True,
        "generated_reply": response.content.strip(),
        "message": ""
    }


# =========================================================
# BUILD GRAPH
# =========================================================

graph = StateGraph(EmailState)


graph.add_node(
    "classify_email",
    classify_email
)

graph.add_node(
    "generate_reply",
    generate_reply
)

graph.add_node(
    "no_reply_needed",
    no_reply_needed
)

graph.add_node(
    "human_approval",
    human_approval
)


# =========================================================
# EDGES
# =========================================================

graph.add_edge(
    START,
    "classify_email"
)


graph.add_conditional_edges(
    "classify_email",
    router
)


# Reply generation → Human approval

graph.add_edge(
    "generate_reply",
    "human_approval"
)


# No reply → END

graph.add_edge(
    "no_reply_needed",
    END
)


# Human approval routing

graph.add_conditional_edges(
    "human_approval",
    route_after_human,
    {
        "approved": END,
        "rejected": END
    }
)


# =========================================================
# CHECKPOINT
# =========================================================

memory = MemorySaver()

workflow = graph.compile(
    checkpointer=memory
)