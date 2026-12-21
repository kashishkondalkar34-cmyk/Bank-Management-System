from pymongo import MongoClient, ASCENDING
from pymongo.errors import DuplicateKeyError
import os
from dotenv import load_dotenv

load_dotenv()

_client = None
_db = None


def get_client():
    """Return a lazily-initialised MongoClient."""
    global _client
    if _client is None:
        uri = os.environ.get("MONGO_URI", "mongodb://localhost:27017/bank_management")
        _client = MongoClient(uri)
    return _client


def get_db():
    """
    Return the bank_management database handle.
    On first call, creates all required unique indexes and initialises
    the counters collection so subsequent atomic increments work correctly.
    """
    global _db
    if _db is None:
        client = get_client()
        _db = client["bank_management"]
        _create_indexes(_db)
        _init_counters(_db)
    return _db


def _create_indexes(db):
    """Create unique indexes on key fields (background=True for non-blocking builds)."""
    db["users"].create_index(
        [("email", ASCENDING)], unique=True, background=True
    )
    db["users"].create_index(
        [("customer_id", ASCENDING)], unique=True, background=True
    )
    db["customers"].create_index([("customer_id", ASCENDING)], unique=True, background=True)
    db["admins"].create_index([("customer_id", ASCENDING)], unique=True, background=True)
    db["accounts"].create_index(
        [("account_number", ASCENDING)], unique=True, background=True
    )
    db["transactions"].create_index(
        [("transaction_reference", ASCENDING)], unique=True, background=True
    )
    db["deposits"].create_index([("transaction_reference", ASCENDING)], unique=True)
    db["withdrawals"].create_index([("transaction_reference", ASCENDING)], unique=True)
    db["transfers"].create_index([("transfer_reference", ASCENDING)], unique=True)
    db["transactions"].create_index(
        [("idempotency_key", ASCENDING)],
        unique=True,
        partialFilterExpression={"idempotency_key": {"$type": "string"}},
        background=True,
    )
    db["loans"].create_index([("customer_id", ASCENDING), ("created_at", -1)])
    db["employees"].create_index([("employee_id", ASCENDING)], unique=True)
    db["employees"].create_index([("email", ASCENDING)], unique=True)
    db["beneficiaries"].create_index(
        [("customer_id", ASCENDING), ("account_number", ASCENDING)], unique=True
    )
    db["notifications"].create_index([("customer_id", ASCENDING), ("created_at", -1)])
    db["audit_logs"].create_index([("created_at", -1)])
    for collection in (
        "admins", "customers", "deposits", "withdrawals", "transfers"
    ):
        db[collection].create_index([("_id", ASCENDING)])


def _init_counters(db):
    """Insert counter seed documents if they do not already exist."""
    for counter_id in ("customer_id", "account_number", "employee_id"):
        try:
            db["counters"].insert_one({"_id": counter_id, "seq": 0})
        except DuplicateKeyError:
            # Already initialised — nothing to do.
            pass


def next_sequence(name: str) -> int:
    """
    Atomically increment and return the next integer value for the named counter.
    Used to generate unique customer_id and account_number values.
    """
    db = get_db()
    result = db["counters"].find_one_and_update(
        {"_id": name},
        {"$inc": {"seq": 1}},
        return_document=True,
        upsert=True,
    )
    return result["seq"]
