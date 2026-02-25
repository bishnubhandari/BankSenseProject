# Analytics and Billing Schemas
class ChatLogResponse(BaseModel):
    id: int
    bank_id: int
    session_id: Optional[str]
    user_message: str
    assistant_response: str
    llm_provider: str
    llm_model: str
    tokens_used: int
    input_tokens: int
    output_tokens: int
    response_time_ms: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class BankAnalytics(BaseModel):
    total_chats: int
    total_tokens: int
    total_input_tokens: int
    total_output_tokens: int
    avg_response_time_ms: float
    chats_today: int
    tokens_today: int
    primary_llm_usage: int
    fallback_llm_usage: int
    estimated_cost_usd: float  # Rough estimate based on tokens
