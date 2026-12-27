import hashlib
import io
import os
import re
import secrets
import time
import zipfile
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Lock
from typing import Annotated, Literal

import bcrypt
from bson import ObjectId
from docx import Document
from dotenv import load_dotenv
from fastapi import Body, Depends, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field, StringConstraints
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError
from pypdf import PdfReader

from . import ai, practice, voice
from .ats_service import analyze_resume
from .match_utils import extract_skills
from .matcher_service import match_resume
from .skills import ROLE_SKILLS

load_dotenv()
db = MongoClient(
    os.getenv("MONGODB_URL") or "mongodb://127.0.0.1:27017",
    serverSelectionTimeoutMS=4500,
    tz_aware=True,
)[os.getenv("DB_NAME", "aihire_db")]
secure = os.getenv("COOKIE_SECURE", "true").lower() == "true"
dist = Path(__file__).resolve().parents[1] / "frontend/dist"


@asynccontextmanager
async def lifespan(app):
    db.usage.create_index("expires", expireAfterSeconds=0)
    db.users.create_index("email", unique=True)
    db.sessions.create_index("expires", expireAfterSeconds=0)
    db.interview_reports.create_index([("userId", 1), ("createdAt", -1)])
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.exception_handler(RequestValidationError)
async def validation(request, exc):
    err = exc.errors()[0]
    return JSONResponse({"detail": str(err["loc"][-1]) + " – " + err["msg"]}, 422)


@app.exception_handler(PyMongoError)
async def database_error(request, exc):
    return JSONResponse({"detail": "Database unavailable. Please retry."}, 503)


limits = {}
mutex = Lock()


def limit(key, max_count):
    minute = int(time.time() / 60)
    with mutex:
        if limits.get("window") != minute:
            limits.clear()
            limits["window"] = minute
        limits[key] = limits.get(key, 0) + 1
        if limits[key] > max_count:
            raise HTTPException(429, "Please wait a minute before retrying.")


@app.middleware("http")
async def guard(req: Request, call_next):
    if req.method not in ("GET", "HEAD"):
        if req.headers.get("x-aihire") != "1":
            return JSONResponse({"detail": "Invalid client request."}, 403)
        length = req.headers.get("content-length", "")
        if not length.isdigit() or len(length) > 8 or int(length) > 5400000:
            return JSONResponse({"detail": "Upload limit is 5 MB."}, 413)
    resp = await call_next(req)
    resp.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'",
        }
    )
    if req.url.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


def token(req):
    return hashlib.sha256(req.cookies.get("sid", "").encode()).hexdigest()


def user(req: Request):
    session = db.sessions.find_one(
        {"_id": token(req), "expires": {"$gt": datetime.now(UTC)}}
    )
    account = session and db.users.find_one(
        {"_id": session["owner"]}, {"hashed_password": 0, "resume": 0}
    )
    if not account:
        raise HTTPException(401, "Sign in to continue.")
    return str(account["_id"])


UID = Annotated[str, Depends(user)]


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class Signup(Login):
    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=70)
    ]


@app.get("/health")
def health():
    db.command("ping")
    return {"status": "ok"}


def auth(data, req, res, create):
    limit(("auth", req.client.host), 15)
    email = data.email.lower()
    pw = data.password.encode()
    if create:
        if not 8 <= len(pw) <= 72:
            raise HTTPException(422, "Use a password of 8 to 72 bytes.")
        if db.users.find_one(
            {"email": re.compile("^" + re.escape(email) + "$", re.IGNORECASE)}
        ):
            raise HTTPException(409, "Email already registered.")
        try:
            owner = db.users.insert_one(
                dict(
                    name=data.name,
                    email=email,
                    hashed_password=bcrypt.hashpw(pw, bcrypt.gensalt()).decode(),
                )
            ).inserted_id
        except DuplicateKeyError:
            raise HTTPException(409, "Email already registered.")
    else:
        row = db.users.find_one({"email": email}) or db.users.find_one(
            {"email": re.compile("^" + re.escape(email) + "$", re.IGNORECASE)}
        )
        if not row or not bcrypt.checkpw(pw[:72], row["hashed_password"].encode()):
            raise HTTPException(401, "Incorrect email or password.")
        owner = row["_id"]
    sid = secrets.token_urlsafe(32)
    db.sessions.insert_one(
        dict(
            _id=hashlib.sha256(sid.encode()).hexdigest(),
            owner=owner,
            expires=datetime.now(UTC) + timedelta(days=1),
        )
    )
    res.set_cookie(
        "sid", sid, httponly=True, secure=secure, samesite="lax", max_age=86400
    )
    return {"ok": True}


@app.post("/api/signup")
def signup(data: Signup, req: Request, res: Response):
    return auth(data, req, res, True)


@app.post("/api/login")
def login(data: Login, req: Request, res: Response):
    return auth(data, req, res, False)


