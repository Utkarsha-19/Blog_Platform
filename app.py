from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
import sqlite3, os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
DB_PATH = os.path.join(os.path.dirname(__file__), "blog.db")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            category TEXT DEFAULT 'General',
            content TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(post_id) REFERENCES posts(id) ON DELETE CASCADE,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """)

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.context_processor
def inject_user():
    return {"current_user": session.get("username")}

@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    with db() as con:
        if q:
            posts = con.execute("""SELECT posts.*, users.username,
                (SELECT COUNT(*) FROM comments WHERE comments.post_id=posts.id) comment_count
                FROM posts JOIN users ON users.id=posts.user_id
                WHERE posts.title LIKE ? OR posts.content LIKE ? OR posts.category LIKE ?
                ORDER BY posts.created_at DESC""", (f"%{q}%",)*3).fetchall()
        else:
            posts = con.execute("""SELECT posts.*, users.username,
                (SELECT COUNT(*) FROM comments WHERE comments.post_id=posts.id) comment_count
                FROM posts JOIN users ON users.id=posts.user_id
                ORDER BY posts.created_at DESC""").fetchall()
    return render_template("index.html", posts=posts, q=q)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(username) < 3 or len(password) < 6 or not email:
            flash("Use a username (at least 3 characters), valid email and password (at least 6 characters).", "danger")
        else:
            try:
                with db() as con:
                    con.execute("INSERT INTO users(username,email,password) VALUES(?,?,?)",
                                (username, email, generate_password_hash(password)))
                flash("Account created. You can now log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("That username or email is already registered.", "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identity = request.form.get("identity", "").strip()
        password = request.form.get("password", "")
        with db() as con:
            user = con.execute("SELECT * FROM users WHERE username=? OR email=?", (identity, identity.lower())).fetchone()
        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"], session["username"] = user["id"], user["username"]
            flash("Welcome back!", "success")
            return redirect(url_for("index"))
        flash("Incorrect username/email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))

@app.route("/create", methods=["GET", "POST"])
@login_required
def create_post():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "General").strip() or "General"
        content = request.form.get("content", "").strip()
        if not title or not content:
            flash("Title and story are required.", "danger")
        else:
            with db() as con:
                con.execute("INSERT INTO posts(user_id,title,category,content) VALUES(?,?,?,?)",
                            (session["user_id"], title, category, content))
            flash("Your story is published!", "success")
            return redirect(url_for("index"))
    return render_template("editor.html", post=None)

@app.route("/post/<int:post_id>", methods=["GET", "POST"])
def post_detail(post_id):
    if request.method == "POST":
        if not session.get("user_id"):
            flash("Log in to add a comment.", "warning")
            return redirect(url_for("login"))
        content = request.form.get("content", "").strip()
        if content:
            with db() as con:
                con.execute("INSERT INTO comments(post_id,user_id,content) VALUES(?,?,?)",
                            (post_id, session["user_id"], content))
            flash("Comment added.", "success")
        return redirect(url_for("post_detail", post_id=post_id))
    with db() as con:
        post = con.execute("""SELECT posts.*, users.username FROM posts
            JOIN users ON users.id=posts.user_id WHERE posts.id=?""", (post_id,)).fetchone()
        comments = con.execute("""SELECT comments.*, users.username FROM comments
            JOIN users ON users.id=comments.user_id WHERE post_id=? ORDER BY comments.created_at DESC""",
            (post_id,)).fetchall()
    if not post:
        return render_template("404.html"), 404
    return render_template("post.html", post=post, comments=comments)

@app.route("/edit/<int:post_id>", methods=["GET", "POST"])
@login_required
def edit_post(post_id):
    with db() as con:
        post = con.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
        if not post:
            return render_template("404.html"), 404
        if post["user_id"] != session["user_id"]:
            flash("You can only edit your own posts.", "danger")
            return redirect(url_for("post_detail", post_id=post_id))
        if request.method == "POST":
            title, category, content = (request.form.get(k, "").strip() for k in ("title","category","content"))
            if title and content:
                con.execute("UPDATE posts SET title=?, category=?, content=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                            (title, category or "General", content, post_id))
                flash("Post updated.", "success")
                return redirect(url_for("post_detail", post_id=post_id))
            flash("Title and story are required.", "danger")
    return render_template("editor.html", post=post)

@app.route("/delete/<int:post_id>", methods=["POST"])
@login_required
def delete_post(post_id):
    with db() as con:
        post = con.execute("SELECT user_id FROM posts WHERE id=?", (post_id,)).fetchone()
        if post and post["user_id"] == session["user_id"]:
            con.execute("DELETE FROM posts WHERE id=?", (post_id,))
            flash("Post deleted.", "success")
        else:
            flash("You cannot delete this post.", "danger")
    return redirect(url_for("index"))

# REST API: JSON endpoints for posts and comments
@app.route("/api/posts", methods=["GET", "POST"])
def api_posts():
    if request.method == "POST":
        if not session.get("user_id"):
            return jsonify(error="Authentication required"), 401
        data = request.get_json(silent=True) or {}
        title, content = data.get("title","").strip(), data.get("content","").strip()
        if not title or not content:
            return jsonify(error="title and content are required"), 400
        with db() as con:
            cur = con.execute("INSERT INTO posts(user_id,title,category,content) VALUES(?,?,?,?)",
                (session["user_id"], title, data.get("category","General"), content))
            post_id = cur.lastrowid
        return jsonify(id=post_id, message="Post created"), 201
    with db() as con:
        rows = con.execute("""SELECT posts.id, title, category, content, username, created_at
            FROM posts JOIN users ON users.id=posts.user_id ORDER BY posts.created_at DESC""").fetchall()
    return jsonify([dict(r) for r in rows])

@app.route("/api/posts/<int:post_id>/comments", methods=["GET", "POST"])
def api_comments(post_id):
    if request.method == "POST":
        if not session.get("user_id"):
            return jsonify(error="Authentication required"), 401
        data = request.get_json(silent=True) or {}
        content = data.get("content","").strip()
        if not content:
            return jsonify(error="content is required"), 400
        with db() as con:
            con.execute("INSERT INTO comments(post_id,user_id,content) VALUES(?,?,?)",
                        (post_id, session["user_id"], content))
    with db() as con:
        rows = con.execute("""SELECT comments.id, content, username, created_at FROM comments
            JOIN users ON users.id=comments.user_id WHERE post_id=? ORDER BY comments.created_at DESC""",
            (post_id,)).fetchall()
    return jsonify([dict(r) for r in rows])

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
