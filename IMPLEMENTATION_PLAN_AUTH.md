# Complete Authentication & Authorization Implementation Plan

## Overview
Implementing a full auth system with:
- Admin login (super admin)
- Bank-level admin login
- Role-based access control
- LLM configuration per bank (primary + fallback)
- Analytics dashboard with token tracking and billing

## Completed Steps

### ✅ 1. Database Schema Updates
- Added `ChatLog` model for tracking all chat interactions
- Updated `Bank` model with:
  - `primary_llm_provider`, `primary_llm_model`, `primary_llm_api_key`
  - `fallback_llm_provider`, `fallback_llm_model`, `fallback_llm_api_key`
- Updated database schema in SQLite
- Created analytics schemas

### ✅ 2. Updated Pydantic Schemas
- Updated `BankBase` and `BankUpdate` with LLM fields
- Created `ChatLogResponse` and `BankAnalytics` schemas

## Remaining Implementation Steps

### 3. Update Auth API (`app/api/auth.py`)
**Status**: Partially complete
**TODO**:
- Add login endpoint with JWT tokens
- Add middleware to protect routes
- Update dependencies to check user roles
- Add password reset functionality

### 4. Create Analytics API (`app/api/analytics.py`)
**Status**: Not started
**Features needed**:
- GET `/api/analytics/bank/{bank_id}/stats` - Overall statistics
- GET `/api/analytics/bank/{bank_id}/chat-logs` - Recent chat logs
- GET `/api/analytics/bank/{bank_id}/token-usage` - Token usage over time
- GET `/api/analytics/bank/{bank_id}/billing` - Billing information

### 5. Update LLM Service
**Status**: Not started
**Changes needed**:
- Accept bank-specific LLM configuration
- Implement primary/fallback logic
- Log all requests to `ChatLog` table
- Track tokens and response time

### 6. Update Chat API
**Status**: Not started
**Changes needed**:
- Get bank's LLM config from database
- Pass config to LLM service
- Log every chat interaction
- Handle fallback on primary LLM failure

### 7. Frontend - Login Page
**Status**: Not started
**Pages needed**:
- `/login` - Login form
- Store JWT token in localStorage
- Add auth context/provider

### 8. Frontend - Admin Dashboard
**Status**: Partially complete (exists but no auth)
**Updates needed**:
- Protect with auth middleware
- Add logout button
- Show current user info

### 9. Frontend - Bank Admin Dashboard
**Status**: Not started
**New pages needed**:
- `/bank-admin/dashboard` - Overview with analytics
- `/bank-admin/llm-config` - LLM configuration form
- `/bank-admin/chat-logs` - View chat history
- `/bank-admin/analytics` - Detailed analytics
- `/bank-admin/billing` - Token usage and costs

### 10. LLM Configuration UI
**Status**: Not started
**Features**:
- Dropdown for LLM provider (Gemini, OpenAI, Anthropic, Ollama)
- Dropdown for model (based on provider)
- API key input fields
- Primary and Fallback configuration
- Test connection button

## LLM Models to Support

### Gemini
- gemini-2.5-flash
- gemini-2.5-pro
- gemini-2.0-flash
- gemini-pro-latest

### OpenAI
- gpt-4o
- gpt-4-turbo
- gpt-3.5-turbo

### Anthropic
- claude-3-5-sonnet-20241022
- claude-3-opus-20240229
- claude-3-haiku-20240307

### Ollama (Local)
- llama3
- mistral
- codellama

## Security Considerations
1. Hash all passwords with bcrypt
2. Use JWT tokens with expiration
3. Implement CORS properly
4. Validate all inputs
5. Rate limiting on auth endpoints
6. Encrypt API keys in database (optional but recommended)

## Next Immediate Steps
1. Complete auth.py with login/logout
2. Create analytics API
3. Update LLM service with bank-specific config
4. Create login page
5. Create bank admin dashboard

Would you like me to proceed with implementing these step by step?
