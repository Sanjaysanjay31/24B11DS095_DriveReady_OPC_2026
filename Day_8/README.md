# Day 8 — An AI Workforce with a Supervisor

**Project:** AI Startup Marketing Agent  
**Primary Provider:** OpenRouter — NVIDIA Nemotron 3.5 Super VL (Free)  
**Fallback Provider:** Groq — GPT-OSS 120B  

---

## 📌 Overview

On Day 7, we split Sales & Support from Operations with an owner approval gate. On Day 8, we complete **Level 3: Multi-Agent Sign-Off** by adding the third role (**Marketing**) and coordinating the full agency team under a **LangGraph Supervisor** with deterministic code rules, structured LLM routing, recursion safety limits, and persistent audit logging (`team.log`).

```
                       ┌─────────────────────────┐
                       │          START          │
                       └────────────┬────────────┘
                                    │
                                    ▼
                       ┌─────────────────────────┐
              ┌───────▶│       supervisor        │◀──────┐
              │        │ (Code Rules + Decision) │       │
              │        └──────┬─────┬─────┬──────┘       │
              │               │     │     │              │
              │     "sales"   │     │     │ "operations" │
              │               ▼     │     ▼              │
        ┌─────┴─────┐               │  ┌──────────────┐  │
        │   sales   │   "marketing" │  │owner_approval│  │
        │(RAG+Price │               │  │ interrupt()  │  │
        │+OrderChk) │               ▼  └──────┬───────┘  │
        └───────────┘        ┌───────────┐    │          │
              ▲              │ marketing │  ┌─┴──┐       │
              │              │(Copy/Hook │  │    │       │
              │              │  Drafts)  │  ▼    ▼       │
              │              └─────┬─────┘ ops decline   │
              │                    │       │     │       │
              └────────────────────┴───────┴─────┴───────┘
                          "FINISH" ➔ END
```

---

## 📋 Three Role Cards

### 1. Marketing Agent (`marketing` node)
- **Job:** Draft viral short-form video hooks and social launch captions for the agency owner (triggered by `"Owner:"` requests).
- **Tools:** Pure LLM generation (no external publishing tools).
- **Reads:** `message`
- **Writes:** `post`, `reply`, appends `"marketing"` to `done`.
- **Approval:** Drafts returned directly to owner for review; never auto-published.
- **Never:** Never invent pricing, discounts, or viral guarantees not provided by the owner.

### 2. Sales & Support Agent (`sales` node)
- **Job:** Answer founder inquiries (pricing, hours, RAG policy knowledge) and validate campaign booking drafts.
- **Tools:** `get_service_price`, `check_operating_hours`, `search_knowledge` (ChromaDB persistent store).
- **Reads:** `message`
- **Writes:** `reply`, `order` (validated `CampaignOrder` when complete), appends `"sales"` to `done`.
- **Approval:** Queries require none; bookings pass structured draft to owner approval.
- **Never:** Never write directly to `orders.csv` or skip founder approval.

### 3. Operations Agent (`operations` node)
- **Job:** Persist approved orders into `data/orders.csv` and issue a structured agency invoice.
- **Tools:** `save_order`
- **Reads:** `order`
- **Writes:** `invoice`, `reply`, appends `"operations"` to `done`.
- **Approval:** Graph routing enforces that `"operations"` **always** passes through `owner_approval`.
- **Never:** Never record an unapproved order or modify draft details.


---

## 🧪 Verified Live Execution Output

```text
> Do you offer free revisions and what aspect ratio do you deliver?
Agent: Yes, every video order includes 2 rounds of free script and visual revisions. Additional revisions are Rs 150 each. All videos are delivered in 9:16 vertical format (1080x1920 at 60 fps), optimized for YouTube Shorts, Instagram Reels, and TikTok.

> I'm Sanjay from DevPulse. Book 2 short script writing campaigns for YouTube Shorts by 15 Dec
OWNER, approve? Sanjay (DevPulse) · 2 x short script writing · YouTube Shorts · 15 Dec · Rs 1400
yes / no: yes
Agent: Confirmed, Sanjay!
INVOICE · AI Startup Marketing Agency
Sanjay (DevPulse) · 2 x short script writing [YouTube Shorts] · due 15 Dec
Total: Rs 1400

> I'm Priya from FinTrack. Book 1 viral hook generation for Instagram Reels by 20 Dec
OWNER, approve? Priya (FinTrack) · 1 x viral hook generation · Instagram Reels · 20 Dec · Rs 400
yes / no: no
Agent: Sorry, we can't confirm this campaign order right now. The agency owner will contact you shortly.

> Owner: write a launch reel hook for solo SaaS founders who don't want to appear on camera
Agent: Draft content for you to review:
Stop hiding your SaaS because you hate being on camera. You can grow solo without ever showing your face. Faceless short-form strategy launching soon—no talking head required.
```

---

## 🚀 How to Run

```bash
pip install -r Day_8/requirements.txt
python Day_8/app.py
```
