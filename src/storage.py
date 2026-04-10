try:
    from .db import get_database
except ImportError:
    from db import get_database


def get_chat_collection():
    return get_database()["chats"]


def register_chat(chat_id):
    collection = get_chat_collection()
    collection.update_one(
        {"chat_id": chat_id},
        {"$set": {"chat_id": chat_id}},
        upsert=True,
    )


def unregister_chat(chat_id):
    collection = get_chat_collection()
    collection.delete_one({"chat_id": chat_id})


def get_chat_ids():
    collection = get_chat_collection()
    return [doc["chat_id"] for doc in collection.find({}, {"chat_id": 1, "_id": 0})]