from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3, hashlib, os
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.urandom(24)

DB = "expenses.db"

# ── DB helpers ──────────────────────────────────────────────────────────────

def get_conn():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id  INTEGER NOT NULL,
            type     TEXT NOT NULL,
            category TEXT NOT NULL,
            amount   REAL NOT NULL,
            note     TEXT,
            date     TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
    """)
    conn.commit()
    conn.close()

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

# ── Auth ─────────────────────────────────────────────────────────────────────

@app.route("/", methods=["GET","POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    error = None
    if request.method == "POST":
        username = request.form["username"].strip()
        password = hash_pw(request.form["password"])
        conn = get_conn()
        user = conn.execute(
            "SELECT * FROM users WHERE username=? AND password=?", (username, password)
        ).fetchone()
        conn.close()
        if user:
            session["user_id"]  = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        error = "Invalid credentials."
    return render_template("login.html", error=error)

@app.route("/register", methods=["GET","POST"])
def register():
    error = None
    if request.method == "POST":
        username = request.form["username"].strip()
        password = hash_pw(request.form["password"])
        conn = get_conn()
        try:
            conn.execute("INSERT INTO users (username, password) VALUES (?,?)", (username, password))
            conn.commit()
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            error = "Username already taken."
        finally:
            conn.close()
    return render_template("register.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ── Dashboard ────────────────────────────────────────────────────────────────

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))
    uid  = session["user_id"]
    conn = get_conn()
    txns = conn.execute(
        "SELECT * FROM transactions WHERE user_id=? ORDER BY date DESC LIMIT 50", (uid,)
    ).fetchall()
    totals = conn.execute("""
        SELECT type, SUM(amount) as total FROM transactions
        WHERE user_id=? GROUP BY type
    """, (uid,)).fetchall()
    conn.close()
    income  = next((t["total"] for t in totals if t["type"]=="Income"),  0)
    expense = next((t["total"] for t in totals if t["type"]=="Expense"), 0)
    return render_template("dashboard.html",
        transactions=txns, income=income, expense=expense,
        balance=income-expense, username=session["username"])

# ── CRUD ─────────────────────────────────────────────────────────────────────

@app.route("/add", methods=["GET","POST"])
def add_transaction():
    if "user_id" not in session:
        return redirect(url_for("login"))
    if request.method == "POST":
        uid      = session["user_id"]
        txn_type = request.form["type"]
        category = request.form["category"].strip()
        amount   = float(request.form["amount"])
        note     = request.form.get("note","").strip()
        date     = request.form["date"] or datetime.today().strftime("%Y-%m-%d")
        conn = get_conn()
        conn.execute(
            "INSERT INTO transactions (user_id,type,category,amount,note,date) VALUES (?,?,?,?,?,?)",
            (uid, txn_type, category, amount, note, date)
        )
        conn.commit()
        conn.close()
        return redirect(url_for("dashboard"))
    return render_template("add.html")

@app.route("/edit/<int:tid>", methods=["GET","POST"])
def edit_transaction(tid):
    if "user_id" not in session:
        return redirect(url_for("login"))
    uid  = session["user_id"]
    conn = get_conn()
    txn  = conn.execute(
        "SELECT * FROM transactions WHERE id=? AND user_id=?", (tid, uid)
    ).fetchone()
    if not txn:
        conn.close()
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        conn.execute("""
            UPDATE transactions SET type=?,category=?,amount=?,note=?,date=?
            WHERE id=? AND user_id=?
        """, (request.form["type"], request.form["category"], float(request.form["amount"]),
              request.form.get("note",""), request.form["date"], tid, uid))
        conn.commit()
        conn.close()
        return redirect(url_for("dashboard"))
    conn.close()
    return render_template("edit.html", txn=txn)

@app.route("/delete/<int:tid>")
def delete_transaction(tid):
    if "user_id" not in session:
        return redirect(url_for("login"))
    conn = get_conn()
    conn.execute("DELETE FROM transactions WHERE id=? AND user_id=?", (tid, session["user_id"]))
    conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))

# ── Chart data API ────────────────────────────────────────────────────────────

@app.route("/api/monthly")
def monthly_data():
    if "user_id" not in session:
        return jsonify({})
    uid  = session["user_id"]
    conn = get_conn()
    rows = conn.execute("""
        SELECT strftime('%Y-%m', date) as month, type, SUM(amount) as total
        FROM transactions WHERE user_id=?
        GROUP BY month, type ORDER BY month
    """, (uid,)).fetchall()
    conn.close()
    data = {}
    for r in rows:
        m = r["month"]
        if m not in data:
            data[m] = {"Income": 0, "Expense": 0}
        data[m][r["type"]] = r["total"]
    months   = sorted(data.keys())
    income   = [data[m]["Income"]  for m in months]
    expenses = [data[m]["Expense"] for m in months]
    return jsonify({"months": months, "income": income, "expenses": expenses})

if __name__ == "__main__":
    init_db()
    print("Starting Expense Tracker at http://127.0.0.1:5000")
    app.run(debug=True)
