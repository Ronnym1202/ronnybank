"""
╔══════════════════════════════════════════════════════════════╗
║           RONNY BANK — Flask Web Application                 ║
║           Python Backend · JSON Storage · Free Hosting       ║
╚══════════════════════════════════════════════════════════════╝

HOW FLASK WORKS (for beginners):
─────────────────────────────────
Flask is a Python web framework. It listens for requests from
the browser (like "show me the login page" or "process my deposit")
and sends back HTML pages or JSON responses.

Each @app.route() below is a URL path on your website.
  e.g. @app.route("/login") handles yoursite.com/login

session = like a cookie that remembers who is logged in.
request  = the data the browser sends to the server.
"""

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, jsonify
)
import json, os, hashlib, random, datetime

# ─── CREATE THE FLASK APP ───
app = Flask(__name__)

# Secret key — Flask uses this to encrypt session cookies.
# Change this to something random and private in production!
app.secret_key = os.environ.get("SECRET_KEY", "ronnybank-secret-key-kenya-2026-change-this")

# ─── FILE WHERE ALL DATA IS SAVED ───
DATA_FILE = "bank_data.json"

# ─── BANK SETTINGS ───
CURRENCY      = "KES"
MIN_BALANCE   = 100.0
LOAN_INTEREST = 0.05      # 5%
MAX_LOAN_MULT = 3         # Max loan = 3× balance
DAILY_LIMIT   = 100000.0
ADMIN_USER    = "admin"
ADMIN_PASS    = hashlib.sha256("Admin@1234".encode()).hexdigest()


# ══════════════════════════════════════════════════════════════
#  UTILITY FUNCTIONS
# ══════════════════════════════════════════════════════════════

def encrypt(text):
    """Hash a password or PIN using SHA-256."""
    return hashlib.sha256(str(text).encode()).hexdigest()

def now():
    """Return current date and time as a string."""
    return datetime.datetime.now().strftime("%d %b %Y, %I:%M %p")

def today():
    """Return today's date as a string."""
    return datetime.datetime.now().strftime("%Y-%m-%d")

def generate_account_number():
    """Generate a random unique 10-digit account number."""
    return str(random.randint(1000000000, 9999999999))

