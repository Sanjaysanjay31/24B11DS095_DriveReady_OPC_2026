import csv
import os
from dotenv import load_dotenv, find_dotenv
from langchain_openrouter import ChatOpenRouter
from langchain_groq import ChatGroq

# Load .env from current working directory or project root
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BASE_DIR)
load_dotenv(find_dotenv(usecwd=True) or os.path.join(ROOT_DIR, ".env"))

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

openrouter_llm = (
    ChatOpenRouter(model="nvidia/nemotron-3.5-super-vl:free", temperature=0.2, max_retries=1, api_key=OPENROUTER_API_KEY)
    if OPENROUTER_API_KEY
    else None
)
groq_llm = (
    ChatGroq(model="openai/gpt-oss-120b", temperature=0.2, max_retries=3, api_key=GROQ_API_KEY)
    if GROQ_API_KEY
    else None
)

if openrouter_llm and groq_llm:
    llm = openrouter_llm.with_fallbacks([groq_llm])
else:
    llm = openrouter_llm or groq_llm

if llm is None:
    raise RuntimeError("Configure OPENROUTER_API_KEY or GROQ_API_KEY in .env before running.")

# Marketing service catalogue with prices in INR
SERVICES = {
    "viral hook generation": 400,
    "short script writing": 700,
    "storyboard generation": 1200,
    "voiceover synthesis": 500,
    "auto subtitle karaoke": 300,
    "vertical video assembly": 1500,
    "seo metadata pack": 350,
}

DEFAULT_ORDERS_PATH = os.path.join(BASE_DIR, "data", "orders.csv")
ORDER_FIELDS = ["client_name", "startup_name", "service", "platform", "qty", "target_date", "total_price"]


def save_order(order: dict, path: str = DEFAULT_ORDERS_PATH) -> None:
    """Append one owner-approved campaign order to data/orders.csv."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    is_new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=ORDER_FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow({k: order[k] for k in ORDER_FIELDS})
