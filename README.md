# 🎙️ Voice AI Agent

A browser-based voice AI agent platform powered by **OpenAI Realtime API** and **WebRTC**. Start intelligent, real-time voice conversations directly in your browser with fully configurable conversation scenarios — no plugins, no phone system, no audio proxy server.

---

## ⚠️ Design Decisions & Known Limitations (Trial Task Context)

This project was built as a **trial/assessment task**. The original goal included outbound telephony — calling real phone numbers the way a production voice AI agent would. Here's why the implementation uses **browser-based WebRTC** instead, and what is still missing:

### Why not Vapi?

[Vapi](https://vapi.ai) is the ideal platform for this use case — it handles telephony, STT, TTS, and LLM orchestration in one API. However:

> **Vapi free-tier credits do not support international calls.**
> Outbound calls are restricted to US/Canada numbers on the free plan. Since this is a trial task without a paid subscription, Vapi telephony could not be used.

### Why not Twilio?

[Twilio](https://twilio.com) provides programmable voice and is commonly paired with OpenAI Realtime API for outbound calling. However:

> **Twilio free credits for international numbers are limited to SMS only.**
> Voice calls to international numbers require a verified, paid Twilio account. This was not available for the trial.

### Why WebRTC (browser-based)?

WebRTC was chosen as the **only viable free alternative** that still demonstrates the full AI conversation pipeline:

| Capability | Vapi (paid) | Twilio (paid) | This project (WebRTC) |
|---|---|---|---|
| Outbound phone calls | ✅ | ✅ | ❌ Missing |
| Real-time voice AI | ✅ | ✅ | ✅ Working |
| STT / TTS | ✅ | ✅ | ✅ Working |
| Scenario-driven conversation | ✅ | ✅ | ✅ Working |
| Live transcripts | ✅ | ✅ | ✅ Working |
| No cost for demo | ❌ | ❌ | ✅ Free |

### What is missing — Telephony

The **telephony layer** (making and receiving calls to real phone numbers) is absent due to the free-tier restrictions above. In a production build with a paid Vapi or Twilio account, this would be added by:

1. **With Vapi** — Replace `POST /api/sessions` with a Vapi `POST /call` request; the frontend would monitor call status via Vapi webhooks instead of a WebRTC DataChannel
2. **With Twilio + OpenAI** — Use Twilio's `<Stream>` TwiML verb to pipe call audio to the OpenAI Realtime API over a WebSocket; the FastAPI backend would handle the Twilio webhook and media stream bridge

Everything else — scenario management, system prompts, contact interpolation, live transcripts, and the AI conversation engine — is **fully implemented** and production-ready.

---

## Why OpenAI Realtime API?

- **Ultra-low latency** — Speech-to-speech with no intermediate steps; STT, LLM, and TTS are fused into a single natively multimodal model
- **Direct browser connection** — WebRTC streams audio directly **browser → OpenAI → browser** (the FastAPI server never touches audio)
- **Native voice intelligence** — `gpt-realtime-2` processes audio natively, understanding tone and conversational dynamics
- **Built-in VAD** — Server-side voice activity detection; the model knows when you've finished speaking
- **Automatic greeting** — The AI speaks first as soon as the WebRTC session is established

---

## Architecture

```
┌──────────────┐   1. POST /api/sessions    ┌──────────────────┐
│   Browser    │ ─────────────────────────► │  FastAPI Backend  │
│  (Frontend)  │ ◄───────────────────────── │                  │
│              │   { client_secret, id }    │  • Loads scenario │
│              │                            │  • Builds prompt  │
│              │                            │  • Calls OpenAI   │
│              │                            │    /client_secrets│
└──────┬───────┘                            └──────────────────┘
       │
       │  2. POST /v1/realtime/calls  (SDP offer + ephemeral token)
       │  ◄── SDP answer
       │
       │  3. WebRTC audio stream  (browser ↔ OpenAI, peer-to-peer)
       │  4. DataChannel events   (transcripts, errors, responses)
       ▼
  ┌──────────────┐
  │  OpenAI      │
  │  gpt-realtime-2 │
  └──────────────┘
```

**Key point**: Audio **never** flows through the FastAPI server. The backend only brokers the initial ephemeral session token via `POST /v1/realtime/client_secrets`. All audio is streamed peer-to-peer between browser and OpenAI via WebRTC.

---

## Tech Stack

| Layer      | Technology                                      |
|------------|-------------------------------------------------|
| Backend    | FastAPI (Python 3.10+)                          |
| Voice AI   | OpenAI Realtime API — `gpt-realtime-2`          |
| Transport  | WebRTC via `/v1/realtime/calls` (browser-native)|
| Frontend   | Vanilla HTML / CSS / JavaScript (single file)   |
| STT        | Built-in (natively multimodal model)            |
| TTS        | OpenAI native voice (`alloy`)                   |
| Config     | Pydantic + python-dotenv                        |

---

## Scenarios

Five pre-built conversation scenarios, each defined as a JSON file in `backend/scenarios/`:

| Scenario              | Persona | Goal                                    |
|-----------------------|---------|-----------------------------------------|
| Appointment Reminder  | Sarah   | Confirm or reschedule appointments      |
| Lead Qualification    | Marcus  | Qualify inbound sales leads             |
| CSAT Survey           | Emma    | Collect customer satisfaction feedback  |
| Payment Follow-up     | David   | Follow up on overdue payments           |
| Event Registration    | Lisa    | Register attendees for events           |

Each scenario file defines: `id`, `name`, `description`, `goal`, `persona` (name, role, tone), `system_prompt`, and `first_message`.

---

## Prerequisites

- Python **3.10+**
- An **OpenAI API key** with Realtime API access → [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
- A modern browser with WebRTC support (Chrome, Edge, Firefox, Safari)

> **Note**: `gpt-realtime-2` is a natively multimodal model (audio + text in/out). Ensure your OpenAI account has access to the Realtime API.

---

## Quick Start

### 1. Clone & Install

```bash
git clone <repo-url>
cd "Voice AI Agent"
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
copy .env.example .env
```

Edit `.env` and set your OpenAI API key:

```env
OPENAI_API_KEY=sk-proj-...
HOST=0.0.0.0
PORT=8000
CORS_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
```

### 3. Run the Server

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000** in your browser.

### 4. Make a Call

1. Enter a **contact name**
2. Select a **scenario** from the dropdown
3. Click **Start Voice Call**
4. Allow **microphone access** when the browser prompts
5. The AI agent greets you automatically — start speaking!

---

## API Endpoints

| Method | Path                    | Description                              |
|--------|-------------------------|------------------------------------------|
| `GET`  | `/api/scenarios`        | List all available scenarios             |
| `GET`  | `/api/scenarios/{id}`   | Get full scenario details                |
| `POST` | `/api/sessions`         | Create an OpenAI Realtime session token  |
| `WS`   | `/api/ws/call-status`   | WebSocket for real-time call status      |
| `GET`  | `/health`               | Health check                             |
| `GET`  | `/docs`                 | Swagger / OpenAPI UI                     |

### POST /api/sessions

**Request:**
```json
{
  "scenario_id": "appointment_reminder",
  "contact_name": "Jane Doe"
}
```

**Response:**
```json
{
  "client_secret": { "value": "ek_...", "expires_at": 1234567890 },
  "session_id": "sess_...",
  "scenario_name": "Appointment Reminder",
  "system_prompt": "..."
}
```

---

## How It Works — Technical Flow

1. **Session request** — Frontend `POST /api/sessions` with `scenario_id` + `contact_name`
2. **Token brokering** — Backend interpolates the contact name into the scenario system prompt, then calls `POST https://api.openai.com/v1/realtime/client_secrets` → returns ephemeral `client_secret`
3. **WebRTC setup** — Frontend creates `RTCPeerConnection`, adds microphone track, creates a DataChannel (`oai-events`), generates SDP offer
4. **SDP exchange** — Frontend sends SDP offer to `POST https://api.openai.com/v1/realtime/calls` using the ephemeral token → receives SDP answer → `setRemoteDescription`
5. **Session configuration** — Once the DataChannel opens, frontend sends `session.update` with `type: 'realtime'` and the scenario `instructions`, then sends `response.create` to trigger the AI's opening greeting
6. **Live call** — Audio streams peer-to-peer browser ↔ OpenAI; transcripts, responses, and errors arrive as DataChannel events

---

## Project Structure

```
Voice AI Agent/
├── backend/
│   ├── __init__.py
│   ├── config.py                   # Pydantic settings, loads .env
│   ├── main.py                     # FastAPI app, CORS, static files
│   ├── models/
│   │   └── schemas.py              # Request / response Pydantic models
│   ├── routers/
│   │   ├── scenarios.py            # GET /api/scenarios endpoints
│   │   └── sessions.py             # POST /api/sessions + WebSocket
│   ├── services/
│   │   └── realtime_service.py     # OpenAI client_secrets + scenario loader
│   └── scenarios/                  # JSON scenario definitions
│       ├── appointment_reminder.json
│       ├── csat_survey.json
│       ├── event_registration.json
│       ├── lead_qualification.json
│       └── payment_followup.json
├── frontend/
│   └── index.html                  # Single-page app (HTML + CSS + JS)
├── .env                            # Environment variables (git-ignored)
├── .env.example                    # Template — copy to .env
├── requirements.txt                # Python dependencies
└── README.md
```

---

## Adding a Custom Scenario

Create a new JSON file in `backend/scenarios/`:

```json
{
  "id": "my_scenario",
  "name": "My Scenario",
  "description": "Short description shown in the UI",
  "goal": "What the agent is trying to achieve",
  "persona": {
    "name": "Alex",
    "role": "Customer Success Agent",
    "tone": "friendly and professional"
  },
  "system_prompt": "You are Alex, a {tone} agent. The customer's name is {contact_name}. ...",
  "first_message": "Hi {contact_name}, this is Alex calling from..."
}
```

Restart the server — the scenario appears automatically in the dropdown.

---

## Dependencies

```
fastapi==0.115.0
uvicorn[standard]==0.30.6
httpx==0.27.2
openai>=1.58.0
pydantic==2.9.2
python-dotenv==1.0.1
websockets==12.0
```

---

## License

MIT
