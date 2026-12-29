# Shramii Voice AI Agent — Home Appliance Repair

A bilingual (Hindi/English) voice-agent backend prototype for a home-appliance repair service. It demonstrates calling flows, repair-detail collection, technician decisions, local RAG, LangGraph orchestration, database adapters and test scenarios.

## What is included

- **Calling Agent:** appointment confirmation, cancellation, rescheduling, invalid/wrong-key reprompt and no-answer retry.
- **Detail Agent:** appliance, symptoms, address, landmark and preferred slot; Hindi/English language selection and required-field validation.
- **Decision Agent:** skill-based technician assignment, waiting list, urgent escalation and unclear-case escalation.
- **LangChain + LangGraph:** graph-based orchestration of detail collection, decision, persistence and response.
- **RAG:** local retrieval over `data/repair_faq.md`, including indicative pricing and safety FAQs. No LLM/API key is required in demo mode.
- **PostgreSQL adapter:** booking/schedule records; in-memory fallback in demo mode.
- **MongoDB adapter:** transcript and decision logs; in-memory fallback in demo mode.
- **LangSmith:** optional tracing through standard LangChain environment variables.
- **Mock data and eight automated test scenarios.**
- **Mock telephony only:** no real phone calls are made.

## Architecture

```mermaid
flowchart TD
    U[Customer: Hindi / English] --> C[Calling Agent]
    C -->|confirmation / cancel / reschedule| B[Booking Workflow]
    C --> D[Detail Agent]
    D --> R[RAG: repair FAQs and pricing]
    D --> G[LangGraph Orchestrator]
    G --> X[Decision Agent]
    X -->|assign / waitlist / escalate| P[(PostgreSQL bookings)]
    G --> M[(MongoDB transcripts and decision logs)]
    G --> O[Customer response]
    L[Optional LangSmith tracing] -. traces .-> G
    T[Optional phone provider adapter] -. when configured .-> C
```

## Run on GitHub Codespaces (Android-friendly)

1. Open this repository in GitHub Codespaces from your phone (GitHub app or browser → repository → **Code** → **Codespaces** → **Create codespace**).
2. In the Codespaces terminal, run:

```bash
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
python main.py
```

The default `APP_MODE=demo` works without PostgreSQL, MongoDB, OpenAI, LangSmith or telephony credentials.

## Run tests

```bash
pytest -v
# or
python -m unittest discover -s tests -v
```

The eight tests cover: confirmation, cancellation, rescheduling, wrong-key input, no answer, bilingual detail collection, technician assignment/wait-list, and urgent escalation plus end-to-end graph booking.

## Optional PostgreSQL + MongoDB persistence

Start PostgreSQL and MongoDB services (for example, via a Codespaces devcontainer or external development instances), create a database named `shramii`, then configure `.env`:

```dotenv
APP_MODE=production
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/shramii
MONGODB_URI=mongodb://USER:PASSWORD@HOST:27017
MONGODB_DATABASE=shramii_voice_agent
```

Then run `python main.py`. PostgreSQL creates the `bookings` table automatically. MongoDB writes to `conversation_logs`. Do not commit `.env`.

> Demo mode intentionally uses in-memory repositories so a reviewer can run the assignment immediately. PostgreSQL and MongoDB are real optional persistence adapters, not silently simulated in production mode.

## Optional LangSmith tracing

Create a LangSmith API key in your own account and set:

```dotenv
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_key
LANGCHAIN_PROJECT=shramii-voice-ai-agent
```

Tracing is disabled by default. Never paste secrets into source code or commit `.env`.

## Optional real calling integration

`MockCallingAdapter` is a safe placeholder. A real provider (e.g. Twilio) is deliberately not activated. Before enabling calls, configure provider credentials, implement and test a provider adapter, obtain customer consent, comply with local telecom/privacy requirements, and add safeguards for retries, opt-outs and emergency escalation.

## Project layout

```text
shramii-voice-ai-agent/
├── agents/
│   ├── calling_agent.py
│   ├── detail_agent.py
│   ├── decision_agent.py
│   └── rag_agent.py
├── data/
│   ├── mock_customers.json
│   └── repair_faq.md
├── database/
│   ├── postgres.py
│   └── mongo.py
├── graph/
│   └── workflow.py
├── tests/
│   └── test_scenarios.py
├── main.py
├── requirements.txt
├── README.md
├── .env.example
└── .gitignore
```

## Notes / production hardening

- Pricing and technician data are mock assignment data; confirm real prices, service zones and availability before deployment.
- Current technician availability is an in-process demo roster. A production scheduler should lock/update technician slots transactionally in PostgreSQL to prevent double booking.
- Add authentication, role-based access, PII retention/deletion policy, encryption, audit controls, consent capture and rate limiting before production.
- Hindi prompts are provided as templates; connect speech-to-text and text-to-speech providers only after choosing and configuring them.