@app.post("/api/logout")
def logout(req: Request, res: Response):
    db.sessions.delete_one({"_id": token(req)})
    res.delete_cookie("sid")
    return {"ok": True}


cap = int(os.getenv("DAILY_PROVIDER_CAP", "30"))


def day_key(uid, p):
    return datetime.now(UTC).date().isoformat() + ":" + uid + ":" + p


def usage(uid):
    return {
        p: (db.usage.find_one({"_id": day_key(uid, p)}) or {}).get("calls", 0)
        for p in ai.providers()
    }


def reserve(uid, p):
    if cap <= 0:
        return False
    try:
        db.usage.update_one(
            {
                "_id": day_key(uid, p),
                "$or": [{"calls": {"$lt": cap}}, {"calls": {"$exists": False}}],
            },
            {
                "$inc": {"calls": 1},
                "$setOnInsert": {
                    "owner": uid,
                    "expires": datetime.now(UTC) + timedelta(days=2),
                },
            },
            upsert=True,
        )
        return True
    except DuplicateKeyError:
        return False


def ask(*args):
    return ai.ask(*args, reserve=reserve)


@app.get("/api/me")
def me(uid: UID):
    row = db.users.find_one({"_id": ObjectId(uid)})
    return {
        k: row.get(k) for k in ("name", "email", "filename", "phone", "college")
    } | dict(
        roles=list(ROLE_SKILLS), providers=ai.providers(), usage=usage(uid), cap=cap
    )


class Contact(BaseModel):
    phone: str = Field(max_length=30)
    college: str = Field(max_length=160)
    model_config = {"extra": "forbid"}


@app.patch("/api/me")
def update_profile(data: Contact, uid: UID):
    phone = data.phone.strip()
    college = " ".join(data.college.split())
    if phone and (
        not re.fullmatch(r"\+?[0-9 ()-]+", phone)
        or not 7 <= len(re.sub(r"\D", "", phone)) <= 15
    ):
        raise HTTPException(
            422, "Enter a phone number with 7 to 15 digits, or leave it blank."
        )
    if college and len(college) < 2:
        raise HTTPException(422, "Enter a college name or leave it blank.")
    db.users.update_one(
        {"_id": ObjectId(uid)}, {"$set": {"phone": phone, "college": college}}
    )
    return me(uid)


@app.delete("/api/me")
def delete(uid: UID, data: Login, res: Response):
    limit(("delete", uid), 5)
    row = db.users.find_one({"_id": ObjectId(uid)})
    if row["email"].lower() != data.email.lower() or not bcrypt.checkpw(
        data.password.encode()[:72], row["hashed_password"].encode()
    ):
        raise HTTPException(403, "Check your password.")
    db.usage.delete_many({"owner": uid})
    db.sessions.delete_many({"owner": ObjectId(uid)})
    db.interview_reports.delete_many({"userId": uid})
    db.users.delete_one({"_id": ObjectId(uid)})
    with ai.lock:
        for k in list(ai.cache):
            if k[0] == uid:
                del ai.cache[k]
    res.delete_cookie("sid")
    return {"ok": True}


@app.post("/api/resume")
def upload(uid: UID, file: UploadFile):
    limit(("upload", uid), 6)
    raw = file.file.read(5242881)
    if len(raw) > 5242880:
        raise HTTPException(413, "Maximum file size is 5 MB.")
    try:
        stream = io.BytesIO(raw)
        if file.filename.lower().endswith(".pdf") and raw.startswith(b"%PDF"):
            pdf = PdfReader(stream)
            if len(pdf.pages) > 12:
                raise ValueError()
            text = "\n".join(page.extract_text() for page in pdf.pages)
        elif file.filename.lower().endswith(".docx"):
            with zipfile.ZipFile(stream) as z:
                if sum(i.file_size for i in z.infolist()) > 15000000:
                    raise ValueError()
            stream.seek(0)
            doc = Document(stream)
            text = "\n".join(
                [p.text for p in doc.paragraphs]
                + [c.text for t in doc.tables for r in t.rows for c in r.cells]
            )
        else:
            raise ValueError()
        if len(text.strip()) < 20 or len(text) > 50000:
            raise ValueError()
    except Exception:
        raise HTTPException(
            422,
            "Use a readable text PDF (up to 12 pages) or DOCX with 20–50,000 characters.",
        )
    db.users.update_one(
        {"_id": ObjectId(uid)},
        {"$set": {"resume": text, "filename": file.filename[:150]}},
    )
    return {"filename": file.filename[:150], "size": len(raw)}


@app.delete("/api/resume")
def remove(uid: UID):
    db.users.update_one(
        {"_id": ObjectId(uid)}, {"$unset": {"resume": "", "filename": ""}}
    )
    return {"ok": True}


