"""
╔══════════════════════════════════════════════════════════════╗
║              MY BANK KENYA — Full Banking System             ║
║         Developed for learning purposes · Python 3           ║
╚══════════════════════════════════════════════════════════════╝

Features:
  - Sign Up & Login with secure password
  - Deposit & Withdraw
  - Transfer money to another account
  - Loan application & repayment
  - Mini & Full statement
  - Account balance check
  - Change password & PIN
  - Freeze / Unfreeze account
  - Delete account
  - Admin panel (view all accounts)

Data is saved in: bank_data.json (created automatically)
"""

import json       # For saving/loading data from a file
import os         # For clearing the screen
import time       # For adding small delays (better feel)
import random     # For generating account numbers
import datetime   # For recording transaction dates and times
import getpass    # For hiding password input (shows * instead of letters)
import hashlib    # For encrypting passwords (never store plain passwords!)

# ─── FILE WHERE ALL DATA IS SAVED ───
DATA_FILE = "bank_data.json"

# ─── BANK SETTINGS ───
BANK_NAME      = "MY BANK KENYA"
CURRENCY       = "KES"
MIN_BALANCE    = 100       # Minimum balance that must remain in account
LOAN_INTEREST  = 0.05     # 5% interest on loans
MAX_LOAN_MULT  = 3        # Maximum loan = 3× your current balance
DAILY_LIMIT    = 100000   # Maximum you can withdraw in one day


# ══════════════════════════════════════════════════════════════
#  UTILITY FUNCTIONS — small helpers used throughout the program
# ══════════════════════════════════════════════════════════════

def clear():
    """Clear the terminal screen so it looks clean."""
    os.system("cls" if os.name == "nt" else "clear")


def pause():
    """Wait for the user to press Enter before continuing."""
    input("\n  Press Enter to continue...")


def now():
    """Return the current date and time as a readable string."""
    return datetime.datetime.now().strftime("%d %b %Y, %I:%M %p")


def encrypt(password):
    """
    Encrypt a password using SHA-256 hashing.
    This means we NEVER store the real password — only its hash.
    Even if someone opens bank_data.json they cannot see passwords.
    """
    return hashlib.sha256(password.encode()).hexdigest()


def divider(char="─", width=55):
    """Print a decorative divider line."""
    print("  " + char * width)


def header(title):
    """Print a nicely formatted section header."""
    clear()
    print()
    divider("═")
    print(f"  🏦  {BANK_NAME}")
    divider("═")
    print(f"  {title}")
    divider()
    print()


def success(msg):
    """Print a green-style success message."""
    print(f"\n  ✅  {msg}")


def error(msg):
    """Print a red-style error message."""
    print(f"\n  ❌  {msg}")


def info(msg):
    """Print an info message."""
    print(f"\n  ℹ️   {msg}")


def warn(msg):
    """Print a warning message."""
    print(f"\n  ⚠️   {msg}")


def get_input(prompt):
    """Ask the user for text input with consistent formatting."""
    return input(f"  ➤  {prompt}: ").strip()


def get_password(prompt="Password"):
    """Ask for a password — input is hidden as the user types."""
    try:
        return getpass.getpass(f"  ➤  {prompt}: ")
    except Exception:
        # Fallback if getpass doesn't work in this terminal
        return input(f"  ➤  {prompt}: ")


def get_amount(prompt):
    """
    Ask the user to enter a money amount.
    Keeps asking until they enter a valid positive number.
    """
    while True:
        raw = get_input(prompt)
        try:
            amount = float(raw)
            if amount <= 0:
                error("Amount must be greater than 0. Try again.")
            else:
                return round(amount, 2)
        except ValueError:
            error("Please enter a valid number (e.g. 500 or 1500.50).")


def generate_account_number():
    """Generate a random 10-digit account number."""
    return str(random.randint(1000000000, 9999999999))


