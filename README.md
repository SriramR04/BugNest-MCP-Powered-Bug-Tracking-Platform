# 🪺 BugNest

BugNest is a lightweight bug tracking application. QA testers report bugs in plain English through **Claude**, and developers manage them in a web dashboard.

Claude understands the request and calls **MCP tools** to create a real bug record. BugNest contains **no AI model and no AI API keys**. It only stores, retrieves, updates and displays data.

## How it works

```
Claude.ai → MCP Server → FastAPI Backend → MongoDB Atlas
                              ↑
                       React Frontend
```

1. A tester tells Claude: *"In the Yuvan project, there is a serious bug in login."*
2. Claude extracts the details and calls `create_bug` on the MCP server.
3. The MCP server calls the FastAPI backend, which saves the bug in MongoDB Atlas.
4. The developer signs in to the web app, sees the bug (newest first) and manages it.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React (Vite), plain CSS |
| Backend | Python, FastAPI |
| Database | MongoDB Atlas |
| MCP server | Python MCP SDK (Streamable HTTP) |
| Hosting | Render |
| Version control | Git, GitHub |

## Features

**Dashboard (developer, password protected)**
- Summary cards: Total, Pending, In Progress, Completed (counted from the database)
- Bug table: Bug Title, Project Name, Priority, Status, Actions
- Search by bug title or project name
- Filter by status and priority
- View all bug fields
- Edit any field
- Change status directly from the table (saved to MongoDB immediately)
- Delete with a confirmation dialog
- Newest bugs first (sorted by `created_at` descending)

**MCP tools (used by Claude)**
- `create_bug`: creates a bug with status `Pending`
- `list_bugs`: lists bugs, with optional search, status and priority filters

## Bug fields

| Field | Values |
|---|---|
| `bug_title` | text |
| `description` | text |
| `priority` | `Low`, `Medium` (default), `High` |
| `status` | `Pending` (default), `In Progress`, `Completed` |
| `project_name` | text |

`_id`, `created_at` and `updated_at` are stored internally and not shown in the UI.

**Priority rules (applied by Claude via the tool description)**
- serious, severe, major, urgent, blocker, crash → **High**
- minor, cosmetic → **Low**
- nothing specified → **Medium**

## Project structure

```
bugnest/
├── backend/        FastAPI API + MongoDB
├── mcp_server/     MCP server (create_bug, list_bugs)
└── frontend/       React dashboard
```

## Environment variables

**backend/.env**
```
MONGODB_URI=mongodb+srv://USER:PASSWORD@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
DEV_PASSWORD=<developer login password>
JWT_SECRET=<random secret>
MCP_SERVICE_KEY=<random secret shared with the MCP server>
FRONTEND_ORIGIN=http://localhost:5173
```

**mcp_server/.env**
```
BACKEND_URL=http://localhost:8000
MCP_SERVICE_KEY=<same as backend>
MCP_ACCESS_TOKEN=<random secret for the MCP endpoint>
```

**frontend/.env**
```
VITE_API_URL=http://localhost:8000
```

Generate a secret with:
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Run locally

Use three terminals from the project root.

**1. Backend**
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

**2. MCP server**
```bash
cd mcp_server
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
uvicorn server:app --port 8001
```
Test it with the MCP Inspector:
```bash
npx @modelcontextprotocol/inspector
```
Use transport **Streamable HTTP** and URL `http://localhost:8001/mcp?key=<MCP_ACCESS_TOKEN>`.

**3. Frontend**
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173 and sign in with the `DEV_PASSWORD`.

## API overview

| Method | Endpoint | Access |
|---|---|---|
| POST | `/auth/login` | Public (shared password) |
| GET | `/health` | Public |
| GET | `/bugs?q=&status=&priority=` | Web UI or MCP server |
| POST | `/bugs` | Web UI or MCP server |
| GET | `/bugs/stats` | Developer login |
| GET | `/bugs/{id}` | Developer login |
| PUT | `/bugs/{id}` | Developer login |
| DELETE | `/bugs/{id}` | Developer login |

## Deployment (Render)

Three services from this one repository:

| Service | Type | Root directory | Build command | Start command |
|---|---|---|---|---|
| `bugnest-api` | Web Service | `backend` | `pip install -r requirements.txt` | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
| `bugnest-web` | Static Site | `frontend` | `npm install && npm run build` | publish directory `dist` |
| `bugnest-mcp` | Web Service | `mcp_server` | `pip install -r requirements.txt` | `uvicorn server:app --host 0.0.0.0 --port $PORT` |

Set the environment variables listed above in each service (use deployed URLs for `FRONTEND_ORIGIN`, `BACKEND_URL` and `VITE_API_URL`). Use `/health` as the health check path for the two web services. In MongoDB Atlas, allow network access from `0.0.0.0/0`.

## Connect Claude.ai

1. Go to **Settings → Connectors → Add custom connector**.
2. Name: `BugNest`
3. URL: `https://<your-mcp-service>.onrender.com/mcp?key=<MCP_ACCESS_TOKEN>`
4. Enable BugNest in a new chat and try:

> In the Yuvan project, there is a serious bug in login. Please correct it.

Claude will create a bug with priority **High** and status **Pending**.

## Notes

- Render's free tier sleeps after inactivity, so the first request can take about a minute. Open the service `/health` URLs and the website before a demo.
- Keep the MCP URL private, because it contains the access key.
- Developer access uses a single shared password. There are no user accounts or role permissions.
- Never commit `.env` files.