def resume(uid):
    return db.users.find_one({"_id": ObjectId(uid)}).get("resume", "")


@app.post("/api/interview/upload-audio")
def audio(uid: UID, audio: UploadFile, preview: bool = False):
    limit(("preview" if preview else "speech", uid), 12 if preview else 20)
    return voice.transcribe(audio.file, preview)


class Metrics(BaseModel):
    windows: list[
        Annotated[
            list[Annotated[float, Field(ge=0, le=1)]],
            Field(min_length=30, max_length=30),
        ]
    ] = Field(default_factory=list, max_length=360)
    steadyPercentage: float | None = Field(None, ge=0, le=100)
    eyeContact: float = Field(ge=0, le=100)
    smilePercentage: float = Field(ge=0, le=100)
    speakingPercentage: float = Field(ge=0, le=100)
    blinkCount: int = Field(ge=0)
    headMovement: float = Field(ge=0, allow_inf_nan=False)


@app.get("/api/behavior/status")
def status(uid: UID):
    return {
        "classifier": voice.behavior_model()[0],
        "research": isinstance(voice.behavior_model()[1], dict),
    }


@app.post("/api/behavior/predict")
def behavior(data: "Metrics", uid: UID):
    limit(("behavior", uid), 20)
    return voice.predict(data.model_dump())


@app.post("/api/password")
def change(data: Login, uid: UID, new_password: str = Body()):
    limit(("pw", uid), 5)
    current = db.users.find_one({"_id": ObjectId(uid)})
    if not bcrypt.checkpw(
        data.password.encode()[:72], current["hashed_password"].encode()
    ):
        raise HTTPException(403, "Check your current password.")
    if not 8 <= len(new_password.encode()) <= 72:
        raise HTTPException(422, "Use 8 to 72 bytes.")
    db.users.update_one(
        {"_id": ObjectId(uid)},
        {
            "$set": {
                "hashed_password": bcrypt.hashpw(
                    new_password.encode(), bcrypt.gensalt()
                ).decode()
            }
        },
    )
    db.sessions.delete_many({"owner": ObjectId(uid)})
    return {"ok": True}


class Setup(BaseModel):
    role: str = Field(max_length=80)
    cloud: bool = False


class Scan(Setup):
    job: str = Field(max_length=8000, default="")
    tailor: bool = False


@app.post("/api/scan")
def scan(data: Scan, uid: UID):
    limit(("scan", uid), 12)
    text = resume(uid)
    if not text or data.role not in ROLE_SKILLS:
        raise HTTPException(422, "Upload a resume and select a role first.")
    result = analyze_resume(text, data.role)
    if data.cloud and not data.tailor:
        result["advice"] = ask(
            uid, ai.Advice, dict(role=data.role, resume=text[:10000], job=data.job)
        )
    if data.job.strip():
        result["match"] = match_resume(text, data.job, data.role)
        if data.tailor:
            draft = (
                ask(uid, ai.Draft, {"resume": text[:10000], "job": data.job})
                if data.cloud
                else None
            )
            skills = result["match"]["matched_skills"]
            lines = [
                line.strip()
                for line in text.splitlines()
                if len(line) > 35 and "@" not in line
            ]
            lines.sort(key=lambda line: -sum(s.lower() in line.lower() for s in skills))
            result["draft"] = draft or dict(
                source="local",
                summary="Relevant skills from your resume — "
                + (", ".join(skills) or "no exact skill matches"),
                bullets=lines[:5],
                technical_skills=skills,
                experience=[],
                projects=[],
                ats_keywords_added=skills,
            )
    from .feedback import action_plan

    target = result.get("match", result)
    target["plan"] = action_plan(text, data.role, target, data.job.strip())
    return result


class Start(Setup):
    count: int = Field(ge=3, le=10)
    level: Literal["Easy", "Medium", "Hard"]
    mode: Literal["Technical", "Mixed", "HR"]


@app.post("/api/start")
def start(data: Start, uid: UID):
    limit(("start", uid), 8)
    if data.role not in ROLE_SKILLS:
        raise HTTPException(422, "Select a role.")
    skills = [s for s in extract_skills(resume(uid)) if s in ROLE_SKILLS[data.role]]
    result = (
        ask(
            uid,
            ai.Questions,
            dict(data.model_dump(), skills=skills, resume=resume(uid)[:6000]),
            data.count,
        )
        if data.cloud
        else None
    )
    return result or dict(
        questions=practice.bank(data.role, data.level, data.mode, data.count, skills),
        source="local",
    )


class Timing(BaseModel):
    recordedMs: int = Field(gt=0, le=105000)
    speechMs: int = Field(ge=0, le=105000)


class Snippet(BaseModel):
    language: str = Field(max_length=30)
    code: str = Field(max_length=6000)


