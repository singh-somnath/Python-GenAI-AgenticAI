# Agent Lab: React + plain Python

A learning project showing how an agent works without LangChain, LangGraph, or an agent SDK. React handles the interface; FastAPI handles HTTP; the OpenAI SDK handles API transport. The agent orchestration is your own Python loop.

## 1. Run the scripted demo

Requirements: Python 3.10+ and Node.js 22.12+ (or a compatible newer release).
Open two terminals in the extracted `react-agent` directory.

Terminal 1 — backend (PowerShell):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2 — frontend:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Click Send on the supplied prompt.
The scripted demo always searches React and divides the course hours by two, regardless of your input. It demonstrates the real tool-execution loop without a model or API key; it is not an intelligent agent.

On macOS/Linux, use `.venv/bin/python` instead of `.\.venv\Scripts\python.exe`, and `cp .env.example .env`.

## 2. Enable a real model

Edit `backend/.env`:

```dotenv
AGENT_MODE=openai
OPENAI_API_KEY=your-api-key
OPENAI_MODEL=gpt-4.1-mini
```

Stop and restart the backend after editing `.env`, then refresh React. Use a Responses-compatible model with function calling available to your account. API calls can incur charges. Keep the key in the backend; never put it in React or a `VITE_` variable.

Try:

- “Find React courses. How many days at two hours per day?”
- “Find Python courses. How many hours are there in total?”
- “Now divide that total by three.”

In OpenAI mode, the model chooses the tools and arguments. A general question can be answered with no tool calls.

## 3. Understand the architecture

```text
React form → POST /api/chat → FastAPI → run_agent()
                                        ↓
                                  call the model
                                        ↓
                          final answer OR tool request?
                             ↓                ↓
                        return JSON     validate + run Python tool
                                             ↓
                                    append tool result
                                             ↓
                                       call model again
```

An ordinary chat request can be a single model call. This agent can choose an action, observe the result, and make another decision. Your loop supplies that behavior; a framework is optional.

Start reading in this order:

1. `backend/tools.py`: two Python capabilities and the JSON schemas describing them to the model. Schemas advertise capabilities; they do not execute anything. `execute_tool` validates and dispatches calls through an allowlist.
2. `backend/agent.py`: `run_agent` sends messages, preserves model output, finds function calls, executes tools, and appends `function_call_output` items with matching `call_id` values. The loop stops on a final answer or a step limit. `openai_model` is the provider adapter; `demo_model` is a scripted replacement.
3. `backend/main.py`: validates HTTP inputs, selects the adapter, and returns `{answer, trace, mode}`. The synchronous route lets FastAPI run the blocking SDK in its worker thread pool.
4. `frontend/src/main.jsx`: React state holds messages, input, loading, errors, and the latest trace. `fetch` sends JSON and renders the answer. It renders model text as plain text.
5. `frontend/vite.config.js`: forwards `/api` requests to Python during development. The browser talks to one origin, avoiding local CORS setup.

For example, the live model might request `search_courses({"query":"React"})`, receive a ten-hour course, request `calculate({"a":10,"b":2,"operation":"divide"})`, observe `5`, and write its answer. The exact choices can vary.

## 4. How this replaces Streamlit

| Streamlit idea | React application equivalent |
| --- | --- |
| `st.chat_input()` | Controlled textarea + form submit |
| `st.chat_message()` | Render the messages array |
| `st.session_state` | React `useState` for this browser tab |
| Python handler in the UI script | FastAPI endpoint called with `fetch` |
| `st.spinner()` | `busy` state and a status message |
| Expander for tool output | React `<details>` in the trace panel |

React does not run Python. HTTP is the bridge between them. You can keep the Python logic from a Streamlit tutorial, remove the `st.*` calls, and expose the logic through an endpoint.

## 5. Memory and boundaries

- Within a request, `items` contains model output and tool results. All model output items are retained, including reasoning items needed by some models.
- Across turns, React sends recent user and assistant messages (up to 19). Tool observations from earlier turns are not retained. This is short conversation context, not durable memory or a database.
- Refreshing clears the chat. Old messages eventually fall outside the context window supplied by this application.
- The trace shows tool calls/results and model-call status, not private model reasoning. It arrives after completion; token/event streaming is a later extension.
- There are at most six model calls per request and four tool calls per step. Tools only search static local data or perform bounded arithmetic.
- This is a local teaching application. Before hosting, add authentication, per-user server-side state, rate limits, total request budgets, and production routing. Confirm with users before introducing tools that send messages, spend money, or change external data.
- `npm run build` creates frontend files; Vite's development proxy is not part of that build. A production host needs a reverse proxy routing `/api` to Python, or explicit backend URL/CORS configuration.

## 6. Verify and extend

From `backend`: `python -m unittest -v`. These tests check the tool loop, invalid-tool feedback, step limits, and model-item preservation without making API calls.
From `frontend`: `npm run build`.

Suggested exercises:

1. Add a `difficulty` field to the course catalog and display it in answers.
2. Add a read-only tool such as `get_course_details`, including its schema and dispatch validation.
3. Store conversations in SQLite with a user/session identifier.
4. Send execution events as server-sent events, then stream answer text.
5. Replace `openai_model` with another provider adapter while keeping the loop and UI.

Official references: [OpenAI function calling](https://developers.openai.com/api/docs/guides/function-calling), [FastAPI first steps](https://fastapi.tiangolo.com/tutorial/first-steps/), [Vite getting started](https://vite.dev/guide/).
