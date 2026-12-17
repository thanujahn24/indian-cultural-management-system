import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_DIR = PROJECT_ROOT / "Database"

sys.path.insert(0, str(DATABASE_DIR))

from database import connect_db, create_tables

create_tables()
import os
import sqlite3
import secrets
import hashlib
import hmac
from pathlib import Path

from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# -----------------------------
# APPLICATION SETUP
# -----------------------------

app = FastAPI(title="Indian Cultural Management System API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this to your frontend origin in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
if not UPLOAD_DIR.exists():
    UPLOAD_DIR.mkdir(parents=True)
app.mount(
    "/uploads",
    StaticFiles(directory=str(UPLOAD_DIR), check_dir=True),
    name="uploads"
)

DB_PATH = BASE_DIR / "icms.db"
security = HTTPBearer()

# Demo login sessions; these reset when the server restarts.
sessions = {}


def connect_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with connect_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER,
                phone TEXT,
                email TEXT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                activity TEXT
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                activity TEXT NOT NULL,
                filename TEXT NOT NULL,
                teacher_id INTEGER NOT NULL,
                FOREIGN KEY (teacher_id) REFERENCES users(id)
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                teacher_id INTEGER NOT NULL,
                activity TEXT,
                message TEXT NOT NULL,
                reply TEXT DEFAULT '',
                FOREIGN KEY (student_id) REFERENCES users(id),
                FOREIGN KEY (teacher_id) REFERENCES users(id)
            )
        """)


initialize_database()


# -----------------------------
# PASSWORD HELPERS
# -----------------------------

def hash_password(password):
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200000
    ).hex()
    return salt + "$" + hashed


def verify_password(password, stored):
    try:
        salt, old_hash = stored.split("$", 1)
        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            200000
        ).hex()
        return hmac.compare_digest(new_hash, old_hash)
    except ValueError:
        return False


# -----------------------------
# AUTHENTICATION
# -----------------------------

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token = credentials.credentials
    user_id = sessions.get(token)

    if not user_id:
        raise HTTPException(status_code=401, detail="Please log in again")

    with connect_db() as db:
        user = db.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()

    if not user:
        raise HTTPException(status_code=401, detail="Account not found")

    return dict(user)


class RegisterData(BaseModel):
    name: str
    age: int
    phone: str
    email: str
    username: str
    password: str
    role: str
    activity: str = ""


class LoginData(BaseModel):
    username: str
    password: str
    role: str


@app.post("/register")
def register(data: RegisterData):
    if data.role not in ["student", "teacher"]:
        raise HTTPException(status_code=400, detail="Invalid account type")

    if data.age < 5 or data.age > 100:
        raise HTTPException(status_code=400, detail="Invalid age")

    if len(data.phone) < 10:
        raise HTTPException(status_code=400, detail="Invalid phone number")

    if len(data.password) < 6:
        raise HTTPException(status_code=400, detail="Password is too short")

    if data.role == "teacher" and not data.activity:
        raise HTTPException(status_code=400, detail="Choose a teaching activity")

    try:
        with connect_db() as db:
            cursor = db.execute("""
                INSERT INTO users
                (name, age, phone, email, username, password_hash, role, activity)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.name,
                data.age,
                data.phone,
                data.email,
                data.username,
                hash_password(data.password),
                data.role,
                data.activity
            ))

            user_id = cursor.lastrowid

        return {"message": "Registration successful", "user_id": user_id}

    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Username already exists")


@app.post("/login")
def login(data: LoginData):
    with connect_db() as db:
        user = db.execute("""
            SELECT * FROM users
            WHERE username = ? AND role = ?
        """, (data.username, data.role)).fetchone()

    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect username or password")

    token = secrets.token_urlsafe(32)
    sessions[token] = user["id"]

    return {
    "access_token": token,
    "user": {
        "id": user["id"],
        "name": user["name"],
        "age": user["age"],
        "phone": user["phone"],
        "email": user["email"],
        "username": user["username"],
        "role": user["role"],
        "activity": user["activity"]
    }
}


# -----------------------------
# TEACHER LIST
# -----------------------------

@app.get("/teachers/{activity}")
def get_teachers(activity: str):
    with connect_db() as db:
        teachers = db.execute("""
            SELECT id, name, phone, email, username, activity
            FROM users
            WHERE role = 'teacher' AND activity = ?
        """, (activity,)).fetchall()

    return [dict(teacher) for teacher in teachers]


# -----------------------------
# VIDEO UPLOAD
# -----------------------------