class Finish(Setup):
    timings: list[Timing | None] = Field(default_factory=list, max_length=10)
    snippets: list[Snippet] = Field(default_factory=list, max_length=10)
    metrics: Metrics | None = None
    eye: float | None = Field(None, ge=0, le=100)
    questions: list[
        Annotated[
            str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)
        ]
    ] = Field(min_length=1, max_length=10)
    answers: list[
        Annotated[
            str, StringConstraints(strip_whitespace=True, min_length=0, max_length=3000)
        ]
    ] = Field(min_length=1, max_length=10)
    key: str = Field(pattern=r"^[a-zA-Z0-9-]{10,64}$")


@app.post("/api/finish")
def finish(data: Finish, uid: UID):
    limit(("finish", uid), 8)
    n = len(data.questions)
    if data.timings and (
        len(data.timings) != n
        or any(t and t.speechMs > t.recordedMs for t in data.timings)
    ):
        raise HTTPException(422, "Invalid audio timing.")
    if len(data.answers) != n:
        raise HTTPException(422, "Complete every answer.")
    snippets = [s.model_dump() for s in data.snippets] or [
        dict(language="", code="") for _ in range(n)
    ]
    if len(snippets) != n or any(
        not a.strip() and not s["code"].strip() for a, s in zip(data.answers, snippets)
    ):
        raise HTTPException(
            422, "Enter an answer or a code snippet for every question."
        )
    rid = uid + "-" + data.key
    if db.interview_reports.find_one({"_id": rid}):
        return {"id": rid}
    review = (
        ask(
            uid,
            ai.Review,
            dict(
                role=data.role,
                questions=data.questions,
                answers=data.answers,
                snippets=snippets,
            ),
            n,
        )
        if data.cloud
        else None
    )
    if review:
        review["overallScore"] = round(
            (review["technicalScore"] + review["communicationScore"]) / 2
        )
    else:
        review = practice.local(data.answers)
        for i, snippet in enumerate(snippets):
            if snippet["code"].strip():
                review["feedback"][i] = (
                    "Code saved. Local mode cannot assess correctness. Explain the approach and test a boundary case."
                    if not data.answers[i]
                    else review["feedback"][i]
                    + " Check your code with a boundary case."
                )
    skills = extract_skills(resume(uid))
    mentioned = extract_skills(" ".join(data.answers))
    review["resumeAlignment"] = (
        round(100 * len(set(skills) & set(mentioned)) / len(mentioned))
        if mentioned and skills
        else None
    )
    review["interviewPresence"] = round(data.eye) if data.eye is not None else None
    review["interviewReadiness"] = (
        review.get("interviewReadiness") or review["improvements"][0]
    )
    camera = data.metrics.model_dump() if data.metrics else None
    # Preserve the original training feature definitions for the classifier only.
    state, prediction = voice.analyze(camera)
    if camera:
        windows = camera.pop("windows", [])
        if windows:
            camera["windowCount"] = len(windows)
        camera.pop("speakingPercentage", None)
    measured = [t for t in data.timings if t]
    total = sum(t.recordedMs for t in measured)
    speech = sum(t.speechMs for t in measured)
    row = dict(
        **review,
        snippets=snippets,
        behaviorSummary=camera,
        behaviorPrediction=prediction,
        classifierStatus=state,
        researchModel=isinstance(voice.behavior_model()[1], dict),
        audioSummary={
            "recordedMs": total,
            "speechMs": speech,
            "answers": len(measured),
            "percent": round(100 * speech / total, 1),
        }
        if total
        else None,
        role=data.role,
        userId=uid,
        questions=data.questions,
        answers=data.answers,
        createdAt=datetime.now(UTC),
    )
    db.interview_reports.update_one({"_id": rid}, {"$setOnInsert": row}, upsert=True)
    return {"id": rid}


@app.get("/api/history")
def history(uid: UID):
    rows = db.interview_reports.find(
        {"userId": uid},
        {
            "role": 1,
            "createdAt": 1,
            "overallScore": 1,
            "technicalScore": 1,
            "communicationScore": 1,
            "source": 1,
        },
    ).sort("createdAt", -1)
    return [
        dict(id=str(r["_id"]), **{k: v for k, v in r.items() if k != "_id"})
        for r in rows
    ]


@app.get("/api/history/{rid}")
def report(rid: str, uid: UID):
    r = db.interview_reports.find_one(
        {"userId": uid, "_id": ObjectId(rid) if ObjectId.is_valid(rid) else rid},
        {"_id": 0, "userId": 0},
    )
    if not r:
        raise HTTPException(404, "Report unavailable.")
    return r


for folder in ["assets", "models", "wasm"]:
    app.mount("/" + folder, StaticFiles(directory=dist / folder, check_dir=False))


@app.get("/{path:path}")
def spa(path: str):
    if path.startswith("api/"):
        raise HTTPException(404)
    return FileResponse(dist / "index.html")
