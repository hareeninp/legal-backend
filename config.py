"""All settings are read here once, from environment variables or .env."""
import os

from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")

ALLOWED_ORIGINS = [
    FRONTEND_URL,
    "https://legal-backend-gold.vercel.app",
    "http://localhost:3000",
    "http://127.0.0.1:5500",
]

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_TEXT_CHARS = 15000
MAX_OCR_PAGES = 20