import os

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

_client = None


def get_client():
    global _client
    if _client is None:
        uri = os.getenv("MONGODB_URI")
        if not uri:
            raise RuntimeError("MONGODB_URI is not set")

        _client = MongoClient(uri)

    return _client


def get_database():
    db_name = os.getenv("MONGODB_DB", "cp_reminder_bot")
    return get_client()[db_name]