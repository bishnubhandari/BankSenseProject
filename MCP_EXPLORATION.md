
# Exploring Model Context Protocol (MCP) for BankSense

This document explores the potential role of an **MCP Server** within the BankSense architecture. While not required for basic chatbot functionality, MCP offers distinct advantages for **interoperability**, **internal tooling**, and **future-proofing** the platform for an agentic future.

---

## 1. What is MCP in this context?

Currently, BankSense is a "closed loop":
*   `Frontend` <-> `FastAPI` <-> `LLM`

An **MCP Server** turns BankSense into an **Open Ecosystem**:
*   `Any AI Client` (Claude Desktop, IDEs, Other Agents) <-> **`BankSense MCP`** <-> `Bank Data & Tools`

It standardizes how external "brains" can access your "tools" and "knowledge."

---

## 2. Three Concrete Use Cases for BankSense

### Use Case A: The "Headless" Super-Admin (DevOps & Support)
*Target User: Bank IT Support Staff / Developers*

Instead of building a React UI for every possible administrative task (which is expensive), you expose system internals as MCP Tools.

*   **The Workflow:** An IT admin opens **Claude Desktop** and connects it to the `BankSense MCP Server`.
*   **The Prompt:** *"Show me the last 5 failed scraped URLs for Himalayan Bank, and retry them."*
*   **The Mechanism:**
    1.  Claude Desktop sends the request to your MCP Server.
    2.  MCP Server executes `get_failed_scrapes()` and `retry_scrape_job()`.
    3.  Result is returned directly in the chat.
*   **Benefit:** Zero UI development cost for complex admin workflows. Instant "Command Line via Chat" for your team.

### Use Case B: The "Local-First" Compliance Auditor
*Target User: Risk Officers / NRB Auditors*

Compliance teams often cannot upload sensitive audit logs to the cloud. They want to work locally.

*   **The Workflow:** An Auditor runs a **Local LLM** (e.g., Llama 3 via Ollama) or a secure instance of Claude.
*   **The Connection:** They connect their local agent to the `BankSense MCP Server` (specifically the `ReadResource` capability).
*   **The Action:** The Auditor treats the BankSense Database as a "Knowledge Base."
    *   *"Summarize all chat logs from yesterday where the user expressed anger."*
    *   *"List all policy documents that mention 'KYC'."*
*   **Benefit:** Keeps the "Intelligence" local to the auditor's machine while accessing live data securely.

### Use Case C: The "Agent Aggregator" (Future Banking)
*Target User: The End Customer's Personal AI*

In the future, customers won't visit 10 different bank websites. They will have *their own* Personal AI (e.g., on their phone).

*   **The Vision:** A user tells their phone: *"Check my balance at Himalayan Bank and move $50 to my eSeqa wallet."*
*   **The Mechanism:**
    1.  The User's Personal AI connects to **Himalayan Bank's MCP Server** (hosted by BankSense).
    2.  It discovers the tools: `get_balance`, `transfer_money`.
    3.  It authenticates (OAuth).
    4.  It executes the standardized tools.
*   **Benefit:** Positions BankSense as **"Ready for the Agentic Web"**. You aren't just building a website plugin; you are building the API for future AI Agents.

---

## 3. Technical Implementation Concept

You would not rewrite your backend. You would **add a lightweight layer** next to FastAPI.

```python
# Conceptual Structure (Do not implement yet)

from mcp.server import Server
import app.services.tool_service as banking_tools

mcp = Server("BankSense-Core")

# Exposing a Tool
@mcp.tool()
async def block_card(card_number: str, reason: str):
    """Blocks a user's credit card securely."""
    # Re-use your existing logic!
    return banking_tools.execute_card_block(card_number, reason)

# Exposing a Resource
@mcp.resource("bank://logs/{date}")
async def get_logs(date: str):
    """Read audit logs for a specific date."""
    return db.query(ChatLog).filter_by(date=date).all()
```

### PROS for BankSense
1.  **Standardization:** If you build a tool once (e.g., "Check Balance"), it works for your Web Chatbot, for an Admin using Claude, and for future integrations.
2.  **Debuggability:** Developers can "chat with the database" to debug issues instantly.
3.  **No-UI Admin:** Saves weeks of frontend work for internal features.

### CONS
1.  **Auth Complexity:** You must implement robust Authentication (standard MCP doesn't solve Auth, you do). exposing "Block Card" to an open protocol is risky if not secured perfecty.
2.  **Over-Engineering:** If you only ever want a Web Chatbot, this is overkill.

## 4. Recommendation

**Keep it on the Roadmap.**

For **Phase 1 (Now)**, stick to the custom FastAPI backend to ensure tight control over security and the specific user experience.

For **Phase 2 (Enterprise Scale)**, implement an MCP Server to offer **"BankSense Admin API"**—allowing bank IT teams to integrate your AI into their own dashboards and workflows.
