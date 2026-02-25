# BankSense Live Agent Handoff Implementation Plan

## 1. Overview
This document outlines the technical implementation plan for adding Real-Time Live Agent Handoff to the BankSense platform. It builds upon the existing Multi-Tenant architecture (`Bank` entity) and RBAC system.

## 2. Architecture Changes

### A. Database Schema Updates
We need to transition from "Session-as-JSON-blob" to "Session-plus-Messages" for real-time capabilities, or hybridize them. Given the requirement for robust auditing and individual message tracking:

1.  **Update `ChatSession`**:
    *   Add `status` Enum: `['bot', 'waiting_for_agent', 'agent_assigned', 'closed', 'crisis']`.
    *   Add `assigned_agent_id` (ForeignKey to `users.id`).
    *   Add `queue_id` (Optional, if multiple queues per bank e.g. "Loans", "General").
    *   Add `priority` (Integer, default 1).

2.  **New `ChatMessage` Table** (replacing or augmenting JSON storage):
    *   Real-time messages need individual IDs and timestamps.
    *   `id` (UUID)
    *   `session_id` (FK)
    *   `sender_type` (`user`, `agent`, `bot`, `system`)
    *   `sender_id` (FK, nullable)
    *   `content` (Text)
    *   `metadata` (JSON - for attachments, tool calls)
    *   `created_at` (Timestamp)
    *   `is_read` (Boolean)

3.  **Roles & Permissions**:
    *   New Role: `Support Agent`.
    *   New Role: `Support Supervisor`.
    *   Permissions: `view_queue`, `claim_chat`, `send_message`, `transfer_chat`.
    *   *Note*: Reuse existing RBAC tables (`roles`, `permissions`).

### B. WebSocket Infrastructure (The "Router")
We will use **FastAPI WebSockets** for low-latency communication.

1.  **Connection Manager Class**:
    *   `active_connections`: Dict mapping `session_id` -> `WebSocket` (User).
    *   `agent_connections`: Dict mapping `bank_id` + `user_id` -> `WebSocket` (Agent).
    *   **Broadcasting**:
        *   When User sends msg -> Route to assigned Agent (if any).
        *   When Agent sends msg -> Route to User.
        *   When Status changes (New Ticket) -> Broadcast to ALL Agents of that `bank_id`.

2.  **Endpoints**:
    *   `WS /ws/chat/user/{session_id}`: For customers.
    *   `WS /ws/chat/agent/{bank_id}`: For agents (receives queue updates).

### C. Live Agent Console (Frontend)
Located within the existing **Bank Portal** (`/bank-admin/...`).

1.  **Dashboard (`/bank-admin/support`)**:
    *   **Queue View**: List of sessions with `status='waiting_for_agent'`.
    *   **Active Chats**: List of sessions assigned to *me*.
    *   **Metrics**: Wait time, Queue length.

2.  **Chat Interface**:
    *   Split view: Chat history vs Active Input.
    *   "Canned Responses" sidebar.
    *   "Transfer" / "Resolve" actions.
    *   User Profile view (using context variables).

## 3. Implementation Steps

### Phase 1: Database & Backend Foundations
1.  Create migration for `ChatSession` updates and `ChatMessage` table.
2.  Seed `Support Agent` role and permissions.
3.  Implement `ConnectionManager` in `app/services/socket_manager.py`.
4.  Create WebSocket endpoints in `app/api/websocket.py`.

### Phase 2: Handoff Logic
1.  create `escalate_to_human` Tool.
2.  Update `chat.py`: When tool is called -> Update session status to `waiting` -> Notify Agents via WebSocket.
3.  Implement "Fallback" routing: If no agents online, trigger "Leave a message" flow.

### Phase 3: Agent Console (Frontend)
1.  Create `AgentLayout` or use `BankAdminLayout`.
2.  Implement `SocketContext` provider for handling real-time events.
3.  Build `ChatWindow` component.
4.  Build `QueueList` component.

### Phase 4: Integration & Safety
1.  Connect "Crisis" intent to Handoff (Safety Layer).
2.  Implement PII masking helper (Middleware or Serializer level).
3.  Verify Multi-tenancy (ensure Agent A cannot see Bank B's queue).

## 4. API Specification (Draft)

*   `POST /api/chat/handoff`: Triggers escalation manually.
*   `POST /api/agent/sessions/{session_id}/claim`: Assigns to self.
*   `POST /api/agent/sessions/{session_id}/close`: Marks resolved.
*   `GET /api/agent/sessions`: List (filter by status).
*   `GET /api/chat/{session_id}/messages`: Fetch history.

## 5. Security Validation
*   **Validation**: Every WS connection verifies JWT token.
*   **Scope**: Agent WS connection validates `user.bank_id` matches usage.
*   **Audit**: All WS messages are async written to `ChatMessage` (and `ChatLog` for compliance).

## 6. Questions & Refinements
*   Should we implement a "System Bot" that stays in the chat to suggest answers (Agent Assist)? *Planned as optional.*
*   Do we need "Skill-based routing" (e.g. Card vs Loan agents)? *Start with simple Round Robin or Manual Pick.*
