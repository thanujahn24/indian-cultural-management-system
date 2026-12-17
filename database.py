
import sqlite3
from pathlib import Path

# Database location
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "icms.db"


# Connect to database
def connect_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# Create all tables
def create_tables():

    connection = connect_db()
    cursor = connection.cursor()

    # STUDENT AND TEACHER TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER NOT NULL,
            phone TEXT NOT NULL,
            email TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            activity TEXT
        )
    """)

    # CULTURAL ACTIVITIES TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            activity_name TEXT UNIQUE NOT NULL,
            description TEXT
        )
    """)

    # VIDEOS TABLE
    cursor.execute("""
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

    # MESSAGES TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            teacher_id INTEGER NOT NULL,
            activity TEXT,
            message TEXT NOT NULL,
            reply TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES users(id),
            FOREIGN KEY (teacher_id) REFERENCES users(id)
        )
    """)

    # Insert cultural activities
    activities = [
        ("Kathputli", "Traditional Rajasthani puppet art"),
        ("Bharatanatyam", "Classical dance of Tamil Nadu"),
        ("Kathak", "Classical dance of North India"),
        ("Kuchipudi", "Classical dance of Andhra Pradesh"),
        ("Odissi", "Classical dance of Odisha"),
        ("Bhangra", "Folk dance of Punjab"),
        ("Garba", "Folk dance of Gujarat"),
        ("Rangoli", "Traditional Indian floor art"),
        ("Madhubani Painting", "Traditional folk painting of Bihar"),
        ("Pottery", "Traditional clay art"),
        ("Warli Painting", "Tribal art of Maharashtra")
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO activities
        (activity_name, description)
        VALUES (?, ?)
    """, activities)

    connection.commit()
    connection.close()

    print("ICMS Database Created Successfully!")


# Run directly to create database
if __name__ == "__main__":
    create_tables()
