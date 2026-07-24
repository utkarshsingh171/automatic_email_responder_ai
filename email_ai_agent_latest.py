from langgraph.graph import StateGraph, START, END
from langchain_ollama import ChatOllama
from typing import TypedDict, Literal
from pydantic import BaseModel, Field

llm = ChatOllama(
    model="llama3.2:3b"
)

# ---------------------------------------------------
# Structured Output
# ---------------------------------------------------

class EmailCategory(BaseModel):
    category: Literal["should_reply", "no_reply_needed"] = Field(
        description="Whether the email requires a reply."
    )

classifier = llm.with_structured_output(EmailCategory)

# ---------------------------------------------------
# Graph State
# ---------------------------------------------------

class EmailState(TypedDict):
    email_id: str
    thread_id: str

    sender: str
    subject: str
    review: str

    category: Literal["should_reply", "no_reply_needed"]

    reply_needed: bool

    generated_reply: str

    message: str

# ---------------------------------------------------
# Nodes
# ---------------------------------------------------

def classify_email(state: EmailState):

    prompt = f"""
You are an AI email assistant.

Classify the email into ONLY ONE category.

1. should_reply
Examples:
- Interview
- Recruiter
- Client
- Business
- Question
- Meeting
- Request

2. no_reply_needed
Examples:
- Promotion
- Advertisement
- Newsletter
- OTP
- Receipt
- Shipping Update

Return ONLY:

should_reply

OR

no_reply_needed

Subject:
{state["subject"]}

Email:
{state["review"]}
"""

    result = classifier.invoke(prompt)

    return {
        "category": result.category
    }


# ---------------------------------------------------

def router(state: EmailState) -> Literal["generate_reply", "no_reply_needed"]:

    if state["category"] == "should_reply":
        return "generate_reply"

    return "no_reply_needed"


# ---------------------------------------------------

def no_reply_needed(state: EmailState):

    return {
        "reply_needed": False,
        "message": "No reply needed.",
        "generated_reply": ""
    }


# ---------------------------------------------------

def generate_reply(state: EmailState):

    prompt = f"""
You are a professional executive assistant.

Write a warm, concise and professional reply.

Do not invent any facts.

Subject:
{state["subject"]}

Email:
{state["review"]}
"""

    response = llm.invoke(prompt)

    return {
        "reply_needed": True,
        "generated_reply": response.content,
        "message": ""
    }


# ---------------------------------------------------
# Build Graph
# ---------------------------------------------------

graph = StateGraph(EmailState)

graph.add_node("classify_email", classify_email)
graph.add_node("generate_reply", generate_reply)
graph.add_node("no_reply_needed", no_reply_needed)

graph.add_edge(START, "classify_email")

graph.add_conditional_edges(
    "classify_email",
    router
)

graph.add_edge("generate_reply", END)
graph.add_edge("no_reply_needed", END)

workflow = graph.compile()