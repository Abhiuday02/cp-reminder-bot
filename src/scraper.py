import requests
import os
from dotenv import load_dotenv

load_dotenv()

def fetch_contests():
    url = os.getenv("KONTESTS_URL")
    if not url:
        print("Error fetching data: KONTESTS_URL is not set")
        return []
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error fetching data: {e}")
        return []