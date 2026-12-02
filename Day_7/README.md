# Day 7 — VS Code Project, Agent Hand-Offs & Owner Approval

**Project:** AI Startup Marketing Agent  
**Primary Provider:** OpenRouter — NVIDIA Nemotron 3.5 Super VL (Free)  
**Fallback Provider:** Groq — GPT-OSS 120B  

---

## 📌 Overview

On Day 7, the project graduates from Google Colab notebooks into a modular **VS Code Python application** designed for persistent workflows and team/production structure. We split campaign order processing into two focused roles separated by a **Human-in-the-Loop (HITL) approval gate**:

> **"Nothing is saved or confirmed until the owner says yes."**

```
                       ┌─────────────────────────┐
                       │          START          │
                       └────────────┬────────────┘
                                    │
                                    ▼
                       ┌─────────────────────────┐
                       │       sales node        │
                       │ (Extract & Validate via │
                       │  Pydantic CampaignOrder)│
                       └────────────┬────────────┘
                                    │ hand-off: state["order"]
                                    ▼
                       ┌─────────────────────────┐
                       │   owner_approval node   │
                       │  interrupt() → pause    │
                       │  wait for yes / no      │
                       └────────────┬────────────┘
                                    │
                     ┌──────────────┴──────────────┐
              approved=True                  approved=False
                     ▼                             ▼
        ┌─────────────────────────┐   ┌─────────────────────────┐
        │     operations node     │   │      decline node       │
        │  Saves to orders.csv    │   │   Polite decline reply  │
        │  & sends confirmation   │   │                         │
        └────────────┬────────────┘   └────────────┬────────────┘
                     │                             │
                     └──────────────┬──────────────┘
                                    ▼
                       ┌─────────────────────────┐
                       │           END           │
                       └─────────────────────────┘
```

---


---

## 🧠 Core Design Concepts

### 1. Three-Role Agency Design
- **Marketing Agent:** Researches startup hooks, content angles, and short-form reel strategies to attract early-stage founders.
- **Sales & Support Agent (`sales` node):** Converses with the founder, extracts a strictly validated `CampaignOrder` draft, and calculates the quote (`total_price`).
- **Operations Agent (`operations` node):** Records confirmed campaign orders into `data/orders.csv` strictly after owner sign-off.

### 2. Typed State Hand-Off (`CampaignOrder` & `MarketingState`)
Agents do not call each other directly—they pass a Pydantic-validated dictionary (`order`) through LangGraph's shared state (`MarketingState`), guaranteeing `operations` never has to guess missing fields or service prices.

### 3. Safety by Graph Structure (`interrupt()` + `InMemorySaver`)
- Saving (`save_order`) lives in its own node **after** `owner_approval` so re-running pre-interrupt logic on resume never creates duplicate rows.
- Every order uses a unique `thread_id` so paused runs stay isolated and resume accurately via `Command(resume=answer)`.

---

## 🧪 Verified CLI Execution Results

```text
Founder (or 'quit'): I'm Sanjay from DevPulse. Book 2 short script writing campaigns for YouTube Shorts by 15 Dec
OWNER, approve? Sanjay (DevPulse) · 2 x short script writing · YouTube Shorts · 15 Dec · Rs 1400
yes / no: yes
Agent: Confirmed, Sanjay (DevPulse)! 2 x short script writing for YouTube Shorts by 15 Dec, Total: Rs 1400.

Founder (or 'quit'): I'm Priya from FinTrack. Book 1 viral hook generation for Instagram Reels by 20 Dec
OWNER, approve? Priya (FinTrack) · 1 x viral hook generation · Instagram Reels · 20 Dec · Rs 400
yes / no: no
Agent: Sorry, we can't confirm this campaign order right now. The agency owner will contact you shortly.

Founder (or 'quit'): 3 logo designs for Friday
Agent: Sorry, I couldn't read that order. Please include your name, startup name, valid service, platform, quantity, and target date.
```


```