@app.post("/videos/upload")
async def upload_video(
    title: str = Form(...),
    description: str = Form(""),
    activity: str = Form(...),
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user)
):
    if user["role"] != "teacher":
        raise HTTPException(status_code=403, detail="Teachers only")

    if not file.content_type or not file.content_type.startswith("video/"):
        raise HTTPException(status_code=400, detail="Select a video file")

    if file.size is not None and file.size > 50 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Video must be 50 MB or smaller")

    extension = Path(file.filename or "").suffix.lower()

    if extension not in [".mp4", ".webm", ".ogg", ".mov"]:
        raise HTTPException(status_code=400, detail="Unsupported video format")

    filename = secrets.token_hex(16) + extension
    destination = UPLOAD_DIR / filename

    size = 0

    try:
        with destination.open("wb") as output:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break

                size += len(chunk)

                if size > 50 * 1024 * 1024:
                    raise HTTPException(status_code=413, detail="Video is too large")

                output.write(chunk)

        with connect_db() as db:
            cursor = db.execute("""
                INSERT INTO videos
                (title, description, activity, filename, teacher_id)
                VALUES (?, ?, ?, ?, ?)
            """, (
                title,
                description,
                activity,
                filename,
                user["id"]
            ))

            video_id = cursor.lastrowid

        return {
            "message": "Video uploaded successfully",
            "video_id": video_id,
            "video_url": f"/uploads/{filename}"
        }

    except Exception:
        destination.unlink(missing_ok=True)
        raise

    finally:
        await file.close()


@app.get("/videos/{activity}")
def get_videos(activity: str):
    with connect_db() as db:
        videos = db.execute("""
            SELECT videos.id, videos.title, videos.description,
                   videos.activity, videos.filename,
                   users.name AS teacher_name
            FROM videos
            JOIN users ON videos.teacher_id = users.id
            WHERE videos.activity = ?
        """, (activity,)).fetchall()

    return [
        {
            **dict(video),
            "video_url": f"/uploads/{video['filename']}"
        }
        for video in videos
    ]


# -----------------------------
# STUDENT MESSAGES
# -----------------------------

class MessageData(BaseModel):
    teacher_id: int
    activity: str
    message: str = Field(min_length=1, max_length=2000)


class ReplyData(BaseModel):
    reply: str = Field(min_length=1, max_length=2000)


@app.post("/messages")
def send_message(
    data: MessageData,
    user: dict = Depends(get_current_user)
):
    if user["role"] != "student":
        raise HTTPException(status_code=403, detail="Students only")

    with connect_db() as db:
        teacher = db.execute("""
            SELECT id FROM users
            WHERE id = ? AND role = 'teacher'
        """, (data.teacher_id,)).fetchone()

        if not teacher:
            raise HTTPException(status_code=404, detail="Teacher not found")

        cursor = db.execute("""
            INSERT INTO messages
            (student_id, teacher_id, activity, message)
            VALUES (?, ?, ?, ?)
        """, (
            user["id"],
            data.teacher_id,
            data.activity,
            data.message
        ))

        return {"message": "Message sent", "message_id": cursor.lastrowid}


@app.get("/messages")
def get_messages(user: dict = Depends(get_current_user)):
    with connect_db() as db:
        if user["role"] == "teacher":
            rows = db.execute("""
                SELECT messages.*, users.name AS student_name
                FROM messages
                JOIN users ON messages.student_id = users.id
                WHERE messages.teacher_id = ?
                ORDER BY messages.id DESC
            """, (user["id"],)).fetchall()
        else:
            rows = db.execute("""
                SELECT messages.*, users.name AS teacher_name
                FROM messages
                JOIN users ON messages.teacher_id = users.id
                WHERE messages.student_id = ?
                ORDER BY messages.id DESC
            """, (user["id"],)).fetchall()

    return [dict(row) for row in rows]


@app.post("/messages/{message_id}/reply")
def reply_to_message(
    message_id: int,
    data: ReplyData,
    user: dict = Depends(get_current_user)
):
    if user["role"] != "teacher":
        raise HTTPException(status_code=403, detail="Teachers only")

    with connect_db() as db:
        cursor = db.execute("""
            UPDATE messages
            SET reply = ?
            WHERE id = ? AND teacher_id = ?
        """, (data.reply, message_id, user["id"]))

        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Message not found")

    return {"message": "Reply sent successfully"}


@app.get("/")
def home():
    return {
        "message": "Indian Cultural Management System Backend is running!"
    }
