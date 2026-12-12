import json
import os
import re
from functools import wraps
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    jsonify,
    flash,
)
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_connection, init_db

app = Flask(__name__)
app.secret_key = os.environ.get("FUTUREVERSE_SECRET_KEY", "futureverse-dev-secret-key-2026")

# Ensure database is initialized on startup
init_db()

FUTURE_TECHNOLOGIES = [
    {
        "key": "flying_cars",
        "name": "Flying Cars",
        "icon": "🛸",
        "cost": 25000,
        "desc": "Autonomous aerial transit reducing ground congestion.",
        "effects": {"pollution": -5, "development": 10, "energy": -5},
    },
    {
        "key": "smart_traffic",
        "name": "Smart Traffic Lights",
        "icon": "🚦",
        "cost": 12000,
        "desc": "AI-synced intersections that cut idle emissions.",
        "effects": {"pollution": -6, "development": 6, "energy": -2},
    },
    {
        "key": "ai_robots",
        "name": "AI Robots",
        "icon": "🤖",
        "cost": 30000,
        "desc": "Automated maintenance, waste sorting, and civic care.",
        "effects": {"pollution": -4, "development": 12, "green": 3},
    },
    {
        "key": "solar_energy",
        "name": "Solar Energy Grid",
        "icon": "⚡",
        "cost": 22000,
        "desc": "City-wide smart solar microgrids and storage.",
        "effects": {"pollution": -10, "energy": 20, "development": 8},
    },
    {
        "key": "electric_vehicles",
        "name": "Electric Vehicles",
        "icon": "🔋",
        "cost": 18000,
        "desc": "Zero-tailpipe-emission public and private fleets.",
        "effects": {"pollution": -12, "development": 7, "energy": -4},
    },
    {
        "key": "smart_homes",
        "name": "Smart Homes",
        "icon": "🏡",
        "cost": 15000,
        "desc": "IoT climate & water optimization for every household.",
        "effects": {"water": 8, "energy": 6, "development": 7},
    },
]

VALID_YEARS = [2026, 2030, 2040, 2050, 2075, 2100]


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            if request.is_json or request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required."}), 401
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in as admin.", "warning")
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            flash("Admin access required.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated


def clamp(val, low=0, high=100):
    return max(low, min(high, int(val)))


def is_valid_email(email):
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email or ""))


# ---------------------------------------------------------------------------
# Page Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        if len(username) < 3 or len(username) > 30:
            flash("Username must be between 3 and 30 characters.", "danger")
            return render_template("register.html")
        if not is_valid_email(email):
            flash("Please enter a valid email address.", "danger")
            return render_template("register.html")
        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "danger")
            return render_template("register.html")
        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")

        conn = get_db_connection()
        try:
            existing = conn.execute(
                "SELECT id FROM users WHERE username = ? OR email = ?",
                (username, email),
            ).fetchone()
            if existing:
                flash("Username or email is already registered.", "danger")
                return render_template("register.html")

            conn.execute(
                "INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, 'user')",
                (username, email, generate_password_hash(password)),
            )
            conn.commit()
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))
        except Exception as e:
            flash(f"Registration error: {str(e)}", "danger")
        finally:
            conn.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        if not username or not password:
            flash("Both username and password are required.", "danger")
            return render_template("login.html")

        conn = get_db_connection()
        try:
            user = conn.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["role"] = user["role"]
                flash(f"Welcome back, {user['username']}!", "success")
                if user["role"] == "admin":
                    return redirect(url_for("admin_dashboard"))
                return redirect(url_for("dashboard"))
            flash("Invalid username or password.", "danger")
        finally:
            conn.close()

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db_connection()
    try:
        buildings = conn.execute("SELECT * FROM building_types ORDER BY id ASC").fetchall()
        user_cities = conn.execute(
            "SELECT id, city_name, population, development_score, updated_at FROM cities WHERE user_id = ? ORDER BY updated_at DESC",
            (session["user_id"],),
        ).fetchall()
    finally:
        conn.close()

    return render_template(
        "dashboard.html",
        buildings=[dict(b) for b in buildings],
        technologies=FUTURE_TECHNOLOGIES,
        years=VALID_YEARS,
        user_cities=[dict(c) for c in user_cities],
    )


