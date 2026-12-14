import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.rate_limiters import InMemoryRateLimiter

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

MODEL_NAME = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

JOBICY_BASE_URL = "https://jobicy.com/api/jobs"

TARGET_POSTINGS = 50
MAX_RETRIES = 2
BATCH_SIZE = 10

# Limit model calls to approximately 10 per minute
rate_limiter = InMemoryRateLimiter(
    requests_per_second=1 / 6,
    check_every_n_seconds=0.1,
    max_bucket_size=1
)


def get_llm():

    if not GOOGLE_API_KEY:
        raise ValueError("Google API key is missing")

    return ChatGoogleGenerativeAI(
        model=MODEL_NAME,
        google_api_key=GOOGLE_API_KEY,
        max_retries=2,
        timeout=120,
        rate_limiter=rate_limiter
    )