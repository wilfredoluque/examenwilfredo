from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "clave_secreta"

# --- Conexión BD ---
def get_db():
    conn = sqlite3.connect("tareas.db")
    conn.row_factory = sqlite3.Row
    return conn

# --- Crear tablas si no existen ---
def init_db():
    conn = get_db()
    conn.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password_hash TEXT,
        created_at TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        description TEXT,
        completed INTEGER DEFAULT 0,
        user_id INTEGER,
        created_at TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")
    conn.close()

# --- Registro ---
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])
        conn = get_db()
        try:
            conn.execute("INSERT INTO users (username, password_hash, created_at) VALUES (?,?,?)",
                         (username, password, datetime.now()))
            conn.commit()
            flash("Usuario registrado correctamente", "success")
            return redirect(url_for("login"))
        except:
            flash("El usuario ya existe", "danger")
        conn.close()
    return render_template("register.html")

# --- Login ---
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        flash("Credenciales incorrectas", "danger")
    return render_template("login.html")

# --- Logout ---
@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada", "info")
    return redirect(url_for("login"))

# --- Dashboard ---
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))
    conn = get_db()
    tareas = conn.execute("SELECT * FROM tasks WHERE user_id=?", (session["user_id"],)).fetchall()
    conn.close()
    return render_template("dashboard.html", tareas=tareas, user=session["username"])

# --- Nueva tarea ---
@app.route("/task/new", methods=["POST"])
def nueva_tarea():
    if "user_id" in session:
        title = request.form["title"]
        desc = request.form["description"]
        conn = get_db()
        conn.execute("INSERT INTO tasks (title, description, user_id, created_at) VALUES (?,?,?,?)",
                     (title, desc, session["user_id"], datetime.now()))
        conn.commit()
        conn.close()
    return redirect(url_for("dashboard"))

# --- Completar tarea ---
@app.route("/task/complete/<int:id>")
def completar_tarea(id):
    conn = get_db()
    conn.execute("UPDATE tasks SET completed=1 WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))

# --- Eliminar tarea ---
@app.route("/task/delete/<int:id>")
def eliminar_tarea(id):
    conn = get_db()
    conn.execute("DELETE FROM tasks WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))

@app.route("/")
def index():
    return redirect(url_for("login"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
