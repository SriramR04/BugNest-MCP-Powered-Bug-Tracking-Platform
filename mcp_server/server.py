import hmac
import os

import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse, PlainTextResponse

load_dotenv()
BACKEND_URL = os.environ["BACKEND_URL"].rstrip("/")
SERVICE_KEY = os.environ["MCP_SERVICE_KEY"]
ACCESS_TOKEN = os.environ["MCP_ACCESS_TOKEN"]

# host="0.0.0.0" keeps the SDK from enabling localhost-only host checks,
# which would reject requests to the Render domain.
mcp = FastMCP("BugNest", host="0.0.0.0", stateless_http=True, json_response=True)


def _call(method: str, path: str, **kwargs):
    try:
        r = httpx.request(
            method,
            f"{BACKEND_URL}{path}",
            headers={"X-Service-Key": SERVICE_KEY},
            timeout=60,  # Render free tier can take a while to wake up
            **kwargs,
        )
    except httpx.HTTPError as e:
        raise RuntimeError(f"Could not reach the BugNest backend: {e}")
    if r.status_code >= 400:
        raise RuntimeError(f"BugNest backend error {r.status_code}: {r.text}")
    return r.json()


@mcp.custom_route("/health", methods=["GET"])
async def health(request: Request):
    return PlainTextResponse("ok")


@mcp.tool()
def create_bug(
    bug_title: str,
    project_name: str,
    description: str = "",
    priority: str = "Medium",
) -> dict:
    """Report a new bug in BugNest. The status is always set to Pending.

    Fill the arguments from the user's message only. Do not invent details.
    - bug_title: short title, e.g. "Login Failure".
    - project_name: the project the user mentioned, e.g. "Yuvan".
    - description: a brief, faithful summary of what the user said,
      e.g. "Login issue in the Yuvan project."
    - priority: exactly one of "Low", "Medium", "High". Map the user's words:
        * serious, severe, major, urgent, blocker, crash  -> "High"
        * minor, cosmetic                                  -> "Low"
        * nothing specified                                -> "Medium"
    Duplicates are allowed; do not check for existing bugs first.
    """
    if priority not in ("Low", "Medium", "High"):
        raise ValueError('priority must be "Low", "Medium" or "High"')
    return _call(
        "POST",
        "/bugs",
        json={
            "bug_title": bug_title,
            "project_name": project_name,
            "description": description,
            "priority": priority,
        },
    )


@mcp.tool()
def list_bugs(
    search: str | None = None,
    status: str | None = None,
    priority: str | None = None,
) -> list:
    """List bugs in BugNest, newest first.

    - search: optional text matched against bug title or project name.
    - status: optional, one of "Pending", "In Progress", "Completed".
    - priority: optional, one of "Low", "Medium", "High".
    Omit all arguments to list every bug.
    """
    params = {
        k: v for k, v in {"q": search, "status": status, "priority": priority}.items() if v
    }
    return _call("GET", "/bugs", params=params)


class TokenAuth:
    """Allow /health; require the secret via ?key=... or Authorization: Bearer ..."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] != "/health":
            req = Request(scope)
            supplied = req.query_params.get("key") or req.headers.get(
                "authorization", ""
            ).removeprefix("Bearer ").strip()
            if not hmac.compare_digest(supplied.encode(), ACCESS_TOKEN.encode()):
                await JSONResponse({"error": "unauthorized"}, status_code=401)(
                    scope, receive, send
                )
                return
        await self.app(scope, receive, send)


app = TokenAuth(mcp.streamable_http_app())