from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from getpass import getpass
import sqlite3, os, uuid

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-this-secret-key")
DATABASE = os.path.join(os.path.dirname(__file__), "database.db")

def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection

def init_db():
    connection = get_db()
    connection.execute("""
        CREATE TABLE IF NOT EXISTS staff (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL)""")

    connection.execute("""
        CREATE TABLE IF NOT EXISTS support_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            staff_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT NOT NULL DEFAULT 'Not Seen',
            priority TEXT NOT NULL DEFAULT 'Medium',
            public_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (staff_id) REFERENCES staff(id))""")

    columns = [row["name"] for row in connection.execute("PRAGMA table_info(support_requests)").fetchall()]

    if "priority" not in columns:
        connection.execute("""
            ALTER TABLE support_requests
            ADD COLUMN priority TEXT NOT NULL DEFAULT 'Medium'""")

    if "public_id" not in columns:
        connection.execute("""
            ALTER TABLE support_requests ADD COLUMN public_id TEXT""")

    if "completed_by" not in columns:
        connection.execute("""
            ALTER TABLE support_requests ADD COLUMN completed_by INTEGER""")

    if "completed_at" not in columns:
        connection.execute("""
            ALTER TABLE support_requests ADD COLUMN completed_at TIMESTAMP""")

    requests = connection.execute("""
        SELECT id FROM support_requests
        WHERE public_id IS NULL""").fetchall()

    for request in requests:
        connection.execute("""
            UPDATE support_requests
            SET public_id = ?
            WHERE id = ?""", (uuid.uuid4().hex.upper(), request["id"]))

    connection.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT NOT NULL)""")

    connection.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            summary TEXT NOT NULL,
            content TEXT NOT NULL,
            category_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES knowledge_categories(id),
            UNIQUE (title, category_id))""")

    categories = [
        ("Connection issues", "Contains solutions for connection issues. These issues include connecting to the work building's router, overall router problems, and problems with connecting to calls, servers, and other devices."),
        ("Hardware issues", "Contains solutions for hardware issues. These issues include printers not working correctly, broken monitors, and computer faults."),
        ("Account and security issues", "Contains solutions for account and security issues. These issues include login problems, forgotten passwords, and permission problems."),
        ("Software issues", "Contains solutions for software issues. These issues include applications not running on given hardware, errors during tests, and software not opening properly.")
    ]

    connection.executemany("""
        INSERT OR IGNORE INTO knowledge_categories (name, description)
        VALUES (?, ?)""", categories)

    articles = [
        (
            "Unable to connect to the work Wi-Fi",
            "This is placeholder text so it isn't actually good info sorry lolol",
            "Even more placeholder text yayayayayayay",
            "Connection issues"
        ),
        (
            "Slow or unstable internet connection",
            "This is placeholder text so it isn't actually good info sorry lolol",
            "Even more placeholder text yayayayayayay",
            "Connection issues"
        ),
        (
            "Printer is not responding",
            "This is placeholder text so it isn't actually good info sorry lolol",
            "Even more placeholder text yayayayayayay",
            "Hardware issues"
        ),
        (
            "Monitor is displaying a blank screen",
            "This is placeholder text so it isn't actually good info sorry lolol",
            "Even more placeholder text yayayayayayay",
            "Hardware issues"
        ),
        (
            "Unable to log into a staff account",
            "This is placeholder text so it isn't actually good info sorry lolol",
            "Even more placeholder text yayayayayayay",
            "Account and security issues"
        ),
        (
            "Requesting access to a restricted folder",
            "This is placeholder text so it isn't actually good info sorry lolol",
            "Even more placeholder text yayayayayayay",
            "Account and security issues"
        ),
        (
            "Application refuses to open",
            "This is placeholder text so it isn't actually good info sorry lolol",
            "Even more placeholder text yayayayayayay",
            "Software issues"
        ),
        (
            "Application keeps freezing",
            "This is placeholder text so it isn't actually good info sorry lolol",
            "Even more placeholder text yayayayayayay",
            "Software issues"
        )
    ]

    for title, summary, content, category in articles:
        connection.execute("""
            INSERT OR IGNORE INTO knowledge_articles
            (title, summary, content, category_id)
            SELECT ?, ?, ?, id
            FROM knowledge_categories
            WHERE name = ?""", (title, summary, content, category))

    connection.commit()
    connection.close()

