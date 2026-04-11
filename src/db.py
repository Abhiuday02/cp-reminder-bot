import os

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError

try:
    import certifi
except ImportError:  # pragma: no cover
    certifi = None

load_dotenv()

_client = None


def get_client():
    global _client
    if _client is None:
        uri = os.getenv("MONGODB_URI")
        if not uri:
            raise RuntimeError("MONGODB_URI is not set")

        kwargs = {
            "appname": "cp-reminder-bot",
        }

        # Atlas TLS handshakes on some containers fail without an explicit CA bundle.
        if certifi is not None and os.getenv("MONGODB_USE_CERTIFI", "true").lower() == "true":
            kwargs["tlsCAFile"] = os.getenv("MONGODB_TLS_CA_FILE", certifi.where())

        _client = MongoClient(uri, **kwargs)

        # Force initial server selection so deployment errors are surfaced at startup.
        try:
            _client.admin.command("ping")
        except ServerSelectionTimeoutError as exc:
            raise RuntimeError(
                "MongoDB connection failed. Check Atlas Network Access allowlist, "
                "credentials, and TLS settings (MONGODB_USE_CERTIFI / MONGODB_TLS_CA_FILE)."
            ) from exc

    return _client


def get_database():
    db_name = os.getenv("MONGODB_DB", "cp_reminder_bot")
    return get_client()[db_name]