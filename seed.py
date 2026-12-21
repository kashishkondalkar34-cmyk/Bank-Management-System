"""
seed.py — Development-only seed script.
Creates sample users, accounts, and transactions for testing.

Usage: python seed.py

Safe to re-run: uses upsert by email so existing data is not duplicated.
WARNING: Do NOT run against a production database.
"""

import sys
import os
from datetime import datetime, timezone, timedelta
import random
import uuid

# Load .env before importing db
from dotenv import load_dotenv
load_dotenv()

from werkzeug.security import generate_password_hash
from db import get_db, next_sequence
from services.account_service import create_account
from services.transaction_service import deposit, withdraw

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

ADMIN_PASSWORD    = "Admin1234!"
CUSTOMER_PASSWORD = "Customer1234!"

ADMINS = [
    {"name": "Alice Admin",  "email": "alice.admin@bankms.dev",  "phone": "+1-555-001-0001", "address": "1 Admin Lane, NY", "dob": "1980-03-15"},
    {"name": "Bob Admin",    "email": "bob.admin@bankms.dev",    "phone": "+1-555-001-0002", "address": "2 Admin Ave, NY",  "dob": "1975-07-22"},
]

CUSTOMERS = [
    {"name": "Carol Smith",  "email": "carol.smith@example.com",  "phone": "+1-555-100-0001", "address": "10 Elm St, CA",   "dob": "1992-05-10"},
    {"name": "David Jones",  "email": "david.jones@example.com",  "phone": "+1-555-100-0002", "address": "20 Oak Ave, TX",  "dob": "1988-11-30"},
    {"name": "Eve Williams", "email": "eve.williams@example.com", "phone": "+1-555-100-0003", "address": "30 Pine Rd, FL",  "dob": "1995-02-14"},
    {"name": "Frank Brown",  "email": "frank.brown@example.com",  "phone": "+1-555-100-0004", "address": "40 Maple Dr, WA", "dob": "1990-08-08"},
    {"name": "Grace Lee",    "email": "grace.lee@example.com",    "phone": "+1-555-100-0005", "address": "50 Cedar Blvd, OR","dob": "1998-12-25"},
]


def upsert_user(db, user_data: dict, role: str, password: str) -> dict:
    """Insert user if not present; return existing user if already seeded."""
    existing = db["users"].find_one({"email": user_data["email"]})
    if existing:
        doc = existing
        if "status" not in doc:
            doc["status"] = "active"
            db["users"].update_one({"_id": doc["_id"]}, {"$set": {"status": "active"}})
    else:
        seq = next_sequence("customer_id")
        doc = {
            "customer_id": f"CUST{seq:08d}",
            "name": user_data["name"],
            "email": user_data["email"],
            "password_hash": generate_password_hash(password),
            "phone": user_data["phone"],
            "address": user_data["address"],
            "dob": user_data["dob"],
            "role": role,
            "status": "active",
            "created_at": datetime.now(timezone.utc),
        }
        result = db["users"].insert_one(doc)
        doc["_id"] = result.inserted_id
    identity = {key: value for key, value in doc.items() if key != "password_hash"}
    db["admins" if role == "admin" else "customers"].update_one(
        {"customer_id": doc["customer_id"]}, {"$setOnInsert": identity}, upsert=True
    )
    return doc


def seed_transactions(account_number: str, customer_id: str, user_id: str, count: int = 10):
    """Create a mix of deposits and withdrawals on the account."""
    db = get_db()
    for i in range(count):
        txn_type   = "deposit" if i % 3 != 2 else "withdrawal"
        amount     = random.randint(500, 100_000)  # 5.00 – 1000.00 USD in cents

        if txn_type == "deposit":
            try:
                deposit(account_number, amount, user_id, f"Seed deposit #{i+1}")
            except ValueError:
                pass
        else:
            # Only withdraw if there is enough balance
            acc = db["accounts"].find_one({"account_number": account_number})
            if acc and acc["balance"] >= amount:
                try:
                    withdraw(account_number, amount, user_id, f"Seed withdrawal #{i+1}")
                except ValueError:
                    pass


def main():
    db = get_db()
    print("=" * 60)
    print("  Bank Management System - Seed Script")
    print("=" * 60)
    print()

    # --- Admins ---
    print("Creating admin users...")
    for a in ADMINS:
        user = upsert_user(db, a, "admin", ADMIN_PASSWORD)
        print(f"  [OK] {user['name']} ({user['email']}) - customer_id: {user['customer_id']}")

    print()

    # --- Customers + accounts ---
    print("Creating customer users and accounts...")
    for c in CUSTOMERS:
        user    = upsert_user(db, c, "customer", CUSTOMER_PASSWORD)
        user_id = str(user["_id"])
        cid     = user["customer_id"]
        print(f"  [OK] {user['name']} ({user['email']}) - customer_id: {cid}")

        # Check existing accounts
        existing_accounts = list(db["accounts"].find({"customer_id": cid}))
        existing_numbers  = {a["account_number"] for a in existing_accounts}

        # Savings account
        if not any(a["account_type"] == "savings" for a in existing_accounts):
            acc1 = create_account(cid, "savings")
            print(f"       -> Savings account: {acc1['account_number']}")
            seed_transactions(acc1["account_number"], cid, user_id, count=12)
        else:
            acc1 = next(a for a in existing_accounts if a["account_type"] == "savings")
            print(f"       -> Savings account already exists: {acc1['account_number']}")

        # Current account (every other customer)
        if CUSTOMERS.index(c) % 2 == 0:
            if not any(a["account_type"] == "current" for a in existing_accounts):
                acc2 = create_account(cid, "current")
                print(f"       -> Current account: {acc2['account_number']}")
                seed_transactions(acc2["account_number"], cid, user_id, count=8)
            else:
                acc2 = next(a for a in existing_accounts if a["account_type"] == "current")
                print(f"       -> Current account already exists: {acc2['account_number']}")

    if not db["employees"].find_one({"email": "demo.employee@bankms.dev"}):
        employee_seq = next_sequence("employee_id")
        db["employees"].insert_one({
            "employee_id": f"EMP{employee_seq:06d}",
            "name": "Jordan Employee",
            "email": "demo.employee@bankms.dev",
            "phone": "+1-555-200-0001",
            "role": "Branch Manager",
            "status": "active",
            "created_at": datetime.now(timezone.utc),
        })

    sample_customer = db["users"].find_one({"email": CUSTOMERS[0]["email"]})
    if sample_customer and not db["loans"].find_one({"customer_id": sample_customer["customer_id"]}):
        db["loans"].insert_one({
            "loan_id": "LN" + uuid.uuid4().hex[:12].upper(),
            "customer_id": sample_customer["customer_id"],
            "loan_type": "personal",
            "amount_cents": 250000,
            "interest_rate": 8.5,
            "purpose": "Demo loan application",
            "status": "pending",
            "repayments": [],
            "created_at": datetime.now(timezone.utc),
        })

    print()
    print("=" * 60)
    print("  Seed complete! Login credentials:")
    print()
    print("  ADMIN accounts:")
    for a in ADMINS:
        print(f"    Email: {a['email']}")
        print(f"    Pass:  {ADMIN_PASSWORD}")
        print()
    print("  CUSTOMER accounts:")
    for c in CUSTOMERS:
        print(f"    Email: {c['email']}")
        print(f"    Pass:  {CUSTOMER_PASSWORD}")
        print()
    print("  Run: python app.py  or  flask run")
    print("  Then open: http://127.0.0.1:5000")
    print("=" * 60)


if __name__ == "__main__":
    main()
