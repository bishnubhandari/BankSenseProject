# Agentic AI Banking Assistant - Implementation Plan

## 📋 Requirements Summary

### 1. Bank Configuration
- ✅ Welcome message (customizable per bank)
- ✅ Disclaimer message (customizable)
- ✅ Menu structure (hierarchical, configurable)
- ✅ Tool activation (bank admin can enable/disable tools)
- ✅ Tool-to-API mapping (configure which API each tool calls)

### 2. Menu System
**Example Structure:**
```
Account Service
├── Balance Enquiry (→ Tool)
├── Account Blocked (→ Tool)
└── Cheque Request (→ Tool)

Cards
├── Card Blocked (→ Tool)
└── Card Request (→ LLM)

Mobile Banking
├── Mo Bank Registration (→ Tool)
└── Mo Bank Blocked (→ Tool)

Support
└── Complain (→ Tool)
```

### 3. Agentic AI Tools
**Required Tools:**
1. Balance Enquiry
2. Account Blocked
3. Mo Bank Registration
4. Mo Bank Blocked
5. Card Blocked
6. Cheque Request
7. Complain

**Tool Flow:**
1. Request service
2. Ask for account number
3. Validate account number (10 digits)
4. Validate from core bank (demo: mock validation)
5. Send OTP (demo: 1234)
6. Verify OTP
7. Call configured API
8. Return result

### 4. Smart Routing
- If user input matches menu name exactly → Go to menu
- If menu has tool assigned → Execute tool
- If menu has no tool → Use LLM
- If no menu match → Use LLM

## 🗄️ Database Schema

### New Tables

#### 1. `bank_config`
```sql
- id
- bank_id
- welcome_message TEXT
- disclaimer_message TEXT
- created_at
- updated_at
```

#### 2. `menu_items`
```sql
- id
- bank_id
- parent_id (NULL for root)
- title
- description
- icon
- order_index
- tool_id (NULL if no tool)
- is_active
- created_at
```

#### 3. `ai_tools`
```sql
- id
- name (balance_enquiry, account_blocked, etc.)
- display_name
- description
- requires_account_number BOOLEAN
- requires_otp BOOLEAN
- is_active BOOLEAN
```

#### 4. `bank_tools`
```sql
- id
- bank_id
- tool_id
- is_enabled BOOLEAN
- api_endpoint TEXT
- api_method (GET/POST)
- api_headers JSON
- created_at
```

#### 5. `customer_accounts` (Demo)
```sql
- id
- account_number (10 digits)
- customer_name
- balance DECIMAL
- mobile_number
- email
- is_active
```

#### 6. `tool_sessions`
```sql
- id
- session_id
- tool_name
- state (account_input, otp_verification, completed)
- account_number
- otp_sent
- data JSON
- created_at
```

## 🏗️ Backend Implementation

### 1. Models (`app/models.py`)
- BankConfig
- MenuItem
- AITool
- BankTool
- CustomerAccount
- ToolSession

### 2. APIs

#### Bank Configuration API
- `POST /api/admin/banks/{id}/config` - Update welcome/disclaimer
- `GET /api/admin/banks/{id}/config` - Get configuration

#### Menu Management API
- `GET /api/admin/banks/{id}/menu` - Get menu structure
- `POST /api/admin/banks/{id}/menu` - Create menu item
- `PUT /api/admin/banks/{id}/menu/{menu_id}` - Update menu item
- `DELETE /api/admin/banks/{id}/menu/{menu_id}` - Delete menu item

#### Tool Management API
- `GET /api/admin/tools` - List all available tools
- `GET /api/admin/banks/{id}/tools` - Get bank's tool configuration
- `PUT /api/admin/banks/{id}/tools/{tool_id}` - Configure tool

#### Chat API (Enhanced)
- `POST /api/chat/bank/{slug}` - Enhanced with menu routing & tool execution

### 3. Tool Service (`app/services/tool_service.py`)
- Tool execution engine
- Account validation
- OTP generation & verification
- API calling

### 4. Menu Service (`app/services/menu_service.py`)
- Menu matching
- Smart routing logic

## 🎨 Frontend Implementation

### 1. Bank Admin Pages

#### Menu Configuration (`/bank-admin/menu-config`)
- Tree view of menu structure
- Drag & drop reordering
- Add/Edit/Delete menu items
- Assign tools to menu items

#### Tool Configuration (`/bank-admin/tools-config`)
- List of available tools
- Enable/Disable toggles
- API endpoint configuration
- Test tool functionality

#### Chat Configuration (`/bank-admin/chat-config`)
- Welcome message editor
- Disclaimer editor
- Preview chatbot

### 2. Enhanced Chatbot UI

#### Features:
- Show menu buttons on initial load
- Breadcrumb navigation
- Back button
- Tool execution flow UI
- OTP input
- Loading states
- Success/Error messages

## 🔧 Implementation Steps

### Phase 1: Database & Models (30 min)
1. Create new tables
2. Add models
3. Create demo customer accounts

### Phase 2: Backend APIs (1 hour)
1. Bank config API
2. Menu management API
3. Tool management API
4. Tool service implementation

### Phase 3: Enhanced Chat Logic (1 hour)
1. Menu routing
2. Tool execution
3. OTP flow
4. Account validation

### Phase 4: Frontend - Admin (1.5 hours)
1. Menu configuration UI
2. Tool configuration UI
3. Chat configuration UI

### Phase 5: Frontend - Chatbot (1 hour)
1. Menu display
2. Tool execution UI
3. OTP input
4. Enhanced UX

### Phase 6: Testing & Polish (30 min)
1. Test all tools
2. Test menu navigation
3. Polish UI/UX

**Total Estimated Time: 5.5 hours**

## 🎯 Demo Flow Example

**User:** "Hi"
**Bot:** "👋 Hi there! I am NIC ASIA Saathi..."
[Shows menu buttons]

**User:** Clicks "Account Service"
**Bot:** Shows sub-menu:
- Balance Enquiry
- Account Blocked
- Cheque Request

**User:** Clicks "Balance Enquiry"
**Bot:** "Please enter your 10-digit account number"

**User:** "1234567890"
**Bot:** "We've sent an OTP to your registered mobile. Please enter it."

**User:** "1234"
**Bot:** "✅ Verified! Your account balance is NPR 50,000.00"

## 📝 Notes

- All tools follow same flow (account → OTP → API)
- Menu system is fully configurable
- Smart routing prevents unnecessary LLM calls
- Demo mode uses mock data
- Production ready with API integration points

Ready to implement? 🚀
