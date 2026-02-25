from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class BankConfig(Base):
    """Bank chatbot configuration"""
    __tablename__ = "bank_config"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("banks.id"), unique=True, nullable=False)
    welcome_message = Column(Text, default="👋 Hi there! I am your banking assistant. How can I help you today?")
    disclaimer_message = Column(Text, default="This chatbot is powered by AI. Some information may be incorrect.")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class MenuItem(Base):
    """Hierarchical menu structure"""
    __tablename__ = "menu_items"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("banks.id"), nullable=False)
    parent_id = Column(Integer, ForeignKey("menu_items.id"), nullable=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    icon = Column(String(50), nullable=True)
    order_index = Column(Integer, default=0)
    tool_id = Column(Integer, ForeignKey("ai_tools.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AITool(Base):
    """Available AI tools"""
    __tablename__ = "ai_tools"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    display_name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    requires_account_number = Column(Boolean, default=True)
    requires_otp = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class BankTool(Base):
    """Bank-specific tool configuration"""
    __tablename__ = "bank_tools"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("banks.id"), nullable=False)
    tool_id = Column(Integer, ForeignKey("ai_tools.id"), nullable=False)
    is_enabled = Column(Boolean, default=True)
    api_endpoint = Column(Text, nullable=True)
    api_method = Column(String(10), default="POST")
    api_headers = Column(Text, nullable=True)
    parameter_mapping = Column(Text, nullable=True)
    response_mapping = Column(Text, nullable=True)
    
    # Advanced Security Config
    requires_verification = Column(Boolean, default=False)
    verification_api = Column(Text, nullable=True)
    
    requires_otp = Column(Boolean, default=False)
    otp_channel = Column(String(20), default="mobile")
    otp_gen_api = Column(Text, nullable=True)
    otp_verify_api = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class CustomerAccount(Base):
    """Demo customer accounts"""
    __tablename__ = "customer_accounts"
    
    id = Column(Integer, primary_key=True, index=True)
    account_number = Column(String(10), unique=True, nullable=False)
    customer_name = Column(String(255), nullable=False)
    balance = Column(Float, default=0.0)
    mobile_number = Column(String(20), nullable=True)
    email = Column(String(255), nullable=True)
    is_mobank_subscribed = Column(Boolean, default=False)
    is_mobank_blocked = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ToolSession(Base):
    """Track tool execution sessions"""
    __tablename__ = "tool_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(255), nullable=False)
    tool_name = Column(String(100), nullable=False)
    state = Column(String(50), default="account_input")  # account_input, otp_verification, completed
    account_number = Column(String(10), nullable=True)
    otp_sent = Column(String(10), nullable=True)
    data = Column(Text, nullable=True)  # JSON data
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class FAQ(Base):
    """Frequently Asked Questions"""
    __tablename__ = "faqs"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("banks.id"), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    keywords = Column(Text, nullable=True)  # Comma-separated keywords
    category = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AgentWorkflow(Base):
    """Admin-defined dynamic workflows"""
    __tablename__ = "agent_workflows"

    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("banks.id"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    # trigger_phrases: JSON list of phrases to match user intent
    trigger_phrases = Column(Text, default="[]") 
    # steps: JSON blob defining the workflow steps
    steps = Column(Text, nullable=False) 
    final_tool = Column(String(100), nullable=True)
    initial_message = Column(Text, nullable=True) # Message to show when workflow starts
    success_message = Column(Text, nullable=True) # Message to show on success
    failure_message = Column(Text, nullable=True) # Message to show on failure
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
