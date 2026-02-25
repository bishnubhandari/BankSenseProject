# Enterprise Multi-Tenant User & Role Management System Design
## Target Domain: Banking (Bankify / BankSense)

This document outlines the architectural design for a robust, secure, and scalable User & Role Management system tailored for a multi-tenant banking application.

---

### 1. Multi-Tenant Architecture

The system follows a **Virtual Multi-Tenancy** model where all tenants (Banks) share the same database and application infrastructure, but data is strictly isolated logically via a `bank_id`.

*   **Tenant Root:** The `Bank` entity is the root tenant.
*   **User Isolation:** Every user (except System Super Admins) must belong to exactly one Bank.
*   **Role Logic:** Roles can be defined globally (System Roles) or locally per Bank (Custom Roles).

---

### 2. Entity Definitions

We look to use **UUIDs (v4)** for all primary keys to ensure global uniqueness and security (non-guessable IDs), which is a standard best practice for enterprise systems.

#### 2.1 Bank (Tenant)
Represents the financial institution.

| Field Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Unique Tenant ID |
| `name` | VARCHAR(255) | NOT NULL | Bank Name (e.g., "Jyoti Bikash Bank") |
| `slug` | VARCHAR(100) | UNIQUE, NOT NULL | URL-friendly identifier |
| `status` | ENUM | 'active', 'inactive', 'suspended' | Bank subscription status |
| `config` | JSONB | - | Theme, LLM settings, MFA policies |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | - |

#### 2.2 Branch
Physical or logical operating units within a Bank.

| Field Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Unique Branch ID |
| `bank_id` | UUID | FK -> Bank.id | Tenant Association |
| `name` | VARCHAR(100) | NOT NULL | e.g. "Kathmandu Main Branch" |
| `code` | VARCHAR(20) | - | Internal Branch Code |
| `location` | VARCHAR(255) | - | Physical Address |

#### 2.3 User
The actor in the system.

| Field Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Unique User ID |
| `bank_id` | UUID | FK -> Bank.id | **Tenant Isolation Root** |
| `branch_id` | UUID | FK -> Branch.id | Optional Branch Assignment |
| `email` | VARCHAR(255) | UNIQUE (per bank), NOT NULL | Login Credential |
| `password_hash` | VARCHAR(255) | NOT NULL | Bcrypt/Argon2 Hash |
| `full_name` | VARCHAR(100) | NOT NULL | - |
| `mfa_enabled` | BOOLEAN | DEFAULT FALSE | Is 2FA active? |
| `mfa_secret` | VARCHAR(255) | - | Encrypted TOGP Secret |
| `is_super_admin`| BOOLEAN | DEFAULT FALSE | Flag for Global System Admins |
| `status` | ENUM | 'active', 'locked', 'suspended', 'deleted' | - |

#### 2.4 Role
Defines a set of permissions.

| Field Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Unique Role ID |
| `bank_id` | UUID | FK -> Bank.id, NULLABLE | NULL = Global System Role |
| `name` | VARCHAR(50) | NOT NULL | e.g. "Teller", "Branch Manager" |
| `description` | VARCHAR(255)| - | Human readable purpose |
| `is_system` | BOOLEAN | DEFAULT FALSE | If true, cannot be deleted |

#### 2.5 Permission
Granular access control markers.

| Field Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Unique Permission ID |
| `scope` | VARCHAR(50) | NOT NULL | domain (e.g. "loans", "users") |
| `action` | VARCHAR(50) | NOT NULL | read, write, approve, etc. |
| `codename` | VARCHAR(100)| UNIQUE | e.g. `loans.approve` |
| `description` | VARCHAR(255)| - | - |

#### 2.6 Junction Tables
*   **`user_roles`**: `user_id` (FK), `role_id` (FK). *Map Many-to-Many.*
*   **`role_permissions`**: `role_id` (FK), `permission_id` (FK). *Map Many-to-Many.*

---

### 3. Permission Catalog (Banking Domain)