@app.cli.command("create_user")
def create_user():
    username = input("Enter staff username: ")

    if not username:
        print("Username cannot be empty. Please try again.")
        return

    password = getpass("Enter password: ")
    confirm_password = getpass("Confirm password: ")

    if not password:
        print("Password cannot be empty. Please try again.")
        return

    if password != confirm_password:
        print("Passwords do not match. Please try again.")
        return

    hashed_password = generate_password_hash(password)
    user_role = input("Enter staff role: ")

    if not user_role:
        print("Their role cannot be empty. Please try again.")
        return

    if user_role.lower() == "tier 1" or user_role.lower() == "tier1" or user_role.lower() == "t1":
        user_role = "Tier 1"

    elif user_role.lower() == "tier 2" or user_role.lower() == "tier2" or user_role.lower() == "t2":
        user_role = "Tier 2"

    elif user_role.lower() == "tier 3" or user_role.lower() == "tier3" or user_role.lower() == "t3":
        user_role = "Tier 3"

    elif user_role.lower() == "manager":
        user_role = "Manager"

    else:
        print("That role does not exist. Please try again.")
        return

    connection = get_db()

    try:
        connection.execute("INSERT INTO staff (username, password, role) VALUES (?, ?, ?)", (username, hashed_password, user_role))
        connection.commit()
        print("Staff account created successfully!")

    except sqlite3.IntegrityError:
        print("That username already exists.")

    finally:
        connection.close()

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        connection = get_db()
        user = connection.execute("SELECT * FROM staff WHERE username = ?", (username,)).fetchone()

        connection.close()
        
        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))

        else:
            flash("Incorrect username or password.", "error")
    return render_template("login.html")

@app.context_processor
def inject_user_role():
    return dict(user_role=session.get("role"))

@app.route("/dashboard")
@login_required
def dashboard():
    connection = get_db()

    active_requests = connection.execute("""
        SELECT COUNT(*) FROM support_requests
        WHERE staff_id = ?
        AND status != 'Completed'""", (session["user_id"],)).fetchone()[0]

    not_seen = connection.execute("""
        SELECT COUNT(*) FROM support_requests
        WHERE staff_id = ?
        AND status == 'Not Seen'""", (session["user_id"],)).fetchone()[0]

    connection.close()
    return render_template("dashboard.html", username=session["username"], active_requests=active_requests, not_seen=not_seen)

@app.route("/support", methods=["GET", "POST"])
@login_required
def support():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        priority = request.form.get("priority", "")

        if not title or not description:
            flash("Please complete all fields.", "error")
            return redirect(url_for("support"))

        if len(title) > 50:
            flash("The title must be 50 characters or under.", "error")
            return redirect(url_for("support"))

        public_id = uuid.uuid4().hex.upper()
        connection = get_db()

        connection.execute("""
            INSERT INTO support_requests
            (staff_id, title, description, status, priority, public_id)
            VALUES (?, ?, ?, 'Not Seen', ?, ?)""", (session["user_id"], title, description, priority, public_id))

        connection.commit()
        connection.close()

        flash("Your support request has been created!", "success")
        return redirect(url_for("support"))

    connection = get_db()

    active_requests = connection.execute("""
        SELECT COUNT(*) FROM support_requests
        WHERE staff_id = ?
        AND status != 'Completed'""", (session["user_id"],)).fetchone()[0]

    not_seen = connection.execute("""
        SELECT COUNT(*) FROM support_requests
        WHERE staff_id = ?
        AND status == 'Not Seen'""", (session["user_id"],)).fetchone()[0]

    recent_requests = connection.execute("""
        SELECT * FROM support_requests
        WHERE staff_id = ?
        AND status != 'Completed'
        ORDER BY created_at DESC, id DESC""", (session["user_id"],)).fetchall()

    archived_requests = connection.execute("""
        SELECT * FROM support_requests
        WHERE staff_id = ?
        AND status = 'Completed'
        ORDER BY created_at DESC, id DESC""", (session["user_id"],)).fetchall()

    connection.close()
    return render_template("support.html", username=session["username"], active_requests=active_requests, not_seen=not_seen, recent_requests=recent_requests, archived_requests=archived_requests)

@app.route("/manage-requests")
@login_required
def manage_requests():
    if session.get("role") != "Tier 3":
        return redirect(url_for("dashboard"))

    connection = get_db()

    active_requests = connection.execute("""
        SELECT COUNT(*) FROM support_requests
        WHERE status != 'Completed'""").fetchone()[0]

    not_seen = connection.execute("""
        SELECT COUNT(*) FROM support_requests
        WHERE status = 'Not Seen'""").fetchone()[0]

    requests = connection.execute("""
        SELECT support_requests.*, staff.username
        FROM support_requests
        JOIN staff ON support_requests.staff_id = staff.id
        WHERE support_requests.status != 'Completed'
        ORDER BY
            CASE support_requests.priority
                WHEN 'High' THEN 1
                WHEN 'Medium' THEN 2
                WHEN 'Low' THEN 3
            END,
            support_requests.created_at ASC""").fetchall()

    archived_requests = connection.execute("""
        SELECT support_requests.*, staff.username
        FROM support_requests
        JOIN staff ON support_requests.staff_id = staff.id
        WHERE support_requests.status = 'Completed'
        ORDER BY support_requests.created_at DESC, support_requests.id DESC""").fetchall()

    connection.close()
    return render_template("manage_requests.html", active_requests=active_requests, not_seen=not_seen, requests=requests, archived_requests=archived_requests)

