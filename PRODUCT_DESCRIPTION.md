# Bankify/BankSense - Product Description & Technical Documentation

## 1. Executive Summary
Bankify (branded as **BankSense**) is a specialized **Banking Intelligence Portal** designed to revolutionize how financial institutions in Nepal engage with customers and manage internal knowledge. It aggregates multiple banks (mocked as NIC Asia, Nabil, etc.) into a single unified platform.

**Key Value Proposition:**
- **Zero-to-Hero in 5 Minutes:** A new bank can be onboarded, configured, and have a live AI chatbot ready to serve customers in under 5 minutes.
- **Agentic AI Core:** Built with advanced "Agentic" capabilities, allowing the AI not just to answer FAQs but to perform multi-step workflows (e.g., Complaint Registration) autonomously.
- **Regulatory Compliance:** Designed with the **Nepal Rastra Bank (NRB) AI Guidelines** in mind, prioritizing transparency, data privacy, and human oversight.

---

## 2. Architecture & Technology Stack

### 2.1 Backend (The Brain)
- **Framework:** FastAPI (Python) - chosen for high-performance async capabilities.
- **Database:** SQLite (for portability) / SQLAlchemy ORM.
- **AI/LLM Engine:**
  - **LangChain:** For orchestrating complex agentic flows.
  - **Gemini (Google):** Primary LLM provider for reasoning and natural language generation.
  - **Vector Search:** ChromaDB or similar (implied for RAG) to query valid bank data.
- **Security:** JWT Authentication (OAuth2) with role-based access control (Super Admin vs. Bank Admin).

### 2.2 Frontend (The Face)
- **Framework:** Next.js (React) - Server-Side Rendering (SSR) for SEO and performance.
- **Styling:** Tailwind CSS - for rapid, custom, and responsive UI design.
- **State Management:** React Query - for efficient server state synchronization.
- **Animations:** Framer Motion - for premium, "alive" UI interactions (glassmorphism, smooth transitions).

### 2.3 Agentic Workflow Engine
The core differentiator is the **Agentic Workflow Engine**:
1.  **Intent Recognition:** The AI identifies if a user wants information (FAQ) or an action (Workflow).
2.  **Structured State Machine:** For actions like "Complaint Registration", the AI enters a strict state machine (Ask Account -> Ask Issue Type -> Confirm -> Execute).
3.  **Human-in-the-Loop:** Designed to hand off critical failures to human agents (simulated).

---

## 3. Onboarding Process (The "5-Minute Promise")

1.  **Super Admin Login:** The platform owner logs in.
2.  **Create Bank:** Enters minimal details (Bank Name, Slug, Theme Color, Initial Prompt).
    *   *Time: 1 Minute*
3.  **Upload Knowledge:** Uploads PDFs/Documents (Policy, FAQs) which are instantly vector-indexed.
    *   *Time: 2 Minutes*
4.  **Configure Workflows:** Selects pre-built workflows (e.g., "Check Balance", "Complaint Register") to enable for this bank.
    *   *Time: 1 Minute*
5.  **Go Live:** The widget script is generated. The bank embeds it on their site.
    *   *Time: 1 Minute*

**Result:** A fully trained, brand-aware AI assistant is live on the bank's website.

---

## 4. Compliance with Nepal Rastra Bank (NRB) AI Guidelines
BankSense is architected to align with the core pillars of the NRB AI Guidelines (2024/25 Draft):

| NRB Guideline Pillar | BankSense Implementation |
| :--- | :--- |
| **Transparency & Explainability** | All AI responses are clearly marked. The "Chat History" feature allows admins to audit *why* an answer was given (Token usage, LLM model used). |
| **Data Privacy & Security** | Data is compartmentalized per bank. Users can request deletion. PII (Personal Identifiable Information) handling is minimized to active sessions. |
| **Human Oversight** | The **Bank Admin Dashboard** provides full visibility into all user-bot interactions. Admins can intervene or update the knowledge base instantly to correct hallucinated answers. |
| **Grievance Handling** | The "Complaint Registration" workflow acts as a direct channel for users to report AI or banking issues, ensuring accountability. |
| **Risk Management** | Configuring "Low Risk" (FAQ) vs "High Risk" (Transaction) boundaries. The system forces confirmation steps for transactional requests. |

---

## 5. Future Roadmap
- **Voice Integration:** Allow rural customers to speak in Nepali/local dialects.
- **Omnichannel:** Deploy the same bot to WhatsApp and Messenger.
- **Core Banking Integration:** Direct API hooks into real banking ledgers (currently simulated).