@app.route("/history")
@login_required
def history():
    conn = get_db_connection()
    try:
        rows = conn.execute(
            """
            SELECT h.*, c.city_name
            FROM city_history h
            JOIN cities c ON h.city_id = c.id
            WHERE h.user_id = ?
            ORDER BY h.recorded_at DESC
            LIMIT 100
            """,
            (session["user_id"],),
        ).fetchall()
    finally:
        conn.close()
    return render_template("history.html", history_rows=[dict(r) for r in rows])


@app.route("/admin")
@admin_required
def admin_dashboard():
    conn = get_db_connection()
    try:
        users = conn.execute(
            "SELECT id, username, email, role, created_at FROM users ORDER BY id DESC"
        ).fetchall()
        cities = conn.execute(
            """
            SELECT c.*, u.username
            FROM cities c
            JOIN users u ON c.user_id = u.id
            ORDER BY c.updated_at DESC
            """
        ).fetchall()
        buildings = conn.execute("SELECT * FROM building_types ORDER BY id ASC").fetchall()

        stats = conn.execute(
            """
            SELECT
                COUNT(*) AS total_cities,
                COALESCE(SUM(population), 0) AS total_population,
                COALESCE(AVG(development_score), 0) AS avg_dev_score,
                COALESCE(AVG(environment_score), 0) AS avg_env_score
            FROM cities
            """
        ).fetchone()
    finally:
        conn.close()

    return render_template(
        "admin.html",
        users=[dict(u) for u in users],
        cities=[dict(c) for c in cities],
        buildings=[dict(b) for b in buildings],
        stats=dict(stats) if stats else {},
    )


# ---------------------------------------------------------------------------
# City Simulation API Routes
# ---------------------------------------------------------------------------

@app.route("/api/city/save", methods=["POST"])
@login_required
def api_save_city():
    data = request.get_json(silent=True) or {}
    city_name = (data.get("city_name") or "").strip()
    if not city_name or len(city_name) > 50:
        return jsonify({"error": "City name must be between 1 and 50 characters."}), 400

    try:
        city_id = data.get("city_id")
        budget = max(0, int(data.get("budget", 100000)))
        population = max(0, int(data.get("population", 1000)))
        total_buildings = max(0, int(data.get("total_buildings", 0)))
        green_coverage = clamp(data.get("green_coverage", 30))
        pollution_level = clamp(data.get("pollution_level", 25))
        energy_production = clamp(data.get("energy_production", 50))
        water_availability = clamp(data.get("water_availability", 75))
        environment_score = clamp(data.get("environment_score", 70))
        development_score = clamp(data.get("development_score", 40))
        selected_year = int(data.get("selected_year", 2026))
        if selected_year not in VALID_YEARS:
            selected_year = 2026
        buildings_json = json.dumps(data.get("buildings", {}))
        technologies_json = json.dumps(data.get("technologies", []))
        action_summary = (data.get("action_summary") or "Saved city state")[:120]
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid numeric values in city payload."}), 400

    conn = get_db_connection()
    try:
        if city_id:
            existing = conn.execute(
                "SELECT id FROM cities WHERE id = ? AND user_id = ?",
                (city_id, session["user_id"]),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE cities
                    SET city_name = ?, budget = ?, population = ?, total_buildings = ?,
                        green_coverage = ?, pollution_level = ?, energy_production = ?,
                        water_availability = ?, environment_score = ?, development_score = ?,
                        selected_year = ?, buildings_json = ?, technologies_json = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        city_name, budget, population, total_buildings,
                        green_coverage, pollution_level, energy_production,
                        water_availability, environment_score, development_score,
                        selected_year, buildings_json, technologies_json,
                        city_id, session["user_id"],
                    ),
                )
                saved_id = city_id
            else:
                city_id = None

        if not city_id:
            cursor = conn.execute(
                """
                INSERT INTO cities (
                    user_id, city_name, budget, population, total_buildings,
                    green_coverage, pollution_level, energy_production,
                    water_availability, environment_score, development_score,
                    selected_year, buildings_json, technologies_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session["user_id"], city_name, budget, population, total_buildings,
                    green_coverage, pollution_level, energy_production,
                    water_availability, environment_score, development_score,
                    selected_year, buildings_json, technologies_json,
                ),
            )
            saved_id = cursor.lastrowid

        conn.execute(
            """
            INSERT INTO city_history (
                city_id, user_id, action_summary, population, budget, development_score, environment_score
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                saved_id, session["user_id"], action_summary,
                population, budget, development_score, environment_score,
            ),
        )
        conn.commit()
        return jsonify({"message": "City saved successfully!", "city_id": saved_id})
    except Exception as e:
        return jsonify({"error": f"Database error: {str(e)}"}), 500
    finally:
        conn.close()


