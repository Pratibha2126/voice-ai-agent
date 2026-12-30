from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
import os
from dotenv import load_dotenv
from langsmith import traceable
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Gather
import re

from agents.calling_agent import CallingAgent
from agents.detail_agent import DetailAgent
from agents.rag_agent import RepairRAG
from database.postgres import BookingRepository
from database.mongo import ConversationLogger
from graph.workflow import build_graph

load_dotenv()

app = FastAPI(title="Shramii Four-Agent Voice AI")

# Initialize all four agents and supporting services
calling_agent = CallingAgent()
detail_agent = DetailAgent()
rag_agent = RepairRAG(data_dir="data")

bookings = BookingRepository()
logger = ConversationLogger()

# LangGraph connects Detail Agent and Decision Agent
workflow = build_graph(bookings, logger)

# Demo conversation memory
sessions = {}


class ChatRequest(BaseModel):
    message: str
    language: str = "en"
    session_id: str = "browser-demo"


def get_session(session_id):
    if session_id not in sessions:
        sessions[session_id] = {
            "details": {},
            "collecting": False,
            "next_field": None,
            "awaiting_confirmation": False,
            "awaiting_new_slot": False,
            "booking_id": None,
            "language": "en",
        }
    return sessions[session_id]


def prompt_for(field, language):
    lang = "hi" if language == "hi" else "en"
    fields = {
        "customer_name": 0,
        "phone": 1,
        "appliance": 2,
        "problem": 3,
        "address": 4,
        "landmark": 5,
        "preferred_slot": 6,
    }
    return detail_agent.PROMPTS[lang][fields[field]]


def detect_appliance(message):
    value = message.lower()
    appliances = [
        "washing machine", "washer", "refrigerator",
        "fridge", "microwave", "ac", "air conditioner"
    ]
    for appliance in appliances:
        if appliance in value:
            if appliance == "washer":
                return "washing machine"
            if appliance == "fridge":
                return "refrigerator"
            return appliance
    return ""


def is_faq(message):
    words = (
        "how ", "why ", "what ", "price", "cost",
        "error code", "meaning", "troubleshoot",
        "क्यों", "कैसे", "कीमत", "कितना"
    )
    return any(word in message.lower() for word in words)


def is_repair_request(message):
    value = message.lower()
    keywords = [
        "book", "booking", "appointment", "technician",
        "repair", "service", "fix", "not working",
        "washing machine", "washer", "refrigerator",
        "fridge", "microwave", "air conditioner",
        " ac ", "मरम्मत", "खराब", "सर्विस", "बुक"
    ]
    return any(word in value for word in keywords)


def normalize_call_response(message):
    value = message.lower().strip()

    if any(x in value for x in ["reschedule", "change time", "बदलना", "समय बदलें"]):
        return "reschedule"
    if any(x in value for x in ["yes", "haan", "हाँ", "जी", "confirm", "पुष्टि"]):
        return "yes"
    if any(x in value for x in ["no", "nahi", "नहीं", "ना", "cancel", "रद्द"]):
        return "no"

    return message


@app.get("/api/health")
def health():
    return {
        "status": "online",
        "agent": "Shramii AI",
        "connected_agents": [
            "Calling Agent",
            "Detail Agent",
            "Decision Agent",
            "RAG Agent"
        ]
    }


