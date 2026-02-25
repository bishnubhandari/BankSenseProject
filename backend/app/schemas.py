from pydantic import BaseModel, HttpUrl, Field
from typing import Optional, List
from datetime import datetime


# Bank Schemas
# User Schemas
class PermissionResponse(BaseModel):
    id: int
    name: str
    codename: str
    description: Optional[str] = None
    
    class Config:
        from_attributes = True

class RoleBase(BaseModel):
    name: str
    description: Optional[str] = None

class RoleCreate(RoleBase):
    pass

class RoleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    permission_ids: Optional[List[int]] = None

class RoleResponse(RoleBase):
    id: int
    permissions: List[PermissionResponse] = []
    
    class Config:
        from_attributes = True

class TokenData(BaseModel):
    email: Optional[str] = None
    
# User Schemas
class UserBase(BaseModel):
    email: str

class UserCreate(UserBase):
    password: str
    role_id: Optional[int] = None # For assigning role at creation
    bank_id: Optional[int] = None # For assigning bank at creation

class UserUpdate(BaseModel): # For updating execution
    email: Optional[str] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None
    role_id: Optional[int] = None
    bank_id: Optional[int] = None

class Token(BaseModel):
    access_token: str
    token_type: str


# Registration Schema
class BusinessRegistration(BaseModel):
    # Business Info
    business_name: str
    website_url: str
    sitemap_url: Optional[str] = None
    theme_color: str = "#1E40AF"
    
    # LLM Info
    llm_model: str = "gemini-1.5-flash"
    llm_api_key: Optional[str] = None
    
    # User Info
    email: str
    password: str
    mobile_number: Optional[str] = None


# Bank Schemas
class BankBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100)
    website_url: str
    sitemap_url: Optional[str] = None
    logo_url: Optional[str] = None
    theme_color: str = Field(default="#1E40AF", pattern="^#[0-9A-Fa-f]{6}$")
    
    # Bot Persona
    bot_name: str = "AI Assistant"
    bot_avatar_url: Optional[str] = None
    welcome_message: str = "How can I help you today?"

    # LLM Mode
    llm_mode: Optional[str] = "central"  # "central" or "bank_level"
    
    # Primary LLM Config
    primary_llm_provider: Optional[str] = "gemini"
    primary_llm_model: Optional[str] = "gemini-2.5-flash"
    primary_llm_api_key: Optional[str] = None
    
    # Fallback LLM Config
    fallback_llm_provider: Optional[str] = None
    fallback_llm_model: Optional[str] = None
    fallback_llm_api_key: Optional[str] = None
    
    is_active: bool = True


class BankCreate(BankBase):
    pass


class BankUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    slug: Optional[str] = Field(None, min_length=1, max_length=100)
    website_url: Optional[str] = None
    sitemap_url: Optional[str] = None
    logo_url: Optional[str] = None
    bot_avatar_url: Optional[str] = None
    theme_color: Optional[str] = Field(None, pattern="^#[0-9A-Fa-f]{6}$")
    
    # LLM Mode
    llm_mode: Optional[str] = None
    
    # Primary LLM Config
    primary_llm_provider: Optional[str] = None
    primary_llm_model: Optional[str] = None
    primary_llm_api_key: Optional[str] = None
    
    # Fallback LLM Config
    fallback_llm_provider: Optional[str] = None
    fallback_llm_model: Optional[str] = None
    fallback_llm_api_key: Optional[str] = None
    
    is_active: Optional[bool] = None


class BankResponse(BankBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class UserResponse(UserBase):
    id: int
    is_active: bool
    role: str # Keep for legacy compat
    role_details: Optional[RoleResponse] = Field(None, alias="role_model") 
    banks: Optional[List[BankResponse]] = []
    
    # New RBAC fields
    bank_id: Optional[int] = None # Tenant ID
    branch_id: Optional[int] = None
    full_name: Optional[str] = None
    
    class Config:
        from_attributes = True


# Scraping Job Schemas
class ScrapingJobResponse(BaseModel):
    id: int
    bank_id: int
    status: str
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    pages_scraped: int
    pdfs_processed: int
    error_message: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


# Chat Schemas
class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(user|assistant|system)$")
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: Optional[str] = None
    history: Optional[List[ChatMessage]] = []


class ChatResponse(BaseModel):
    response: str
    session_id: str
    sources: Optional[List[dict]] = []
    history: Optional[List[ChatMessage]] = []
    metadata: Optional[dict] = {}

class ContextUpdate(BaseModel):
    full_name: Optional[str] = None
    mobile_number: Optional[str] = None
    email: Optional[str] = None
    internal_notes: Optional[str] = None
    account_number: Optional[str] = None
    category: Optional[str] = None

class CompareChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    bank_slugs: Optional[List[str]] = None  # If None, compare all banks
    session_id: Optional[str] = None
    history: Optional[List[ChatMessage]] = []


# Scraped Content Schema
class ScrapedContentResponse(BaseModel):
    id: int
    bank_id: int
    url: str
    content_type: str
    title: Optional[str]
    scraped_at: datetime
    
    class Config:
        from_attributes = True


# Workflow Schemas
class WorkflowStep(BaseModel):
    id: str
    label: str
    type: str  # text, dropdown, textarea, otpStep, etc.
    validation: Optional[dict] = None  # { "regex": "...", "error": "..." }
    options: Optional[List[str]] = None  # for dropdowns


class WorkflowBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    trigger_phrases: Optional[List[str]] = []
    initial_message: Optional[str] = None
    success_message: Optional[str] = None
    failure_message: Optional[str] = None
    steps: List[WorkflowStep]
    final_tool: Optional[str] = None
    is_active: bool = True


class WorkflowCreate(WorkflowBase):
    pass


class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    trigger_phrases: Optional[List[str]] = None
    initial_message: Optional[str] = None
    success_message: Optional[str] = None
    failure_message: Optional[str] = None
    steps: Optional[List[WorkflowStep]] = None
    final_tool: Optional[str] = None
    is_active: Optional[bool] = None


class WorkflowResponse(WorkflowBase):
    id: int
    bank_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Audit / Session Admin Schemas
class AdminChatSessionResponse(BaseModel):
    id: str  # UUID
    bank_id: int
    created_at: datetime
    updated_at: datetime
    expires_at: datetime
    conversation_id: str
    
    class Config:
        from_attributes = True

class AdminChatLogResponse(BaseModel):
    id: int
    user_message: str
    assistant_response: str
    created_at: datetime
    llm_provider: Optional[str]
    llm_model: Optional[str]
    response_time_ms: Optional[int]
    decision_metadata: Optional[dict] = None # JSON
    
    class Config:
        from_attributes = True


# Live Agent Schemas

class DetailedChatMessage(BaseModel):
    id: str  # UUID
    session_id: str
    sender_type: str # user, agent, bot, system
    sender_id: Optional[int] = None
    content: str
    message_metadata: Optional[dict] = Field(None, alias="message_metadata")
    created_at: datetime
    is_read: bool

    class Config:
        from_attributes = True

class AgentSessionResponse(BaseModel):
    id: str
    bank_id: int
    status: str
    assigned_agent_id: Optional[int]
    priority: int
    queue_id: Optional[str]
    created_at: datetime
    updated_at: datetime
    user_context: Optional[dict] = None
    
    class Config:
        from_attributes = True

class ChatSessionDetailResponse(AgentSessionResponse):
    chat_messages: List[DetailedChatMessage] = []