| Domain | Key (Codename) | Description |
| :--- | :--- | :--- |
| **Users** | `users.view` | View user list and details |
| | `users.create` | Create new bank employees |
| | `users.update` | Edit user profiles |
| | `users.delete` | Soft delete users |
| | `users.reset_pass` | Trigger password reset |
| **Roles** | `roles.view` | View available roles |
| | `roles.manage` | Create/Edit custom roles |
| **Accounts** | `accounts.view_basic` | View basic account info (masked numbers) |
| | `accounts.view_full` | View full account details (sensitive) |
| | `accounts.freeze` | Freeze/Unlock customer accounts |
| | `accounts.kyc_approve` | Approve KYC documents |
| **Transactions**| `trans.view` | View transaction history |
| | `trans.deposit` | Perform cash deposit |
| | `trans.withdraw` | Perform cash withdrawal |
| | `trans.transfer` | Init internal transfers |
| | `trans.approve_tier1` | Approve trans > $10k |
| | `trans.approve_tier2` | Approve trans > $100k |
| **Loans** | `loans.view` | View loan applications |
| | `loans.initiate` | Start new loan application |
| | `loans.assess` | Add risk assessment notes |
| | `loans.approve` | Final loan approval |
| | `loans.reject` | Reject loan application |
| **Reports** | `reports.view_daily`| Daily transaction reports |
| | `reports.view_audit` | Security audit logs |
| **Branch** | `branch.view` | View branch stats |
| | `branch.manage` | Manage branch settings (Manager only) |
| **System** | `system.config` | Manage Bank configuration (Admin only) |

---

### 4. Standard Role Definitions

#### A. System Super Admin (Global)
*   **Scope:** Cross-tenant (System owner)
*   **Permissions:** `*` (All permissions), plus capability to create Banks.

#### B. Bank Admin (Tenant Owner)
*   **Scope:** Single Bank (Tenant)
*   **Permissions:** `users.*`, `roles.*`, `reports.view_audit`, `system.config`, `branch.manage`.
*   **Description:** IT Administrator for the bank.

#### C. Branch Manager
*   **Scope:** Single Branch
*   **Permissions:** `users.view`, `accounts.*` (incl freeze), `loans.approve`, `trans.approve_tier1`, `reports.view_daily`.
*   **Description:** Operational head of a branch.

#### D. Teller / Front Desk
*   **Scope:** Operational
*   **Permissions:** `accounts.view_basic`, `trans.deposit`, `trans.withdraw`, `trans.transfer`, `loans.initiate`.
*   **Description:** Handle day-to-day customer transactions.

#### E. Loan Officer
*   **Scope:** Departmental
*   **Permissions:** `loans.view`, `loans.assess`, `accounts.view_full`.
*   **Description:** Process and assess credit worthiness.

#### F. Auditor
*   **Scope:** Read-Only compliance
*   **Permissions:** `accounts.view_basic`, `trans.view`, `loans.view`, `reports.view_daily`, `reports.view_audit`.
*   **Description:** External or internal compliance officer.

---

### 5. ER Diagram (Mermaid)

```mermaid
erDiagram
    BANK ||--o{ BRANCH : "has"
    BANK ||--o{ USER : "employs"
    BANK ||--o{ ROLE : "defines"
    
    BRANCH ||--o{ USER : "locations"
    
    USER ||--o{ USER_ROLE : "has"
    ROLE ||--o{ USER_ROLE : "assigned_to"
    
    ROLE ||--o{ ROLE_PERMISSION : "contains"
    PERMISSION ||--o{ ROLE_PERMISSION : "granted_via"

    BANK {
        uuid id PK
        string name
        string slug
    }
    
    USER {
        uuid id PK
        uuid bank_id FK
        uuid branch_id FK
        string email
        string password_hash
    }
    
    ROLE {
        uuid id PK
        uuid bank_id FK
        string name
        boolean is_system
    }

    PERMISSION {
        uuid id PK
        string codename
    }
```

