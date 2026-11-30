# Day 6 — Workflows, Planning, and LangGraph: Multi-Agent Intent Router

**Workshop:** One Person Company — 12-Day Agentic AI Workshop (Aditya University)  
**Project:** AI Startup Marketing Agent  
**Primary Provider:** OpenRouter — NVIDIA Nemotron 3.5 Super VL (Free)  
**Fallback Provider:** Groq — GPT-OSS 120B  
**Database:** [Google Sheets Campaign Orders](https://docs.google.com/spreadsheets/d/1WryffEEH-N9TpWcwg8pvdaNU0XGzQWqBRS2Lnt0Ro90/edit?usp=sharing)  
**Notebook:** [`Marketing_Workflow_and_LangGraph.ipynb`](file:///c:/Skills/Agentic_AI_Workshop/Day_6/Marketing_Workflow_and_LangGraph.ipynb)  

---

## 📌 Overview

On Day 5, we achieved single-agent sign-off with conversational memory and RAG. On Day 6, we transition to **orchestrated multi-agent workflows** using **LangGraph**:

> **"Workflow on the outside, agents on the inside."**  
> The workflow controls the path deterministically; the specialized sub-agents decide how to fulfill each step using their own tools.

```
                    ┌─────────────────────────┐
                    │          START          │
                    └────────────┬────────────┘
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │      classify node      │
                    │   (Structured Output)   │
                    └────────────┬────────────┘
                                 │
                   ┌─────────────┼─────────────┐
        intent="faq"│intent="order"│intent="other"
                   ▼             ▼             ▼
         ┌────────────┐   ┌────────────┐  ┌────────────┐
         │  faq_node  │   │ order_node │  │ other_node │
         │(FAQ Agent) │   │(Order Agent│  │(Guide Intro│
         │[RAG,Price, │   │[Price,Sheet│  │  Message)  │
         │   Hours]   │   │  Logging]  │  │            │
         └─────┬──────┘   └─────┬──────┘  └─────┬──────┘
               │                │               │
               └────────────────┼───────────────┘
                                │
                                ▼
                    ┌─────────────────────────┐
                    │           END           │
                    └─────────────────────────┘
```

---

## 🧠 Core Conceptual Foundations

### 1. Workflows vs. Agents
| Characteristic | Workflow | Autonomous Agent | LangGraph Hybrid |
|:---|:---|:---|:---|
| **Who decides the path?** | You, in code (edges) | Model, at runtime | Workflow routes; agent executes |
| **Predictability** | High: same input &rarr; same steps | Dynamic: varies per query | Controlled routing with flexible execution |
| **Best suited for** | Known processes: Classify &rarr; Route &rarr; Save | Open-ended exploration | Multi-domain customer pipelines |

### 2. Planning Techniques
- **Chain-of-Thought (CoT):** Encouraging the model to think step-by-step through pricing and validation before generating the final reply.
- **ReAct (Reason + Act):** The core agent loop where the model thinks, invokes a tool, observes the output, and iterates.
- **Plan-and-Execute:** Decomposing complex founder marketing requests into discrete milestones before assigning sub-tasks.

---

## 🛠️ Specialized Sub-Agents

1. **`faq_agent` (Inquiries & Policies):**
   - **Role:** Handles pricing checks, operating schedules, and RAG knowledge lookups.
   - **Tools:** `search_knowledge` (14 agency policies & video specs), `get_service_price`, `check_operating_hours`.
   - **Guardrail:** Answers ONLY from knowledge/tools; if not present, says *"I'll check with the agency founders."*
2. **`order_agent` (Campaign Bookings):**
   - **Role:** Guides founders through ordering vertical video campaigns.
   - **Requirements:** Collects client name, startup name, service, platform, and target date.
   - **Tools:** `get_service_price`, `log_campaign_order` (persists directly to live Google Sheets).

---

## 📋 Notebook Architecture (6 Core Cells)

| Cell | Topic | Description |
|:---:|:---|:---|
| **1** | Environment & Setup | Configures dual LLM fallback (OpenRouter + Groq) and live Google Sheets connection. |
| **2** | Knowledge Base & Operational Tools | Defines `SERVICES`, `HOURS`, `FAQS`, and tools (`get_service_price`, `check_operating_hours`, `search_knowledge`, `log_campaign_order`). |
| **3** | State & Intent Classifier | Defines `MarketingState(TypedDict)` and `Intent` Pydantic model with `Literal["order", "faq", "other"]`. |
| **4** | Specialized Sub-Agents | Creates `faq_agent` and `order_agent` with dedicated role prompts and toolsets. |
| **5** | LangGraph Workflow Pipeline | Builds `StateGraph`, adds nodes, wires conditional edges, compiles graph, and renders Mermaid diagram. |
| **6** | Multi-Branch Streaming Verification | Streams execution updates across all 4 routing paths: greeting, policy FAQ, order booking, and pricing/timing. |

---

## 🧪 Multi-Branch Execution Results

```
Customer: Good morning!
   {'classify': {'intent': 'other'}}
   {'other': {'reply': 'Welcome to AI Startup Marketing Agent! We produce viral 9:16 vertical videos (Shorts/Reels) for early-stage founders. How can I help with pricing, video policies, or booking a campaign?'}}

Customer: What aspect ratio and resolution do you deliver for YouTube Shorts?
   {'classify': {'intent': 'faq'}}
   {'faq': {'reply': 'We deliver YouTube Shorts in **9:16 vertical aspect ratio** at **1080×1920 resolution (60 fps)**, optimized for Shorts, Reels, and TikTok.'}}

Customer: I'm Sanjay from DevPulse. Please book short script writing for YouTube Shorts by 15 Dec.
   {'classify': {'intent': 'order'}}
   {'order': {'reply': 'Order confirmed! Short script writing for DevPulse on YouTube Shorts by 15 Dec. Total: Rs 700.'}}

Customer: Are you open on Sunday and how much is viral hook generation?
   {'classify': {'intent': 'faq'}}
   {'faq': {'reply': "Yes, we're open Sunday from 10 am to 2 pm. Viral hook generation costs Rs 400."}}
```

---

## 🚀 How to Run

### In Google Colab
1. Click the **Open In Colab** badge in [`Marketing_Workflow_and_LangGraph.ipynb`](file:///c:/Skills/Agentic_AI_Workshop/Day_6/Marketing_Workflow_and_LangGraph.ipynb).
2. Add `OPENROUTER_API_KEY` and `GROQ_API_KEY` to **Colab Secrets (key icon)**.
3. Click `Runtime -> Run all` and approve the Google account authentication prompt.

### Locally
```bash
jupyter notebook Day_6/Marketing_Workflow_and_LangGraph.ipynb
```