@app.route("/api/city/load/<int:city_id>", methods=["GET"])
@login_required
def api_load_city(city_id):
    conn = get_db_connection()
    try:
        city = conn.execute(
            "SELECT * FROM cities WHERE id = ? AND user_id = ?",
            (city_id, session["user_id"]),
        ).fetchone()
        if not city:
            return jsonify({"error": "City not found."}), 404
        result = dict(city)
        result["buildings"] = json.loads(result.pop("buildings_json", "{}") or "{}")
        result["technologies"] = json.loads(result.pop("technologies_json", "[]") or "[]")
        return jsonify(result)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Admin API Routes
# ---------------------------------------------------------------------------

@app.route("/admin/buildings/add", methods=["POST"])
@admin_required
def admin_add_building():
    key_name = (request.form.get("key_name") or "").strip().lower().replace(" ", "_")
    name = (request.form.get("name") or "").strip()
    icon = (request.form.get("icon") or "🏢").strip()
    description = (request.form.get("description") or "Custom futuristic building.").strip()

    try:
        cost = max(100, int(request.form.get("cost", 5000)))
        population_bonus = int(request.form.get("population_bonus", 50))
        green_bonus = int(request.form.get("green_bonus", 0))
        pollution_delta = int(request.form.get("pollution_delta", 0))
        energy_delta = int(request.form.get("energy_delta", 0))
        water_delta = int(request.form.get("water_delta", 0))
    except ValueError:
        flash("Numeric fields must be valid integers.", "danger")
        return redirect(url_for("admin_dashboard"))

    if not key_name or not name:
        flash("Building key and name are required.", "danger")
        return redirect(url_for("admin_dashboard"))

    conn = get_db_connection()
    try:
        conn.execute(
            """
            INSERT INTO building_types
            (key_name, name, icon, cost, population_bonus, green_bonus, pollution_delta, energy_delta, water_delta, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (key_name, name, icon, cost, population_bonus, green_bonus, pollution_delta, energy_delta, water_delta, description),
        )
        conn.commit()
        flash(f"Added building '{name}' successfully!", "success")
    except Exception as e:
        flash(f"Could not add building: {str(e)}", "danger")
    finally:
        conn.close()

    return redirect(url_for("admin_dashboard"))


@app.route("/admin/buildings/delete/<int:building_id>", methods=["POST"])
@admin_required
def admin_delete_building(building_id):
    conn = get_db_connection()
    try:
        conn.execute("DELETE FROM building_types WHERE id = ?", (building_id,))
        conn.commit()
        flash("Building removed from catalog.", "info")
    finally:
        conn.close()
    return redirect(url_for("admin_dashboard"))


# ---------------------------------------------------------------------------
# Error Handlers
# ---------------------------------------------------------------------------

@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(error):
    return render_template("500.html"), 500


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