@app.route("/manage-request/<int:request_id>", methods=["POST"])
@login_required
def update_request(request_id):
    if session.get("role") != "Tier 3":
        return redirect(url_for("dashboard"))

    status = request.form.get("status", "")
    connection = get_db()

    if status == "Completed":
        result = connection.execute("""
            UPDATE support_requests
            SET status = ?, completed_by = ?, completed_at = CURRENT_TIMESTAMP
            WHERE id = ?""", (status, session["user_id"], request_id))

    else:
        result = connection.execute("""
            UPDATE support_requests
            SET status = ?, completed_by = NULL, completed_at = NULL
            WHERE id = ?""", (status, request_id))

    connection.commit()
    connection.close()

    if result.rowcount == 0:
        flash("Support request not found.", "error")
    else:
        flash("Support request updated successfully!", "success")
    return redirect(url_for("manage_requests"))

@app.route("/knowledge-base")
@login_required
def knowledge_base():
    search_term = request.args.get("search", "").strip()
    category_id = request.args.get("category", type=int)
    article_id = request.args.get("article", type=int)
    connection = get_db()

    categories = connection.execute("""
        SELECT * FROM knowledge_categories
        ORDER BY id""").fetchall()

    articles = []
    selected_category = None
    selected_article = None

    if article_id:
        selected_article = connection.execute("""
            SELECT knowledge_articles.*, knowledge_categories.name AS category
            FROM knowledge_articles
            JOIN knowledge_categories
            ON knowledge_articles.category_id = knowledge_categories.id
            WHERE knowledge_articles.id = ?""", (article_id,)).fetchone()

    elif search_term:
        articles = connection.execute("""
            SELECT knowledge_articles.*, knowledge_categories.name AS category
            FROM knowledge_articles
            JOIN knowledge_categories
            ON knowledge_articles.category_id = knowledge_categories.id
            WHERE knowledge_articles.title LIKE ?
            OR knowledge_articles.summary LIKE ?
            OR knowledge_articles.content LIKE ?
            ORDER BY knowledge_articles.title""", (f"%{search_term}%", f"%{search_term}%", f"%{search_term}%")).fetchall()

    elif category_id:
        selected_category = connection.execute("""
            SELECT * FROM knowledge_categories
            WHERE id = ?""", (category_id,)).fetchone()

        if selected_category:
            articles = connection.execute("""
                SELECT knowledge_articles.*, knowledge_categories.name AS category
                FROM knowledge_articles
                JOIN knowledge_categories
                ON knowledge_articles.category_id = knowledge_categories.id
                WHERE knowledge_articles.category_id = ?
                ORDER BY knowledge_articles.title""", (category_id,)).fetchall()

    connection.close()
    modal_open = bool(search_term or category_id or article_id)
    return render_template("knowledge_base.html", categories=categories, articles=articles, search_term=search_term, selected_category=selected_category, selected_article=selected_article, category_id=category_id, modal_open=modal_open)

@app.route("/job-progression")
@login_required
def job_progression():
    if session.get("role") != "Manager":
        return redirect(url_for("dashboard"))

    search = request.args.get("search", "").strip()
    connection = get_db()

    completed = connection.execute("""
        SELECT COUNT(*) FROM support_requests
        WHERE status = 'Completed'""").fetchone()[0]

    in_progress = connection.execute("""
        SELECT COUNT(*) FROM support_requests
        WHERE status = 'In Progress'""").fetchone()[0]

    not_seen = connection.execute("""
        SELECT COUNT(*) FROM support_requests
        WHERE status = 'Not Seen'""").fetchone()[0]

    top_staff = connection.execute("""
        SELECT staff.username, COUNT(*) AS completed_count
        FROM support_requests
        JOIN staff ON support_requests.completed_by = staff.id
        WHERE date(support_requests.completed_at) = date('now')
        GROUP BY staff.id
        ORDER BY completed_count DESC, staff.username
        LIMIT 3""").fetchall()

    selected_staff = None

    if search:
        selected_staff = connection.execute("""
            SELECT staff.username, COUNT(support_requests.id) AS completed_count
            FROM staff
            LEFT JOIN support_requests
            ON staff.id = support_requests.completed_by
            AND support_requests.status = 'Completed'
            WHERE staff.username = ? COLLATE NOCASE
            AND staff.role = 'Tier 3'
            GROUP BY staff.id""", (search,)).fetchone()

    connection.close()
    return render_template("job_progression.html", completed=completed, in_progress=in_progress, not_seen=not_seen, top_staff=top_staff, search=search, selected_staff=selected_staff)

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))

init_db()

if __name__ == "__main__":
    app.run(debug=True)