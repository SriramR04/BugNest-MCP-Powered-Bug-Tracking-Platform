import hmac
import os
import re
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional

import jwt
from bson import ObjectId
from bson.errors import InvalidId
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pymongo import DESCENDING, MongoClient

load_dotenv()
MONGODB_URI = os.environ["MONGODB_URI"]
DEV_PASSWORD = os.environ["DEV_PASSWORD"]
JWT_SECRET = os.environ["JWT_SECRET"]
MCP_SERVICE_KEY = os.environ["MCP_SERVICE_KEY"]
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")

bugs = MongoClient(MONGODB_URI)["bugnest"]["bugs"]

Priority = Literal["Low", "Medium", "High"]
Status = Literal["Pending", "In Progress", "Completed"]

app = FastAPI(title="BugNest API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- models ----------
class BugCreate(BaseModel):
    bug_title: str = Field(min_length=1)
    description: str = ""
    priority: Priority = "Medium"
    project_name: str = Field(min_length=1)


class BugUpdate(BaseModel):
    bug_title: Optional[str] = Field(default=None, min_length=1)
    description: Optional[str] = None
    priority: Optional[Priority] = None
    status: Optional[Status] = None
    project_name: Optional[str] = Field(default=None, min_length=1)


class LoginBody(BaseModel):
    password: str


# ---------- auth ----------
def _same(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode(), b.encode())


def _valid_jwt(authorization: Optional[str]) -> bool:
    if not authorization or not authorization.startswith("Bearer "):
        return False
    try:
        jwt.decode(authorization[7:], JWT_SECRET, algorithms=["HS256"])
        return True
    except jwt.PyJWTError:
        return False


def auth_developer(authorization: Optional[str] = Header(None)):
    """Web UI only (edit, delete, stats)."""
    if not _valid_jwt(authorization):
        raise HTTPException(401, "Not authenticated")


def auth_ui_or_mcp(
    authorization: Optional[str] = Header(None),
    x_service_key: Optional[str] = Header(None),
):
    """Create and list: web UI or MCP server."""
    if x_service_key and _same(x_service_key, MCP_SERVICE_KEY):
        return
    if not _valid_jwt(authorization):
        raise HTTPException(401, "Not authenticated")


# ---------- helpers ----------
def oid(bug_id: str) -> ObjectId:
    try:
        return ObjectId(bug_id)
    except InvalidId:
        raise HTTPException(404, "Bug not found")


def out(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "bug_title": doc["bug_title"],
        "description": doc.get("description", ""),
        "priority": doc["priority"],
        "status": doc["status"],
        "project_name": doc["project_name"],
        "created_at": doc["created_at"].isoformat(),
    }


# ---------- routes ----------
@app.get("/health")
def health():
    return {"ok": True}


@app.post("/auth/login")
def login(body: LoginBody):
    if not _same(body.password, DEV_PASSWORD):
        raise HTTPException(401, "Incorrect password")
    exp = datetime.now(timezone.utc) + timedelta(hours=12)
    token = jwt.encode({"sub": "developer", "exp": exp}, JWT_SECRET, algorithm="HS256")
    return {"token": token}


@app.get("/bugs/stats", dependencies=[Depends(auth_developer)])
def stats():
    return {
        "total": bugs.count_documents({}),
        "pending": bugs.count_documents({"status": "Pending"}),
        "in_progress": bugs.count_documents({"status": "In Progress"}),
        "completed": bugs.count_documents({"status": "Completed"}),
    }


@app.get("/bugs", dependencies=[Depends(auth_ui_or_mcp)])
def list_bugs(
    q: Optional[str] = Query(None, description="Search title or project name"),
    status: Optional[Status] = None,
    priority: Optional[Priority] = None,
):
    query: dict = {}
    if q:
        rx = {"$regex": re.escape(q.strip()), "$options": "i"}
        query["$or"] = [{"bug_title": rx}, {"project_name": rx}]
    if status:
        query["status"] = status
    if priority:
        query["priority"] = priority
    return [out(d) for d in bugs.find(query).sort("created_at", DESCENDING)]


@app.post("/bugs", status_code=201, dependencies=[Depends(auth_ui_or_mcp)])
def create_bug(body: BugCreate):
    now = datetime.now(timezone.utc)
    doc = {
        **body.model_dump(),
        "status": "Pending",
        "created_at": now,
        "updated_at": now,
    }
    doc["_id"] = bugs.insert_one(doc).inserted_id
    return out(doc)


@app.get("/bugs/{bug_id}", dependencies=[Depends(auth_developer)])
def get_bug(bug_id: str):
    doc = bugs.find_one({"_id": oid(bug_id)})
    if not doc:
        raise HTTPException(404, "Bug not found")
    return out(doc)


@app.put("/bugs/{bug_id}", dependencies=[Depends(auth_developer)])
def update_bug(bug_id: str, body: BugUpdate):
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    if not changes:
        raise HTTPException(400, "No changes supplied")
    changes["updated_at"] = datetime.now(timezone.utc)
    doc = bugs.find_one_and_update(
        {"_id": oid(bug_id)}, {"$set": changes}, return_document=True
    )
    if not doc:
        raise HTTPException(404, "Bug not found")
    return out(doc)


@app.delete("/bugs/{bug_id}", status_code=204, dependencies=[Depends(auth_developer)])
def delete_bug(bug_id: str):
    if bugs.delete_one({"_id": oid(bug_id)}).deleted_count == 0:
        raise HTTPException(404, "Bug not found")