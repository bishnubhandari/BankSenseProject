# Endpoint Management & Tool Catalog

## Overview
A new "API Services" module has been added to the Bank Admin portal. This allows administrators to define, configure, and test external API endpoints that will later be used by the Agentic AI tools.

## Features
1.  **Authentication Profiles**:
    *   Create reusable Auth configurations (Basic Auth, Bearer Token, API Key).
    *   Securely stored in the database.
    *   Can be linked to multiple endpoints.
    
2.  **Endpoint Catalog**:
    *   Manage a library of external APIs (GET, POST, PUT, DELETE).
    *   Define URL, Headers, Parameters, and Request Body templates.
    *   Link to an Auth Profile for automatic credential injection.

3.  **Interactive Test Runner (Postman-style)**:
    *   Test endpoints directly within the dashboard.
    *   Requests are proxied through the backend (`/api/external/test-execution`) to handle CORS and secure credentials.
    *   View Status, Response Time, and JSON Response body.
    *   View auto-generated cURL snippets.

## Technical Architecure
- **Database**: 
    - `api_auth_configs`: Stores credentials and types.
    - `api_endpoints`: Stores definitions and links to auth.
- **Backend API**: `app/api/external_apis.py` handles CRUD and the Proxy Runner.
- **Frontend**: `endpoints/page.tsx` provides the dual-pane editor.

## Next Steps
- Verify the connection for a real bank API.
- Map these endpoints to Agentic Tool definitions (Function Calling).