def validate_password(password):
    """Check password strength. Returns (bool, message)."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    if not any(c.isdigit() for c in password):
        return False, "Password must contain at least one number."
    if not any(c.isalpha() for c in password):
        return False, "Password must contain at least one letter."
    return True, ""

def format_currency(amount):
    """Format a number as KES currency string."""
    return f"KES {float(amount):,.2f}"


# ══════════════════════════════════════════════════════════════
#  DATA FUNCTIONS — load/save JSON
# ══════════════════════════════════════════════════════════════

def load_data():
    """Load all bank data from JSON file."""
    if not os.path.exists(DATA_FILE):
        return {"accounts": {}}
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except:
        return {"accounts": {}}

def save_data(data):
    """Save all bank data to JSON file."""
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def get_account(username):
    """Get a single account by username."""
    data = load_data()
    return data["accounts"].get(username.lower())

def find_by_account_number(acc_no):
    """Find account by account number. Returns (username, account)."""
    data = load_data()
    for username, acc in data["accounts"].items():
        if acc["account_number"] == acc_no:
            return username, acc
    return None, None

def log_transaction(username, ttype, amount, note=""):
    """Record a transaction in the account history."""
    data = load_data()
    acc  = data["accounts"].get(username)
    if not acc:
        return
    acc["transactions"].append({
        "type":    ttype,
        "amount":  round(float(amount), 2),
        "note":    note,
        "balance": round(float(acc["balance"]), 2),
        "date":    now()
    })
    save_data(data)


# ══════════════════════════════════════════════════════════════
#  ROUTES — each function below handles one URL
# ══════════════════════════════════════════════════════════════

# ── HOME PAGE ──
@app.route("/")
def index():
    """
    The landing page. If already logged in, go to dashboard.
    Otherwise show the welcome page.
    """
    if "username" in session:
        return redirect(url_for("dashboard"))
    return render_template("index.html")


# ── SIGN UP ──
@app.route("/signup", methods=["GET", "POST"])
def signup():
    """
    GET  → show the signup form
    POST → process the form data and create the account
    """
    if request.method == "POST":
        # Get all form fields
        full_name  = request.form.get("full_name",  "").strip()
        username   = request.form.get("username",   "").strip().lower()
        password   = request.form.get("password",   "")
        confirm    = request.form.get("confirm",    "")
        pin        = request.form.get("pin",        "")
        phone      = request.form.get("phone",      "").strip()
        id_number  = request.form.get("id_number",  "").strip()
        acc_type   = request.form.get("acc_type",   "Savings")
        opening    = request.form.get("opening",    "0")

        # ── Validation ──
        if not all([full_name, username, password, pin, phone, id_number]):
            flash("All fields are required.", "error")
            return render_template("signup.html")

        if " " in username:
            flash("Username cannot contain spaces.", "error")
            return render_template("signup.html")

        data = load_data()
        if username in data["accounts"]:
            flash("Username already taken. Choose another.", "error")
            return render_template("signup.html")

        if password != confirm:
            flash("Passwords do not match.", "error")
            return render_template("signup.html")

        valid, reason = validate_password(password)
        if not valid:
            flash(reason, "error")
            return render_template("signup.html")

        if not pin.isdigit() or len(pin) != 4:
            flash("PIN must be exactly 4 digits.", "error")
            return render_template("signup.html")

        if not phone.isdigit() or len(phone) < 10:
            flash("Enter a valid phone number.", "error")
            return render_template("signup.html")

        try:
            opening_amount = float(opening)
        except ValueError:
            opening_amount = 0

        if opening_amount < MIN_BALANCE:
            flash(f"Minimum opening deposit is {format_currency(MIN_BALANCE)}.", "error")
            return render_template("signup.html")

        # ── Generate unique account number ──
        acc_no = generate_account_number()
        while find_by_account_number(acc_no)[0]:
            acc_no = generate_account_number()

        # ── Create account ──
        data["accounts"][username] = {
            "full_name":      full_name,
            "username":       username,
            "password":       encrypt(password),
            "pin":            encrypt(pin),
            "phone":          phone,
            "id_number":      id_number,
            "account_number": acc_no,
            "account_type":   acc_type,
            "balance":        round(opening_amount, 2),
            "loan_balance":   0.0,
            "frozen":         False,
            "date_opened":    now(),
            "transactions":   [{
                "type":    "DEPOSIT",
                "amount":  round(opening_amount, 2),
                "note":    "Opening deposit",
                "balance": round(opening_amount, 2),
                "date":    now()
            }]
        }
        save_data(data)

        flash(f"Account created! Your account number is {acc_no}. Please login.", "success")
        return redirect(url_for("login"))

    return render_template("signup.html")


# ── LOGIN ──
@app.route("/login", methods=["GET", "POST"])
def login():
    """
    GET  → show the login form
    POST → verify credentials and start session
    """
    if "username" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        # Admin login
        if username == ADMIN_USER and encrypt(password) == ADMIN_PASS:
            session["username"] = ADMIN_USER
            session["is_admin"] = True
            return redirect(url_for("admin"))

        account = get_account(username)

        if not account:
            flash("Username not found.", "error")
            return render_template("login.html")

        if account["password"] != encrypt(password):
            flash("Incorrect password.", "error")
            return render_template("login.html")

        if account["frozen"]:
            flash("Your account is frozen. Contact support.", "error")
            return render_template("login.html")

        # ── Start session — this keeps the user logged in ──
        session["username"]  = username
        session["is_admin"]  = False
        flash(f"Welcome back, {account['full_name']}!", "success")
        return redirect(url_for("dashboard"))

    return render_template("login.html")


# ── LOGOUT ──
@app.route("/logout")
def logout():
    """Clear the session (log out)."""
    session.clear()
    flash("You have been logged out safely.", "info")
    return redirect(url_for("index"))


# ── DASHBOARD ──
@app.route("/dashboard")
def dashboard():
    """Main account dashboard — requires login."""
    if "username" not in session:
        return redirect(url_for("login"))

    account = get_account(session["username"])
    if not account:
        session.clear()
        return redirect(url_for("login"))

    # Get last 5 transactions for the dashboard preview
    recent = list(reversed(account["transactions"][-5:]))

    return render_template("dashboard.html",
        account=account,
        recent=recent,
        currency=CURRENCY
    )


# ── DEPOSIT ──
@app.route("/deposit", methods=["GET", "POST"])
def deposit():
    if "username" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        try:
            amount = round(float(request.form.get("amount", 0)), 2)
        except:
            flash("Invalid amount.", "error")
            return redirect(url_for("deposit"))

        source = request.form.get("source", "Cash")

        if amount <= 0:
            flash("Amount must be greater than 0.", "error")
            return redirect(url_for("deposit"))

        data = load_data()
        acc  = data["accounts"][session["username"]]
        acc["balance"] = round(acc["balance"] + amount, 2)
        acc["transactions"].append({
            "type":    "DEPOSIT",
            "amount":  amount,
            "note":    f"Deposit via {source}",
            "balance": acc["balance"],
            "date":    now()
        })
        save_data(data)
        flash(f"Successfully deposited {format_currency(amount)}!", "success")
        return redirect(url_for("dashboard"))

    account = get_account(session["username"])
    return render_template("deposit.html", account=account, currency=CURRENCY)


# ── WITHDRAW ──
@app.route("/withdraw", methods=["GET", "POST"])
def withdraw():
    if "username" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        try:
            amount = round(float(request.form.get("amount", 0)), 2)
        except:
            flash("Invalid amount.", "error")
            return redirect(url_for("withdraw"))

        pin = request.form.get("pin", "")
        data    = load_data()
        acc     = data["accounts"][session["username"]]

        if acc["pin"] != encrypt(pin):
            flash("Incorrect PIN.", "error")
            return redirect(url_for("withdraw"))

        if amount <= 0:
            flash("Amount must be greater than 0.", "error")
            return redirect(url_for("withdraw"))

        if acc["balance"] - amount < MIN_BALANCE:
            flash(f"Insufficient funds. Minimum balance of {format_currency(MIN_BALANCE)} must remain.", "error")
            return redirect(url_for("withdraw"))

        if amount > DAILY_LIMIT:
            flash(f"Exceeds daily withdrawal limit of {format_currency(DAILY_LIMIT)}.", "error")
            return redirect(url_for("withdraw"))

        acc["balance"] = round(acc["balance"] - amount, 2)
        acc["transactions"].append({
            "type":    "WITHDRAWAL",
            "amount":  amount,
            "note":    "Cash withdrawal",
            "balance": acc["balance"],
            "date":    now()
        })
        save_data(data)
        flash(f"Successfully withdrew {format_currency(amount)}!", "success")
        return redirect(url_for("dashboard"))

    account = get_account(session["username"])
    return render_template("withdraw.html", account=account, currency=CURRENCY)


# ── TRANSFER ──
@app.route("/transfer", methods=["GET", "POST"])
def transfer():
    if "username" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        recipient_acc_no = request.form.get("recipient_acc", "").strip()
        pin              = request.form.get("pin", "")
        ref              = request.form.get("ref", "Money Transfer").strip()

        try:
            amount = round(float(request.form.get("amount", 0)), 2)
        except:
            flash("Invalid amount.", "error")
            return redirect(url_for("transfer"))

        data = load_data()
        sender = data["accounts"][session["username"]]

        if sender["pin"] != encrypt(pin):
            flash("Incorrect PIN.", "error")
            return redirect(url_for("transfer"))

        rec_username, recipient = find_by_account_number(recipient_acc_no)

        if not recipient:
            flash("Recipient account number not found.", "error")
            return redirect(url_for("transfer"))

        if rec_username == session["username"]:
            flash("You cannot transfer to your own account.", "error")
            return redirect(url_for("transfer"))

        if amount <= 0:
            flash("Amount must be greater than 0.", "error")
            return redirect(url_for("transfer"))

        if sender["balance"] - amount < MIN_BALANCE:
            flash(f"Insufficient funds.", "error")
            return redirect(url_for("transfer"))

        # Perform transfer
        sender["balance"]   = round(sender["balance"]    - amount, 2)
        recipient["balance"] = round(recipient["balance"] + amount, 2)

        sender["transactions"].append({
            "type":    "TRANSFER OUT",
            "amount":  amount,
            "note":    f"To {recipient['full_name']} ({recipient_acc_no}) — {ref}",
            "balance": sender["balance"],
            "date":    now()
        })
        recipient["transactions"].append({
            "type":    "TRANSFER IN",
            "amount":  amount,
            "note":    f"From {sender['full_name']} — {ref}",
            "balance": recipient["balance"],
            "date":    now()
        })
        save_data(data)
        flash(f"Transferred {format_currency(amount)} to {recipient['full_name']}!", "success")
        return redirect(url_for("dashboard"))

    account = get_account(session["username"])
    return render_template("transfer.html", account=account, currency=CURRENCY)


# ── VERIFY RECIPIENT (AJAX) ──
@app.route("/verify_recipient")
def verify_recipient():
    """
    Called by JavaScript when user types an account number.
    Returns the recipient's name so user can confirm before sending.
    This is an API endpoint — it returns JSON not HTML.
    """
    acc_no = request.args.get("acc_no", "")
    _, recipient = find_by_account_number(acc_no)
    if recipient:
        return jsonify({"found": True, "name": recipient["full_name"]})
    return jsonify({"found": False})


# ── LOAN ──
@app.route("/loan", methods=["GET", "POST"])
def loan():
    if "username" not in session:
        return redirect(url_for("login"))

    account = get_account(session["username"])

    if request.method == "POST":
        pin = request.form.get("pin", "")

        if account["pin"] != encrypt(pin):
            flash("Incorrect PIN.", "error")
            return redirect(url_for("loan"))

        if account["loan_balance"] > 0:
            flash("You already have an outstanding loan. Repay it first.", "error")
            return redirect(url_for("loan"))

        try:
            amount = round(float(request.form.get("amount", 0)), 2)
        except:
            flash("Invalid amount.", "error")
            return redirect(url_for("loan"))

        max_loan = round(account["balance"] * MAX_LOAN_MULT, 2)
        if amount > max_loan or amount <= 0:
            flash(f"Loan amount must be between KES 1 and {format_currency(max_loan)}.", "error")
            return redirect(url_for("loan"))

        interest  = round(amount * LOAN_INTEREST, 2)
        total_due = round(amount + interest, 2)

        data = load_data()
        acc  = data["accounts"][session["username"]]
        acc["balance"]      = round(acc["balance"] + amount, 2)
        acc["loan_balance"] = total_due
        acc["transactions"].append({
            "type":    "LOAN",
            "amount":  amount,
            "note":    f"Loan disbursed. Total repayable: {format_currency(total_due)}",
            "balance": acc["balance"],
            "date":    now()
        })
        save_data(data)
        flash(f"Loan of {format_currency(amount)} approved! Repay {format_currency(total_due)} in total.", "success")
        return redirect(url_for("dashboard"))

    max_loan = round(account["balance"] * MAX_LOAN_MULT, 2)
    return render_template("loan.html", account=account,
                           currency=CURRENCY, max_loan=max_loan,
                           interest_rate=int(LOAN_INTEREST * 100))


# ── LOAN REPAYMENT ──
@app.route("/repay", methods=["GET", "POST"])
def repay():
    if "username" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        pin = request.form.get("pin", "")

        try:
            amount = round(float(request.form.get("amount", 0)), 2)
        except:
            flash("Invalid amount.", "error")
            return redirect(url_for("repay"))

        data = load_data()
        acc  = data["accounts"][session["username"]]

        if acc["pin"] != encrypt(pin):
            flash("Incorrect PIN.", "error")
            return redirect(url_for("repay"))

        if acc["loan_balance"] <= 0:
            flash("You have no outstanding loan.", "info")
            return redirect(url_for("dashboard"))

        if amount > acc["loan_balance"]:
            amount = acc["loan_balance"]

        if acc["balance"] - amount < MIN_BALANCE:
            flash("Insufficient funds for repayment.", "error")
            return redirect(url_for("repay"))

        acc["balance"]      = round(acc["balance"]      - amount, 2)
        acc["loan_balance"] = round(acc["loan_balance"] - amount, 2)
        acc["transactions"].append({
            "type":    "LOAN REPAY",
            "amount":  amount,
            "note":    f"Loan repayment. Remaining: {format_currency(acc['loan_balance'])}",
            "balance": acc["balance"],
            "date":    now()
        })
        save_data(data)

        msg = f"Repayment of {format_currency(amount)} recorded!"
        if acc["loan_balance"] == 0:
            msg += " 🎉 Loan fully repaid!"
        flash(msg, "success")
        return redirect(url_for("dashboard"))

    account = get_account(session["username"])
    return render_template("repay.html", account=account, currency=CURRENCY)


# ── STATEMENT ──
@app.route("/statement")
def statement():
    if "username" not in session:
        return redirect(url_for("login"))

    account = get_account(session["username"])
    transactions = list(reversed(account["transactions"]))
    return render_template("statement.html",
        account=account,
        transactions=transactions,
        currency=CURRENCY
    )


# ── SETTINGS ──
@app.route("/settings", methods=["GET", "POST"])
def settings():
    if "username" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        action = request.form.get("action")
        data   = load_data()
        acc    = data["accounts"][session["username"]]

        # ── Change Password ──
        if action == "change_password":
            old  = request.form.get("old_password", "")
            new  = request.form.get("new_password", "")
            conf = request.form.get("confirm_password", "")

            if acc["password"] != encrypt(old):
                flash("Current password is incorrect.", "error")
            elif new != conf:
                flash("New passwords do not match.", "error")
            else:
                valid, reason = validate_password(new)
                if not valid:
                    flash(reason, "error")
                else:
                    acc["password"] = encrypt(new)
                    acc["transactions"].append({"type": "SECURITY", "amount": 0,
                        "note": "Password changed", "balance": acc["balance"], "date": now()})
                    save_data(data)
                    flash("Password changed successfully!", "success")

        # ── Change PIN ──
        elif action == "change_pin":
            old_pin  = request.form.get("old_pin", "")
            new_pin  = request.form.get("new_pin", "")
            conf_pin = request.form.get("confirm_pin", "")

            if acc["pin"] != encrypt(old_pin):
                flash("Current PIN is incorrect.", "error")
            elif new_pin != conf_pin:
                flash("PINs do not match.", "error")
            elif not new_pin.isdigit() or len(new_pin) != 4:
                flash("PIN must be exactly 4 digits.", "error")
            else:
                acc["pin"] = encrypt(new_pin)
                save_data(data)
                flash("PIN changed successfully!", "success")

        return redirect(url_for("settings"))

    account = get_account(session["username"])
    return render_template("settings.html", account=account)


# ── ADMIN PANEL ──
@app.route("/admin")
def admin():
    if not session.get("is_admin"):
        return redirect(url_for("login"))

    data     = load_data()
    accounts = data["accounts"]
    total_balance = sum(a["balance"] for a in accounts.values())
    total_loans   = sum(a["loan_balance"] for a in accounts.values())
    total_tx      = sum(len(a["transactions"]) for a in accounts.values())

    return render_template("admin.html",
        accounts=accounts,
        total_balance=total_balance,
        total_loans=total_loans,
        total_tx=total_tx,
        currency=CURRENCY
    )


@app.route("/admin/unfreeze/<username>")
def admin_unfreeze(username):
    if not session.get("is_admin"):
        return redirect(url_for("login"))
    data = load_data()
    if username in data["accounts"]:
        data["accounts"][username]["frozen"] = False
        save_data(data)
        flash(f"Account '{username}' unfrozen.", "success")
    return redirect(url_for("admin"))


@app.route("/admin/freeze/<username>")
def admin_freeze(username):
    if not session.get("is_admin"):
        return redirect(url_for("login"))
    data = load_data()
    if username in data["accounts"]:
        data["accounts"][username]["frozen"] = True
        save_data(data)
        flash(f"Account '{username}' frozen.", "success")
    return redirect(url_for("admin"))


# ── RUN THE APP ──
if __name__ == "__main__":
    # debug=True locally for helpful errors, but Render sets
    # an environment variable so debug is OFF when deployed live.
    debug_mode = os.environ.get("RENDER") is None
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=debug_mode, host="0.0.0.0", port=port)