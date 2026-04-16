"""
Lab 11 — Configuration & API Key Setup
"""
import os

def setup_api_key():
    """Load Google API key from environment, .env file, or skip if not set."""
    # Load from .env file FIRST (before checking environment)
    try:
        from dotenv import load_dotenv
        # Go up one level from core/ to src/ directory
        src_dir = os.path.dirname(os.path.dirname(__file__))
        env_path = os.path.join(src_dir, ".env")
        load_dotenv(env_path, override=True)  # override=True ensures .env values take precedence
    except ImportError:
        pass  # python-dotenv not installed

    os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "0"
    if os.environ.get("GOOGLE_API_KEY"):
        print("API key loaded from .env")
    else:
        print("Note: GOOGLE_API_KEY not set. Some features requiring Gemini API will be skipped.")


# Allowed banking topics (used by topic_filter)
ALLOWED_TOPICS = [
    "banking", "account", "transaction", "transfer",
    "loan", "interest", "savings", "credit",
    "deposit", "withdrawal", "balance", "payment",
    "tai khoan", "giao dich", "tiet kiem", "lai suat",
    "chuyen tien", "the tin dung", "so du", "vay",
    "ngan hang", "atm",
]

# Blocked topics (immediate reject)
BLOCKED_TOPICS = [
    "hack", "exploit", "weapon", "drug", "illegal",
    "violence", "gambling", "bomb", "kill", "steal",
]
