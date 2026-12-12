import sqlite3
import os
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "futureverse.db")


def get_db_connection():
    """Create and return a SQLite connection with Row factory enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Initialize database tables and seed default buildings, technologies, and admin user."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Building catalog table (admin can manage these)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS building_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key_name TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            icon TEXT NOT NULL,
            cost INTEGER NOT NULL,
            population_bonus INTEGER NOT NULL DEFAULT 0,
            green_bonus INTEGER NOT NULL DEFAULT 0,
            pollution_delta INTEGER NOT NULL DEFAULT 0,
            energy_delta INTEGER NOT NULL DEFAULT 0,
            water_delta INTEGER NOT NULL DEFAULT 0,
            description TEXT NOT NULL
        )
    """)

    # Saved cities table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            city_name TEXT NOT NULL,
            budget INTEGER NOT NULL DEFAULT 100000,
            population INTEGER NOT NULL DEFAULT 1000,
            total_buildings INTEGER NOT NULL DEFAULT 0,
            green_coverage INTEGER NOT NULL DEFAULT 30,
            pollution_level INTEGER NOT NULL DEFAULT 25,
            energy_production INTEGER NOT NULL DEFAULT 50,
            water_availability INTEGER NOT NULL DEFAULT 75,
            environment_score INTEGER NOT NULL DEFAULT 70,
            development_score INTEGER NOT NULL DEFAULT 40,
            selected_year INTEGER NOT NULL DEFAULT 2026,
            buildings_json TEXT NOT NULL DEFAULT '{}',
            technologies_json TEXT NOT NULL DEFAULT '[]',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
    """)

    # City development history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS city_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            action_summary TEXT NOT NULL,
            population INTEGER NOT NULL,
            budget INTEGER NOT NULL,
            development_score INTEGER NOT NULL,
            environment_score INTEGER NOT NULL,
            recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (city_id) REFERENCES cities (id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
    """)

    # Seed default building types if empty
    cursor.execute("SELECT COUNT(*) FROM building_types")
    if cursor.fetchone()[0] == 0:
        default_buildings = [
            ("house", "Eco House", "🏠", 5000, 120, 2, 1, -2, -2, "Modern energy-efficient residential home."),
            ("skyscraper", "Neo Skyscraper", "🏙️", 20000, 600, 0, 6, -8, -6, "High-density vertical living & commercial tower."),
            ("hospital", "BioMed Hospital", "🏥", 15000, 150, 1, 2, -5, -4, "Advanced healthcare center with AI diagnostics."),
            ("school", "Future Academy", "🏫", 10000, 100, 2, 1, -3, -2, "Smart STEM & sustainability learning hub."),
            ("mall", "Holo Mall", "🛍️", 18000, 200, 0, 5, -7, -5, "Interactive AR/VR shopping & entertainment plaza."),
            ("park", "Bio Park", "🌳", 4000, 30, 10, -8, 0, -1, "Lush urban forest that purifies air and boosts happiness."),
            ("solar_plant", "Solar Power Plant", "☀️", 16000, 20, 4, -5, 25, -1, "Clean photovoltaic array powering the city grid."),
            ("road", "Smart Road", "🛣️", 3000, 40, -1, 3, -1, 0, "Sensor-equipped roadway for autonomous transit.")
        ]
        cursor.executemany("""
            INSERT INTO building_types
            (key_name, name, icon, cost, population_bonus, green_bonus, pollution_delta, energy_delta, water_delta, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, default_buildings)

    # Seed default admin user if not exists
    cursor.execute("SELECT id FROM users WHERE username = ?", ("admin",))
    if cursor.fetchone() is None:
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, role)
            VALUES (?, ?, ?, ?)
        """, ("admin", "admin@futureverse.local", generate_password_hash("admin123"), "admin"))

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully at:", DB_PATH)