---

### 6. SQL Schema (PostgreSQL)

```sql
-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE banks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    config JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE branches (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    bank_id UUID REFERENCES banks(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    location VARCHAR(255)
);

CREATE TABLE roles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    bank_id UUID REFERENCES banks(id) ON DELETE CASCADE, -- Nullable for Global Roles
    name VARCHAR(50) NOT NULL,
    description TEXT,
    is_system BOOLEAN DEFAULT FALSE,
    UNIQUE(bank_id, name) -- Role names unique per bank
);

CREATE TABLE permissions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    codename VARCHAR(100) UNIQUE NOT NULL, -- e.g. "loans.approve"
    description TEXT
);

CREATE TABLE role_permissions (
    role_id UUID REFERENCES roles(id) ON DELETE CASCADE,
    permission_id UUID REFERENCES permissions(id) ON DELETE CASCADE,
    PRIMARY KEY (role_id, permission_id)
);

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    bank_id UUID REFERENCES banks(id) ON DELETE CASCADE, -- Tenant isolation
    branch_id UUID REFERENCES branches(id) ON DELETE SET NULL,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    mfa_secret VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    is_deleted BOOLEAN DEFAULT FALSE,
    UNIQUE(bank_id, email) -- Email unique within a bank
);

CREATE TABLE user_roles (
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    role_id UUID REFERENCES roles(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, role_id)
);

CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    bank_id UUID REFERENCES banks(id),
    user_id UUID REFERENCES users(id),
    action VARCHAR(50) NOT NULL, -- "create_user", "approve_loan"
    resource_id UUID, -- ID of the object affected
    details JSONB, -- Previous vs New values
    ip_address VARCHAR(45),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

---

### 7. API Design & Payloads

#### Endpoints
*   `GET /api/users` - List users (filtered by bank automatically)
*   `POST /api/users` - Create user
*   `GET /api/roles` - List available roles (Global + Bank Specific)
*   `POST /api/roles` - Create custom role
*   `GET /api/permissions` - List all definitions

#### Example User Payload (JSON)
```json
{
  "full_name": "Ram Bahadur",
  "email": "ram.b@jyotibank.com",
  "password": "TemporaryPassword123!",
  "branch_id": "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11",
  "role_ids": ["bd8234-...", "12345-..."] 
}
```

#### Example Role Payload
```json
{
  "name": "Senior Loan Officer",
  "description": "Can approve loans up to 10 Lakhs",
  "permissions": [
    "loans.view",
    "loans.assess",
    "loans.approve",
    "accounts.view_full"
  ]
}
```

---

### 8. Security & Compliance Best Practices

1.  **MFA (Multi-Factor Authentication):**
    *   Mandatory for all `BankAdmin` and `BranchManager` roles.
    *   Recommended for all users.
    *   Implementation: Database stores a base32 secret. Verify TOTP (Time-based One-Time Password) on login using Google Authenticator standard.

2.  **Audit Logging (Immutable):**
    *   Every write operation (POST, PUT, DELETE) MUST generate an `audit_log` entry.
    *   Logs must include: `Actor`, `Action`, `Timestamp`, and `Diff` (what changed).
    *   Logs should be stored in a write-only / append-only storage for high compliance.

3.  **Data Masking:**
    *   APIs should never return full PII/Account numbers unless the user has specific `view_full` permissions.
    *   Frontend should display `XXXX-XXXX-1234`.
    *   Backend schema `UserResponse` should have logic: `if not has_perm('view_full'): mask(account_num)`.

4.  **Principle of Least Privilege:**
    *   Default new users to `active: false` or a generic `Guest` role until explicitly assigned.
    *   System Super Admins should not have access to Bank Customer Data by default (separation of concern).

5.  **Session Management:**
    *   Short-lived Access Tokens (15 mins).
    *   Secure (HttpOnly) Refresh Tokens.
    *   Absolute session timeout (e.g., 8 hours).
    *   Concurrent login limits (optional for high security).