@app.post("/api/chat")
@traceable(name="Shramii AI Booking Workflow")
def chat(request: ChatRequest):
    message = request.message.strip()
    language = "hi" if request.language.lower().startswith("hi") else "en"

    if not message:
        return {"reply": "Please say something."}

    session = get_session(request.session_id)
    session["language"] = language

    # 1. CALLING AGENT: handle appointment confirmation
    if session["awaiting_confirmation"]:
        result = calling_agent.handle(
            normalize_call_response(message)
        )

        if result.action == "confirm":
            bookings.update_status(session["booking_id"], "confirmed")
            session["awaiting_confirmation"] = False
            session["collecting"] = False
            return {"reply": "Your appointment is confirmed. Thank you!"}

        if result.action == "cancel":
            bookings.update_status(session["booking_id"], "cancelled")
            session["awaiting_confirmation"] = False
            return {"reply": "Your appointment has been cancelled."}

        if result.action == "reschedule":
            session["awaiting_confirmation"] = False
            session["awaiting_new_slot"] = True
            return {"reply": result.message}

        return {"reply": result.message}

    # Handle a requested new appointment time
    if session["awaiting_new_slot"]:
        logger.log("reschedule_requested", {
            "booking_id": session["booking_id"],
            "new_preferred_slot": message
        })
        updated = bookings.update_preferred_slot(
            session["booking_id"], message
        )
        session["awaiting_new_slot"] = False
        return {
            "reply": "Your new time preference has been recorded. A coordinator will confirm the rescheduled appointment."
        }

    # Handle cancellation or rescheduling of an existing booking
    if session["booking_id"] and not session["awaiting_confirmation"]:
        value = message.lower()
        if any(x in value for x in ["cancel appointment", "cancel booking", "रद्द"]):
            result = calling_agent.handle("no")
            bookings.update_status(session["booking_id"], "cancelled")
            return {"reply": result.message}

        if any(x in value for x in ["reschedule", "change appointment", "बदलना"]):
            result = calling_agent.handle("reschedule")
            session["awaiting_new_slot"] = True
            return {"reply": result.message}

    # 2. DETAIL AGENT: collect details one at a time
    if session["collecting"]:
        field = session["next_field"]
        session["details"][field] = message

        details = detail_agent.collect(
            session["details"], session["language"]
        )
        missing = detail_agent.missing_fields(details)

        if missing:
            next_field = missing[0]
            session["next_field"] = next_field
            return {
                "reply": prompt_for(next_field, session["language"])
            }

        # 3. DECISION AGENT + DETAIL AGENT through LangGraph
        problem_text = session["details"].get("problem", "").lower()
        urgent = any(word in problem_text for word in [
            "fire", "smoke", "spark", "burning", "gas leak",
            "आग", "धुआँ", "गैस लीक"
        ])

        state = workflow.invoke({
            "request": {
                "customer_name": session["details"].get("customer_name", "").strip(),
                "phone": session["details"].get("phone", "").strip(),
                "language": session["language"],
                "details": detail_agent.as_dict(details)
            },
            "urgent": urgent
        })

        booking = state.get("booking")

        if not booking:
            session["collecting"] = False
            return {"reply": state.get("response", "Please contact our service coordinator.")}

        session["booking_id"] = booking["id"]
        session["collecting"] = False
        session["awaiting_confirmation"] = True

        return {
            "reply": state["response"] +
            " Would you like to confirm this appointment? Please say yes, no, or reschedule."
        }

    # 4. RAG AGENT: repair FAQ and troubleshooting
    if is_faq(message) and not any(
        x in message.lower() for x in ["book appointment", "book repair"]
    ):
        return {"reply": rag_agent.answer(message)}

    # Start a new repair request
    if is_repair_request(message):
        session["collecting"] = True
        session["details"] = {}

        appliance = detect_appliance(message)

        if appliance:
            session["details"]["appliance"] = appliance
            session["details"]["problem"] = message

        details = detail_agent.collect(
            session["details"], session["language"]
        )
        missing = detail_agent.missing_fields(details)

        if missing:
            field = missing[0]
            session["next_field"] = field
            return {"reply": prompt_for(field, session["language"])}

    # General questions go to RAG
    return {
        "reply": rag_agent.answer(message)
    }


@app.post("/api/reset")
def reset(request: ChatRequest):
    sessions.pop(request.session_id, None)
    return {"message": "Conversation reset successfully."}



@app.post("/twilio/voice")
async def twilio_voice():
    response = VoiceResponse()
    gather = response.gather(
        input="speech",
        action="/twilio/process",
        method="POST",
        language="en-IN",
        speech_timeout="auto"
    )
    gather.say(
        "Welcome to Shramii AI home appliance repair service. "
        "Please tell us how we can help you.",
        language="en-IN"
    )
    response.redirect("/twilio/voice")
    return Response(content=str(response), media_type="application/xml")


@app.post("/twilio/process")
async def twilio_process(request: Request):
    form = await request.form()
    message = str(form.get("SpeechResult", "")).strip()
    call_sid = str(form.get("CallSid", "twilio-call"))

    response = VoiceResponse()

    if not message:
        response.say(
            "Sorry, I could not hear you. Please try again.",
            language="en-IN"
        )
        response.redirect("/twilio/voice")
        return Response(content=str(response), media_type="application/xml")

    result = chat(ChatRequest(
        message=message,
        language="en",
        session_id=call_sid
    ))

    reply = str(result.get("reply", "Sorry, please try again."))

    gather = response.gather(
        input="speech",
        action="/twilio/process",
        method="POST",
        language="en-IN",
        speech_timeout="auto"
    )
    gather.say(reply, language="en-IN")
    response.redirect("/twilio/voice")

    return Response(content=str(response), media_type="application/xml")


app.mount("/", StaticFiles(directory="web", html=True), name="web")
