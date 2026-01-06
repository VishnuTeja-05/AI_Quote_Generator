from flask import Flask, render_template, request, redirect, url_for, session, flash
from dotenv import load_dotenv
import mysql.connector
import os
import requests
from werkzeug.security import generate_password_hash, check_password_hash

# Load environment variables
load_dotenv(os.path.join(os.getcwd(), ".env"))

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")

# ---------- DATABASE CONNECTION ----------
def get_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_DATABASE"),
        auth_plugin="mysql_native_password"
    )

# ---------- QUOTE FUNCTION ----------
def get_quote():
    url = "https://api.api-ninjas.com/v1/quotes"
    headers = {"X-Api-Key": os.getenv("API_KEY")}
    res = requests.get(url, headers=headers)

    if res.status_code == 200:
        data = res.json()
        return data[0]["quote"], data[0]["author"], data[0]["category"]

    return "No quote found", "Unknown", "Unknown"


# ---------- ROUTES ----------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        con = get_db()
        cur = con.cursor()

        cur.execute("SELECT id FROM users WHERE email=%s", (email,))
        if cur.fetchone():
            flash("User already exists")
            return redirect(url_for("register"))

        cur.execute(
            "INSERT INTO users (name, email, password) VALUES (%s,%s,%s)",
            (name, email, password)
        )
        con.commit()
        cur.close()
        con.close()

        flash("Registration successful. Please login.")
        return redirect(url_for("login"))

    return render_template("registration.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        con = get_db()
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cur.fetchone()

        cur.close()
        con.close()

        if user and check_password_hash(user[3], password):
            session["user"] = user[1]
            return redirect(url_for("home"))

        flash("Invalid email or password")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/home")
def home():
    if "user" not in session:
        return redirect("/login")
    return render_template("home.html", user=session["user"])



@app.route("/quote")
def quote():
    if "user" not in session:
        return redirect(url_for("login"))

    quote, author, category = get_quote()
    return render_template(
        "ai_quote.html",
        quote=quote,
        author=author,
        category=category
    )


@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
