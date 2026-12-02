import csv
import os
from dotenv import load_dotenv, find_dotenv
from langchain_openrouter import ChatOpenRouter
from langchain_groq import ChatGroq
from langchain.tools import tool

# Load environment variables from CWD or repo root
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

# Marketing service catalogue (INR) and pipeline hours
SERVICES = {
    "viral hook generation": 400,
    "short script writing": 700,
    "storyboard generation": 1200,
    "voiceover synthesis": 500,
    "auto subtitle karaoke": 300,
    "vertical video assembly": 1500,
    "seo metadata pack": 350,
}

HOURS = {
    "monday": "9 am to 8 pm",
    "tuesday": "9 am to 8 pm",
    "wednesday": "9 am to 8 pm",
    "thursday": "9 am to 8 pm",
    "friday": "9 am to 8 pm",
    "saturday": "10 am to 6 pm",
    "sunday": "10 am to 2 pm",
}

FAQS = {
    "revisions": "Every video order includes 2 rounds of free script and visual revisions. Additional revisions are Rs 150 each.",
    "turnaround": "Standard turnaround time is 48 hours for script and audio, and 72 hours for full vertical video assembly.",
    "aspect_ratio": "All videos are produced in 9:16 vertical format (1080x1920 resolution at 60 fps), optimized for YouTube Shorts, Instagram Reels, and TikTok.",
    "audio_licensing": "All background music tracks and sound effects used are 100% royalty-free and cleared for commercial monetization on YouTube and Meta.",
    "nda_confidentiality": "We sign a mutual Non-Disclosure Agreement (NDA) on request. Your unreleased product features, pitch decks, and roadmaps remain strictly confidential.",
    "cancellation": "Cancellations are 100% free before script drafting begins. Once video rendering starts, a 50% kill fee applies to cover GPU compute costs.",
    "voice_cloning": "Custom founder voice cloning requires 3 minutes of clean audio sample and takes 24 hours to calibrate.",
    "thumbnails": "Every vertical video package includes 2 high-CTR vertical thumbnail frames (cover images) at no extra charge.",
    "script_approval": "We do not render final videos until the founder reviews and approves the hook and narration script.",
    "retention_guarantee": "Our scripts follow the 3-second hook rule designed to achieve over 70% retention in the first 5 seconds.",
    "bulk_discount": "Orders of 10 or more vertical videos receive a 15% discount upon agency founder approval.",
    "subtitles": "All videos include stylized dynamic karaoke-style subtitles synced to speech with custom brand colors.",
    "deliverables": "Final deliverables include master .mp4 video files, SRT caption tracks, and individual clean audio voiceover stems.",
    "payment_terms": "We accept UPI, debit/credit cards, and bank transfer. Custom retainer packages require a 50% advance.",
}

# Persistent ChromaDB collection inside Day_8/data/chroma
CHROMA_DIR = os.path.join(BASE_DIR, "data", "chroma")
os.makedirs(CHROMA_DIR, exist_ok=True)

try:
    import chromadb

    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    faq_collection = chroma_client.get_or_create_collection(name="startup_marketing_faq")
    faq_collection.upsert(ids=list(FAQS.keys()), documents=list(FAQS.values()))
except Exception:
    class FallbackVectorStore:
        def __init__(self, data: dict):
            self.data = data

        def query(self, query_texts: list[str], n_results: int = 3) -> dict:
            q_words = set(query_texts[0].lower().split())
            scored = sorted(
                ((len(q_words & set(doc.lower().split())), doc) for doc in self.data.values()),
                key=lambda x: x[0],
                reverse=True,
            )
            return {"documents": [[doc for _, doc in scored[:n_results]]]}

    faq_collection = FallbackVectorStore(FAQS)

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


@tool
def get_service_price(service: str, qty: int = 1) -> str:
    """Get the total price in rupees for a marketing service from the catalogue."""
    price = SERVICES.get(service.lower().strip())
    if price is None:
        return f"'{service}' is not in our catalogue. Available services: {', '.join(SERVICES.keys())}."
    return f"{qty} x {service} = Rs {price * qty}"


@tool
def check_operating_hours(day: str) -> str:
    """Check agency support and video pipeline operating hours for a day of the week."""
    hours = HOURS.get(day.lower().strip())
    return f"Support & video pipeline open {hours} on {day}." if hours else f"'{day}' is not a valid day."


@tool
def search_knowledge(question: str) -> str:
    """Search agency policies and technical specs: revisions, turnaround time,
    9:16 vertical aspect ratio, royalty-free audio licensing, NDA confidentiality,
    cancellation fees, voice cloning, thumbnails, retention rules, deliverables, and payment terms.
    Use for any policy or spec question, not for prices or operating hours."""
    results = faq_collection.query(query_texts=[question], n_results=3)
    return "\n".join(results["documents"][0])
