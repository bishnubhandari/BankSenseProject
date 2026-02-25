from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, JSON, Table
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


# Association Table for Role-Permissions
role_permissions = Table('role_permissions', Base.metadata,
    Column('role_id', Integer, ForeignKey('roles.id', ondelete="CASCADE")),
    Column('permission_id', Integer, ForeignKey('permissions.id', ondelete="CASCADE"))
)


class Permission(Base):
    """Permission model for granular access control"""
    __tablename__ = "permissions"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False) # e.g. "Create User"
    codename = Column(String(50), unique=True, nullable=False) # e.g. "user.create"
    description = Column(String(255), nullable=True)


class Branch(Base):
    """Branch model for bank locations"""
    __tablename__ = "branches"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("banks.id"), nullable=False)
    name = Column(String(100), nullable=False)
    code = Column(String(20), nullable=True)
    location = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    bank = relationship("Bank", back_populates="branches")
    users = relationship("User", back_populates="branch")


class Role(Base):
    """Role model for grouping permissions"""
    __tablename__ = "roles"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("banks.id"), nullable=True) # Null = Global System Role
    name = Column(String(50), nullable=False) # Not unique globally anymore, unique per bank+global
    description = Column(String(255), nullable=True)
    is_system = Column(Boolean, default=False) # If true, cannot be deleted
    
    # Relationships
    permissions = relationship("Permission", secondary=role_permissions, backref="roles")
    users = relationship("User", back_populates="role_model")
    bank = relationship("Bank", back_populates="roles")