def validate_password(password):
    """
    Check that a password is strong enough.
    Must be at least 8 characters, have a number and a letter.
    Returns (True, "") if valid, or (False, reason) if not.
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not any(c.isdigit() for c in password):
        return False, "Password must contain at least one number."
    if not any(c.isalpha() for c in password):
        return False, "Password must contain at least one letter."
    return True, ""


# ══════════════════════════════════════════════════════════════
#  DATA FUNCTIONS — load and save the JSON file
# ══════════════════════════════════════════════════════════════

def load_data():
    """
    Load all bank data from the JSON file.
    If the file doesn't exist yet, return an empty bank.
    """
    if not os.path.exists(DATA_FILE):
        return {"accounts": {}}
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        error("Data file is corrupted. Starting fresh.")
        return {"accounts": {}}


def save_data(data):
    """
    Save all bank data to the JSON file.
    This is called every time something changes.
    """
    try:
        with open(DATA_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except IOError:
        error("Could not save data. Check file permissions.")


def get_account(data, username):
    """Return an account dict by username, or None if not found."""
    return data["accounts"].get(username.lower())


def find_by_account_number(data, acc_no):
    """Find and return an account using its account number."""
    for username, acc in data["accounts"].items():
        if acc["account_number"] == acc_no:
            return username, acc
    return None, None


def log_transaction(account, ttype, amount, note="", balance_after=None):
    """
    Record a transaction in the account's history.
    Every deposit, withdrawal, transfer etc. is logged here.
    """
    if balance_after is None:
        balance_after = account["balance"]
    account["transactions"].append({
        "type":    ttype,
        "amount":  amount,
        "note":    note,
        "balance": balance_after,
        "date":    now()
    })


# ══════════════════════════════════════════════════════════════
#  SIGN UP — create a new bank account
# ══════════════════════════════════════════════════════════════

def sign_up(data):
    header("OPEN A NEW ACCOUNT")

    # ── Get full name ──
    full_name = get_input("Full Name")
    if not full_name:
        error("Name cannot be empty.")
        pause()
        return

    # ── Get username ──
    username = get_input("Choose a Username (no spaces)").lower()
    if " " in username or not username:
        error("Username cannot contain spaces or be empty.")
        pause()
        return
    if username in data["accounts"]:
        error(f"Username '{username}' is already taken. Choose another.")
        pause()
        return

    # ── Get and confirm password ──
    print("\n  Password must be at least 8 characters,")
    print("  contain a letter and a number.\n")
    password = get_password("Choose a Password")
    valid, reason = validate_password(password)
    if not valid:
        error(reason)
        pause()
        return
    confirm = get_password("Confirm Password")
    if password != confirm:
        error("Passwords do not match.")
        pause()
        return

    # ── Get PIN (4 digits, used for transactions) ──
    pin = get_input("Set a 4-digit Transaction PIN")
    if not pin.isdigit() or len(pin) != 4:
        error("PIN must be exactly 4 digits.")
        pause()
        return

    # ── Get phone number ──
    phone = get_input("Phone Number (e.g. 0712345678)")
    if not phone.isdigit() or len(phone) < 10:
        error("Please enter a valid phone number.")
        pause()
        return

    # ── Get ID number ──
    id_number = get_input("National ID Number")
    if not id_number.isdigit():
        error("ID number must contain digits only.")
        pause()
        return

    # ── Choose account type ──
    print("\n  Account Types:")
    print("  1. Savings Account")
    print("  2. Current Account")
    acc_type_choice = get_input("Choose Account Type (1 or 2)")
    acc_type = "Savings" if acc_type_choice == "1" else "Current"

    # ── Opening deposit ──
    print(f"\n  Minimum opening deposit: {CURRENCY} {MIN_BALANCE:.2f}")
    opening = get_amount("Opening Deposit Amount")
    if opening < MIN_BALANCE:
        error(f"Opening deposit must be at least {CURRENCY} {MIN_BALANCE:.2f}.")
        pause()
        return

    # ── Generate account number ──
    acc_number = generate_account_number()
    # Make sure it's unique
    while find_by_account_number(data, acc_number)[0]:
        acc_number = generate_account_number()

    # ── Create the account ──
    data["accounts"][username] = {
        "full_name":      full_name,
        "username":       username,
        "password":       encrypt(password),
        "pin":            encrypt(pin),
        "phone":          phone,
        "id_number":      id_number,
        "account_number": acc_number,
        "account_type":   acc_type,
        "balance":        opening,
        "loan_balance":   0.0,
        "frozen":         False,
        "date_opened":    now(),
        "transactions":   []
    }

    # Log the opening deposit as first transaction
    log_transaction(
        data["accounts"][username],
        "DEPOSIT",
        opening,
        "Opening deposit",
        opening
    )

    save_data(data)

    # ── Show success summary ──
    print()
    divider("═")
    success("Account created successfully!")
    divider()
    print(f"  👤  Name            : {full_name}")
    print(f"  🏦  Account Number  : {acc_number}")
    print(f"  📁  Account Type    : {acc_type}")
    print(f"  💰  Opening Balance : {CURRENCY} {opening:,.2f}")
    print(f"  📅  Date Opened     : {now()}")
    divider("═")
    info("Please keep your account number and password safe!")
    pause()


# ══════════════════════════════════════════════════════════════
#  LOGIN — verify username and password
# ══════════════════════════════════════════════════════════════

def login(data):
    header("CUSTOMER LOGIN")

    username = get_input("Username")
    password = get_password("Password")

    account = get_account(data, username)

    # Check username exists
    if not account:
        error("Username not found. Please check and try again.")
        pause()
        return None, None

    # Check password matches
    if account["password"] != encrypt(password):
        error("Incorrect password. Please try again.")
        pause()
        return None, None

    # Check if account is frozen
    if account["frozen"]:
        warn("Your account is FROZEN. Please visit a branch.")
        pause()
        return None, None

    success(f"Welcome back, {account['full_name']}!")
    time.sleep(1)
    return username, account


# ══════════════════════════════════════════════════════════════
#  VERIFY PIN — used before sensitive transactions
# ══════════════════════════════════════════════════════════════

def verify_pin(account):
    """Ask the user to enter their PIN and verify it. Returns True/False."""
    pin = get_input("Enter your 4-digit Transaction PIN")
    if account["pin"] != encrypt(pin):
        error("Incorrect PIN.")
        return False
    return True


# ══════════════════════════════════════════════════════════════
#  DASHBOARD — shown after login
# ══════════════════════════════════════════════════════════════

def dashboard(data, username):
    """The main menu shown to a logged-in customer."""
    while True:
        account = data["accounts"][username]  # Always reload fresh data
        header(f"WELCOME, {account['full_name'].upper()}")

        print(f"  Account No : {account['account_number']}")
        print(f"  Type       : {account['account_type']} Account")
        print(f"  Balance    : {CURRENCY} {account['balance']:,.2f}")
        if account["loan_balance"] > 0:
            warn(f"Outstanding Loan: {CURRENCY} {account['loan_balance']:,.2f}")
        print()
        divider()
        print("  WHAT WOULD YOU LIKE TO DO?")
        divider()
        print("  1.  💰  Check Balance")
        print("  2.  ⬇️   Deposit Money")
        print("  3.  ⬆️   Withdraw Money")
        print("  4.  🔄  Transfer Money")
        print("  5.  📋  Mini Statement (last 10)")
        print("  6.  📄  Full Statement")
        print("  7.  🏦  Apply for Loan")
        print("  8.  💳  Repay Loan")
        print("  9.  🔑  Change Password")
        print("  10. 📌  Change PIN")
        print("  11. ❄️   Freeze My Account")
        print("  12. 🗑️   Delete My Account")
        print("  13. 🚪  Logout")
        divider()

        choice = get_input("Enter option number")

        if   choice == "1":  check_balance(account)
        elif choice == "2":  deposit(data, username)
        elif choice == "3":  withdraw(data, username)
        elif choice == "4":  transfer(data, username)
        elif choice == "5":  mini_statement(account)
        elif choice == "6":  full_statement(account)
        elif choice == "7":  apply_loan(data, username)
        elif choice == "8":  repay_loan(data, username)
        elif choice == "9":  change_password(data, username)
        elif choice == "10": change_pin(data, username)
        elif choice == "11":
            if freeze_account(data, username):
                break   # Log out after freezing
        elif choice == "12":
            if delete_account(data, username):
                break   # Log out after deleting
        elif choice == "13":
            info("You have been logged out safely. Goodbye!")
            time.sleep(1)
            break
        else:
            error("Invalid option. Please enter a number from 1 to 13.")
            pause()


# ══════════════════════════════════════════════════════════════
#  1. CHECK BALANCE
# ══════════════════════════════════════════════════════════════

def check_balance(account):
    header("ACCOUNT BALANCE")
    print(f"  👤  Name           : {account['full_name']}")
    print(f"  🏦  Account No     : {account['account_number']}")
    print(f"  📁  Account Type   : {account['account_type']}")
    divider()
    print(f"  💰  Available Bal  : {CURRENCY} {account['balance']:,.2f}")
    print(f"  🔒  Min. Balance   : {CURRENCY} {MIN_BALANCE:,.2f}")
    print(f"  💳  Loan Balance   : {CURRENCY} {account['loan_balance']:,.2f}")
    divider()
    print(f"  📅  As at          : {now()}")
    pause()


# ══════════════════════════════════════════════════════════════
#  2. DEPOSIT
# ══════════════════════════════════════════════════════════════

def deposit(data, username):
    header("DEPOSIT MONEY")
    account = data["accounts"][username]

    amount = get_amount(f"Amount to Deposit ({CURRENCY})")

    # Ask for source of funds (good banking practice)
    print("\n  Source of Funds:")
    print("  1. Cash")
    print("  2. Cheque")
    print("  3. Mobile Money (M-Pesa)")
    print("  4. Bank Transfer")
    source_choice = get_input("Select source (1-4)")
    sources = {"1": "Cash", "2": "Cheque", "3": "M-Pesa", "4": "Bank Transfer"}
    source = sources.get(source_choice, "Cash")

    # Add money to balance
    account["balance"] = round(account["balance"] + amount, 2)
    log_transaction(account, "DEPOSIT", amount, f"Deposit via {source}", account["balance"])
    save_data(data)

    divider("═")
    success("Deposit successful!")
    print(f"  Amount Deposited : {CURRENCY} {amount:,.2f}")
    print(f"  Source           : {source}")
    print(f"  New Balance      : {CURRENCY} {account['balance']:,.2f}")
    print(f"  Date & Time      : {now()}")
    divider("═")
    pause()


# ══════════════════════════════════════════════════════════════
#  3. WITHDRAW
# ══════════════════════════════════════════════════════════════

def withdraw(data, username):
    header("WITHDRAW MONEY")
    account = data["accounts"][username]

    print(f"  Available Balance: {CURRENCY} {account['balance']:,.2f}")
    print(f"  Daily Limit      : {CURRENCY} {DAILY_LIMIT:,.2f}\n")

    amount = get_amount(f"Amount to Withdraw ({CURRENCY})")

    # Check sufficient balance (must keep minimum balance)
    if account["balance"] - amount < MIN_BALANCE:
        error(f"Insufficient funds. You must keep a minimum of {CURRENCY} {MIN_BALANCE:.2f}.")
        pause()
        return

    # Check daily limit
    if amount > DAILY_LIMIT:
        error(f"Amount exceeds daily withdrawal limit of {CURRENCY} {DAILY_LIMIT:,.2f}.")
        pause()
        return

    # Require PIN for withdrawals
    print()
    if not verify_pin(account):
        pause()
        return

    # Deduct money
    account["balance"] = round(account["balance"] - amount, 2)
    log_transaction(account, "WITHDRAWAL", amount, "Cash withdrawal", account["balance"])
    save_data(data)

    divider("═")
    success("Withdrawal successful!")
    print(f"  Amount Withdrawn : {CURRENCY} {amount:,.2f}")
    print(f"  Remaining Bal    : {CURRENCY} {account['balance']:,.2f}")
    print(f"  Date & Time      : {now()}")
    divider("═")
    pause()


# ══════════════════════════════════════════════════════════════
#  4. TRANSFER MONEY
# ══════════════════════════════════════════════════════════════

def transfer(data, username):
    header("TRANSFER MONEY")
    account = data["accounts"][username]

    print(f"  Your Balance: {CURRENCY} {account['balance']:,.2f}\n")

    # Get recipient's account number
    recipient_acc_no = get_input("Recipient's Account Number")
    rec_username, recipient = find_by_account_number(data, recipient_acc_no)

    if not recipient:
        error("Account number not found. Please check and try again.")
        pause()
        return

    if rec_username == username:
        error("You cannot transfer money to your own account.")
        pause()
        return

    # Show recipient details for confirmation
    print(f"\n  Sending to: {recipient['full_name']}")
    print(f"  Account   : {recipient['account_number']}")
    confirm = get_input("Is this correct? (yes/no)").lower()
    if confirm != "yes":
        info("Transfer cancelled.")
        pause()
        return

    amount = get_amount(f"Amount to Transfer ({CURRENCY})")

    if account["balance"] - amount < MIN_BALANCE:
        error(f"Insufficient funds. Minimum balance of {CURRENCY} {MIN_BALANCE:.2f} must remain.")
        pause()
        return

    # Require PIN
    print()
    if not verify_pin(account):
        pause()
        return

    # Add optional reference note
    ref = get_input("Reference / Reason (optional, press Enter to skip)")
    if not ref:
        ref = "Money Transfer"

    # Perform the transfer
    account["balance"]    = round(account["balance"]    - amount, 2)
    recipient["balance"]  = round(recipient["balance"]  + amount, 2)

    log_transaction(account,   "TRANSFER OUT", amount,
                    f"To {recipient['full_name']} ({recipient_acc_no}) — {ref}",
                    account["balance"])
    log_transaction(recipient, "TRANSFER IN",  amount,
                    f"From {account['full_name']} ({account['account_number']}) — {ref}",
                    recipient["balance"])

    save_data(data)

    divider("═")
    success("Transfer successful!")
    print(f"  Sent To      : {recipient['full_name']}")
    print(f"  Amount       : {CURRENCY} {amount:,.2f}")
    print(f"  Your Balance : {CURRENCY} {account['balance']:,.2f}")
    print(f"  Reference    : {ref}")
    print(f"  Date & Time  : {now()}")
    divider("═")
    pause()


# ══════════════════════════════════════════════════════════════
#  5. MINI STATEMENT (last 10 transactions)
# ══════════════════════════════════════════════════════════════

def mini_statement(account):
    header("MINI STATEMENT — Last 10 Transactions")

    transactions = account["transactions"]
    if not transactions:
        info("No transactions found on this account.")
        pause()
        return

    # Show the last 10 (most recent first)
    recent = list(reversed(transactions[-10:]))

    print(f"  Account : {account['account_number']}  |  {account['full_name']}")
    divider()
    print(f"  {'Date':<22} {'Type':<14} {'Amount':>12}  {'Balance':>12}")
    divider()

    for t in recent:
        # Show + for money coming in, - for going out
        sign = "+" if t["type"] in ("DEPOSIT", "TRANSFER IN", "LOAN") else "-"
        print(f"  {t['date']:<22} {t['type']:<14} "
              f"{sign}{CURRENCY} {t['amount']:>9,.2f}  "
              f"{CURRENCY} {t['balance']:>9,.2f}")

    divider()
    print(f"  Current Balance: {CURRENCY} {account['balance']:,.2f}")
    pause()


# ══════════════════════════════════════════════════════════════
#  6. FULL STATEMENT
# ══════════════════════════════════════════════════════════════

def full_statement(account):
    header("FULL ACCOUNT STATEMENT")

    transactions = account["transactions"]
    if not transactions:
        info("No transactions found on this account.")
        pause()
        return

    print(f"  Account Holder : {account['full_name']}")
    print(f"  Account No     : {account['account_number']}")
    print(f"  Account Type   : {account['account_type']}")
    print(f"  Date Opened    : {account['date_opened']}")
    divider()
    print(f"  {'#':<4} {'Date':<22} {'Type':<14} {'Amount':>12}  {'Balance':>12}  Note")
    divider()

    for i, t in enumerate(reversed(transactions), 1):
        sign = "+" if t["type"] in ("DEPOSIT", "TRANSFER IN", "LOAN") else "-"
        note = t.get("note", "")[:30]  # Trim long notes
        print(f"  {i:<4} {t['date']:<22} {t['type']:<14} "
              f"{sign}{CURRENCY} {t['amount']:>8,.2f}  "
              f"{CURRENCY} {t['balance']:>8,.2f}  {note}")

    divider()
    print(f"  Total Transactions : {len(transactions)}")
    print(f"  Current Balance    : {CURRENCY} {account['balance']:,.2f}")
    pause()


# ══════════════════════════════════════════════════════════════
#  7. APPLY FOR LOAN
# ══════════════════════════════════════════════════════════════

def apply_loan(data, username):
    header("LOAN APPLICATION")
    account = data["accounts"][username]

    # Cannot apply if already has a loan
    if account["loan_balance"] > 0:
        warn(f"You already have an outstanding loan of {CURRENCY} {account['loan_balance']:,.2f}.")
        info("Please repay your current loan before applying for a new one.")
        pause()
        return

    max_loan = round(account["balance"] * MAX_LOAN_MULT, 2)
    print(f"  Your Balance        : {CURRENCY} {account['balance']:,.2f}")
    print(f"  Maximum Loan Amount : {CURRENCY} {max_loan:,.2f} ({MAX_LOAN_MULT}× your balance)")
    print(f"  Interest Rate       : {LOAN_INTEREST * 100:.0f}% (flat)")
    print()

    amount = get_amount(f"Loan Amount Requested ({CURRENCY})")

    if amount > max_loan:
        error(f"Maximum loan you qualify for is {CURRENCY} {max_loan:,.2f}.")
        pause()
        return

    # Calculate total repayable
    interest   = round(amount * LOAN_INTEREST, 2)
    total_due  = round(amount + interest, 2)

    print()
    divider()
    print(f"  Loan Amount     : {CURRENCY} {amount:,.2f}")
    print(f"  Interest (5%)   : {CURRENCY} {interest:,.2f}")
    print(f"  Total Repayable : {CURRENCY} {total_due:,.2f}")
    divider()

    confirm = get_input("Confirm loan application? (yes/no)").lower()
    if confirm != "yes":
        info("Loan application cancelled.")
        pause()
        return

    # Require PIN
    if not verify_pin(account):
        pause()
        return

    # Credit the loan amount to balance and set loan_balance
    account["balance"]      = round(account["balance"]      + amount, 2)
    account["loan_balance"] = total_due

    log_transaction(account, "LOAN", amount,
                    f"Loan disbursed. Total repayable: {CURRENCY} {total_due:,.2f}",
                    account["balance"])
    save_data(data)

    success("Loan approved and disbursed!")
    print(f"  Amount Received : {CURRENCY} {amount:,.2f}")
    print(f"  Total to Repay  : {CURRENCY} {total_due:,.2f}")
    print(f"  New Balance     : {CURRENCY} {account['balance']:,.2f}")
    pause()


# ══════════════════════════════════════════════════════════════
#  8. REPAY LOAN
# ══════════════════════════════════════════════════════════════

def repay_loan(data, username):
    header("LOAN REPAYMENT")
    account = data["accounts"][username]

    if account["loan_balance"] <= 0:
        info("You have no outstanding loan to repay.")
        pause()
        return

    print(f"  Outstanding Loan : {CURRENCY} {account['loan_balance']:,.2f}")
    print(f"  Your Balance     : {CURRENCY} {account['balance']:,.2f}\n")

    amount = get_amount(f"Amount to Repay ({CURRENCY})")

    if amount > account["loan_balance"]:
        warn(f"You only owe {CURRENCY} {account['loan_balance']:,.2f}. Adjusting to that amount.")
        amount = account["loan_balance"]

    if account["balance"] - amount < MIN_BALANCE:
        error(f"Insufficient funds. Must keep {CURRENCY} {MIN_BALANCE:.2f} minimum balance.")
        pause()
        return

    # Require PIN
    if not verify_pin(account):
        pause()
        return

    # Deduct repayment from balance and reduce loan
    account["balance"]      = round(account["balance"]      - amount, 2)
    account["loan_balance"] = round(account["loan_balance"] - amount, 2)

    log_transaction(account, "LOAN REPAY", amount,
                    f"Loan repayment. Remaining: {CURRENCY} {account['loan_balance']:,.2f}",
                    account["balance"])
    save_data(data)

    success("Loan repayment recorded!")
    print(f"  Amount Paid      : {CURRENCY} {amount:,.2f}")
    print(f"  Remaining Loan   : {CURRENCY} {account['loan_balance']:,.2f}")
    print(f"  Your Balance     : {CURRENCY} {account['balance']:,.2f}")
    if account["loan_balance"] == 0:
        print("\n  🎉  Congratulations! Your loan is fully repaid!")
    pause()


# ══════════════════════════════════════════════════════════════
#  9. CHANGE PASSWORD
# ══════════════════════════════════════════════════════════════

def change_password(data, username):
    header("CHANGE PASSWORD")
    account = data["accounts"][username]

    old_pass = get_password("Current Password")
    if account["password"] != encrypt(old_pass):
        error("Current password is incorrect.")
        pause()
        return

    new_pass = get_password("New Password")
    valid, reason = validate_password(new_pass)
    if not valid:
        error(reason)
        pause()
        return

    confirm = get_password("Confirm New Password")
    if new_pass != confirm:
        error("Passwords do not match.")
        pause()
        return

    account["password"] = encrypt(new_pass)
    log_transaction(account, "SECURITY", 0, "Password changed", account["balance"])
    save_data(data)

    success("Password changed successfully!")
    info("Please use your new password next time you log in.")
    pause()


# ══════════════════════════════════════════════════════════════
#  10. CHANGE PIN
# ══════════════════════════════════════════════════════════════

def change_pin(data, username):
    header("CHANGE TRANSACTION PIN")
    account = data["accounts"][username]

    old_pin = get_input("Current PIN")
    if account["pin"] != encrypt(old_pin):
        error("Current PIN is incorrect.")
        pause()
        return

    new_pin = get_input("New 4-digit PIN")
    if not new_pin.isdigit() or len(new_pin) != 4:
        error("PIN must be exactly 4 digits.")
        pause()
        return

    confirm_pin = get_input("Confirm New PIN")
    if new_pin != confirm_pin:
        error("PINs do not match.")
        pause()
        return

    account["pin"] = encrypt(new_pin)
    log_transaction(account, "SECURITY", 0, "PIN changed", account["balance"])
    save_data(data)

    success("PIN changed successfully!")
    pause()


# ══════════════════════════════════════════════════════════════
#  11. FREEZE ACCOUNT
# ══════════════════════════════════════════════════════════════

def freeze_account(data, username):
    header("FREEZE ACCOUNT")
    account = data["accounts"][username]

    warn("Freezing your account will prevent ALL transactions.")
    warn("You will need to visit a branch to unfreeze it.")
    print()
    confirm = get_input("Are you sure? (yes/no)").lower()
    if confirm != "yes":
        info("Account freeze cancelled.")
        pause()
        return False

    if not verify_pin(account):
        pause()
        return False

    account["frozen"] = True
    log_transaction(account, "SECURITY", 0, "Account frozen by customer", account["balance"])
    save_data(data)

    success("Your account has been frozen.")
    info("Contact us at support@mybankkenya.co.ke to unfreeze.")
    pause()
    return True   # Signal dashboard to log out


# ══════════════════════════════════════════════════════════════
#  12. DELETE ACCOUNT
# ══════════════════════════════════════════════════════════════

def delete_account(data, username):
    header("DELETE ACCOUNT")
    account = data["accounts"][username]

    if account["balance"] > MIN_BALANCE:
        warn(f"You have {CURRENCY} {account['balance']:,.2f} remaining in your account.")
        warn("Please withdraw your funds before deleting your account.")
        pause()
        return False

    if account["loan_balance"] > 0:
        error(f"You have an outstanding loan of {CURRENCY} {account['loan_balance']:,.2f}.")
        error("Please clear your loan before deleting your account.")
        pause()
        return False

    warn("This will PERMANENTLY delete your account.")
    warn("This action CANNOT be undone.")
    print()
    confirm = get_input("Type DELETE to confirm").strip()
    if confirm != "DELETE":
        info("Account deletion cancelled.")
        pause()
        return False

    if not verify_pin(account):
        pause()
        return False

    del data["accounts"][username]
    save_data(data)

    success("Your account has been permanently deleted.")
    info("Thank you for banking with us. Goodbye!")
    time.sleep(2)
    return True


# ══════════════════════════════════════════════════════════════
#  ADMIN PANEL — view all accounts (password protected)
# ══════════════════════════════════════════════════════════════

ADMIN_PASSWORD = encrypt("Admin@1234")   # Change this in production!

def admin_panel(data):
    header("ADMIN PANEL")

    pwd = get_password("Admin Password")
    if encrypt(pwd) != ADMIN_PASSWORD:
        error("Incorrect admin password.")
        pause()
        return

    while True:
        header("ADMIN PANEL — ALL ACCOUNTS")
        accounts = data["accounts"]

        if not accounts:
            info("No accounts registered yet.")
            pause()
            return

        print(f"  Total Accounts: {len(accounts)}\n")
        divider()
        print(f"  {'#':<4} {'Name':<20} {'Account No':<13} {'Type':<10} {'Balance':>12}  {'Loan':>10}  Status")
        divider()

        for i, (uname, acc) in enumerate(accounts.items(), 1):
            status = "❄️ FROZEN" if acc["frozen"] else "✅ Active"
            print(f"  {i:<4} {acc['full_name']:<20} {acc['account_number']:<13} "
                  f"{acc['account_type']:<10} {CURRENCY} {acc['balance']:>9,.2f}  "
                  f"{CURRENCY} {acc['loan_balance']:>6,.2f}  {status}")

        divider()

        # Total deposits across all accounts
        total = sum(a["balance"] for a in accounts.values())
        loans = sum(a["loan_balance"] for a in accounts.values())
        print(f"  Total Deposits : {CURRENCY} {total:,.2f}")
        print(f"  Total Loans    : {CURRENCY} {loans:,.2f}")
        divider()

        print("\n  1. Unfreeze an Account")
        print("  2. View Account Details")
        print("  3. Back to Main Menu")

        choice = get_input("Option")
        if choice == "1":
            uname = get_input("Username to unfreeze").lower()
            if uname in data["accounts"]:
                data["accounts"][uname]["frozen"] = False
                save_data(data)
                success(f"Account '{uname}' has been unfrozen.")
            else:
                error("Username not found.")
            pause()
        elif choice == "2":
            uname = get_input("Username to view").lower()
            if uname in data["accounts"]:
                acc = data["accounts"][uname]
                header(f"ACCOUNT DETAILS — {acc['full_name']}")
                print(f"  Username       : {uname}")
                print(f"  Full Name      : {acc['full_name']}")
                print(f"  Account No     : {acc['account_number']}")
                print(f"  Account Type   : {acc['account_type']}")
                print(f"  Phone          : {acc['phone']}")
                print(f"  ID Number      : {acc['id_number']}")
                print(f"  Balance        : {CURRENCY} {acc['balance']:,.2f}")
                print(f"  Loan Balance   : {CURRENCY} {acc['loan_balance']:,.2f}")
                print(f"  Date Opened    : {acc['date_opened']}")
                print(f"  Status         : {'FROZEN' if acc['frozen'] else 'Active'}")
                print(f"  Transactions   : {len(acc['transactions'])}")
            else:
                error("Username not found.")
            pause()
        elif choice == "3":
            break
        else:
            error("Invalid option.")
            pause()


# ══════════════════════════════════════════════════════════════
#  MAIN MENU — the starting point of the program
# ══════════════════════════════════════════════════════════════

def main():
    """The main loop — runs until the user chooses to exit."""
    data = load_data()   # Load all accounts from the JSON file

    while True:
        clear()
        print()
        divider("═")
        print(f"  🏦   WELCOME TO {BANK_NAME}")
        print(f"       Your Trusted Banking Partner in Kenya")
        divider("═")
        print(f"  📅  {now()}")
        divider()
        print("  1.  🔐  Login to My Account")
        print("  2.  📝  Open a New Account (Sign Up)")
        print("  3.  🔧  Admin Panel")
        print("  4.  🚪  Exit")
        divider()

        choice = get_input("Select Option")

        if choice == "1":
            username, account = login(data)
            if username:
                dashboard(data, username)

        elif choice == "2":
            sign_up(data)

        elif choice == "3":
            admin_panel(data)

        elif choice == "4":
            clear()
            print()
            divider("═")
            print(f"  Thank you for using {BANK_NAME}.")
            print("  Have a great day! Kwa heri! 🇰🇪")
            divider("═")
            print()
            break

        else:
            error("Please enter 1, 2, 3 or 4.")
            pause()


# ── Entry point ──
if __name__ == "__main__":
    main()