class User(Base):
    """User model for authentication"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("banks.id"), nullable=True) # Tenant Link
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True) # Branch Link
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="user")  # Deprecated
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=True) 
    
    full_name = Column(String(100), nullable=True)
    mfa_enabled = Column(Boolean, default=False)
    mfa_secret = Column(String(255), nullable=True)
    
    is_active = Column(Boolean, default=True)
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    banks = relationship("Bank", back_populates="owner", foreign_keys="[Bank.owner_id]") 
    bank_details = relationship("Bank", foreign_keys=[bank_id], backref="users_list")
    
    role_model = relationship("Role", back_populates="users")
    branch = relationship("Branch", back_populates="users")


class AuditLog(Base):
    """Immutable Audit Logs"""
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("banks.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String(50), nullable=False) # e.g. "create_user"
    resource_type = Column(String(50), nullable=True) # e.g. "user"
    resource_id = Column(String(50), nullable=True) # ID of affected object
    details = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Bank(Base):
    """Bank model for storing bank information"""
    __tablename__ = "banks"
    
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Admin Owner
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    logo_url = Column(Text, nullable=True)
    bot_name = Column(String(100), default="AI Assistant")
    bot_avatar_url = Column(Text, nullable=True)
    welcome_message = Column(Text, default="How can I help you today?")
    website_url = Column(Text, nullable=False)
    sitemap_url = Column(Text, nullable=True)
    theme_color = Column(String(20), default="#3b82f6")
    
    # LLM Configuration
    llm_mode = Column(String(20), default="central")
    primary_llm_provider = Column(String(50), default="gemini")
    primary_llm_model = Column(String(100), default="gemini-2.5-flash")
    primary_llm_api_key = Column(String(500), nullable=True)
    
    fallback_llm_provider = Column(String(50), nullable=True)
    fallback_llm_model = Column(String(100), nullable=True)
    fallback_llm_api_key = Column(String(500), nullable=True)
    
    config = Column(JSON, nullable=True) # For flexible config (MFA policy etc)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    owner = relationship("User", back_populates="banks", foreign_keys=[owner_id])
    roles = relationship("Role", back_populates="bank")
    branches = relationship("Branch", back_populates="bank")
    scraping_jobs = relationship("ScrapingJob", back_populates="bank", cascade="all, delete-orphan")
    scraped_content = relationship("ScrapedContent", back_populates="bank", cascade="all, delete-orphan")
    chat_logs = relationship("ChatLog", back_populates="bank", cascade="all, delete-orphan")
    canned_responses = relationship("CannedResponse", back_populates="bank", cascade="all, delete-orphan")


class ChatLog(Base):
    """Chat log model for tracking token usage and billing"""
    __tablename__ = "chat_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("banks.id"), nullable=False)
    session_id = Column(String(255), nullable=True)
    user_message = Column(Text, nullable=False)
    assistant_response = Column(Text, nullable=False)
    llm_provider = Column(String(50), nullable=False)  # Which LLM was used
    llm_model = Column(String(100), nullable=False)
    tokens_used = Column(Integer, default=0)  # Total tokens (input + output)
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    response_time_ms = Column(Integer, default=0)  # Response time in milliseconds
    decision_metadata = Column(JSON, nullable=True) # Audit metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    bank = relationship("Bank", back_populates="chat_logs")


class ScrapingJob(Base):
    """Scraping job model for tracking scraping operations"""
    __tablename__ = "scraping_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("banks.id"), nullable=False)
    status = Column(String(50), default="pending")  # pending, running, completed, failed
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    pages_scraped = Column(Integer, default=0)
    pdfs_processed = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    bank = relationship("Bank", back_populates="scraping_jobs")


class ScrapedContent(Base):
    """Scraped content model for storing extracted data"""
    __tablename__ = "scraped_content"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("banks.id"), nullable=False)
    url = Column(Text, nullable=False)
    content_type = Column(String(50))  # html, pdf, text
    title = Column(Text, nullable=True)
    raw_content = Column(Text, nullable=True)
    processed_content = Column(Text, nullable=True)
    meta_data = Column(JSON, nullable=True)  # Renamed from metadata to avoid SQLAlchemy conflict
    scraped_at = Column(DateTime(timezone=True), server_default=func.now())
    vector_id = Column(Text, nullable=True)  # ChromaDB vector ID
    
    # Relationships
    bank = relationship("Bank", back_populates="scraped_content")


class ChatSession(Base):
    """Enterprise Chat Session with persistent state"""
    __tablename__ = "chat_sessions"
    
    id = Column(String(36), primary_key=True, index=True) # UUID
    bank_id = Column(Integer, ForeignKey("banks.id"), nullable=False)

    # Live Agent Fields
    status = Column(String(50), default="bot") # bot, waiting_for_agent, agent_assigned, closed
    assigned_agent_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    priority = Column(Integer, default=1)
    queue_id = Column(String(50), nullable=True) # e.g. "loans", "support"
    
    # State Storage (JSON)
    # Stores: [{"role": "user", "content": "..."}, ...]
    messages = Column(JSON, default=list) 
    
    # Stores: {"user_name": "John", "account_type": "savings"}
    # Stores: {"user_name": "John", "account_type": "savings", "mobile_number": "...", "internal_notes": "..."}
    user_context = Column(JSON, default=dict) 
    
    # Stores: {"current_step": "ask_amount", "data": {...}}
    workflow_state = Column(JSON, default=dict) 
    
    # Stores: {"last_tool_output": "..."}
    temporary_memory = Column(JSON, default=dict)
    
    # Summarization
    summary = Column(Text, nullable=True) # Summary of older messages
    
    # Metadata
    conversation_id = Column(String(50), unique=True, nullable=False) # For audit/compliance
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    
    # Relationships
    # Relationships
    bank = relationship("Bank")
    chat_messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")
    assigned_agent = relationship("User", foreign_keys=[assigned_agent_id])

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(String(36), primary_key=True, index=True) # UUID
    session_id = Column(String(36), ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False)
    
    sender_type = Column(String(20), nullable=False) # user, agent, bot, system
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=True) # If agent
    
    content = Column(Text, nullable=False)
    message_metadata = Column(JSON, nullable=True) # Renamed from metadata to avoid SQLAlchemy conflict
    
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    session = relationship("ChatSession", back_populates="chat_messages")
    sender = relationship("User")


class ActionToken(Base):
    """Micro-Auth Token for sensitive actions without full login"""
    __tablename__ = "action_tokens"
    
    id = Column(String(36), primary_key=True) # UUID
    session_id = Column(String(36), ForeignKey("chat_sessions.id"), nullable=False)
    scope = Column(String(50), nullable=False) # e.g. "complaint_status", "balance_check"
    expires_at = Column(DateTime(timezone=True), nullable=False)
    is_used = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    session = relationship("ChatSession")


class CannedResponse(Base):
    """Predefined responses for agents"""
    __tablename__ = "canned_responses"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("banks.id"), nullable=False)
    category = Column(String(50), nullable=False) # e.g. "Greeting"
    title = Column(String(100), nullable=False) # e.g. "Welcome Message"
    content = Column(Text, nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    bank = relationship("Bank", back_populates="canned_responses")
