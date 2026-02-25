from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models import Bank, ChatLog, ScrapedContent, ScrapingJob
from app.api.auth import get_current_active_user, get_bank_owner, get_admin_user
from app.models import User
from datetime import datetime, timedelta
from typing import List

router = APIRouter()


@router.get("/bank/{bank_id}/stats")
async def get_bank_stats(
    bank_id: int,
    bank: Bank = Depends(get_bank_owner),
    db: Session = Depends(get_db)
):
    """Get overall statistics for a bank"""
    
    # Chat statistics
    total_chats = db.query(func.count(ChatLog.id)).filter(ChatLog.bank_id == bank_id).scalar() or 0
    total_tokens = db.query(func.sum(ChatLog.tokens_used)).filter(ChatLog.bank_id == bank_id).scalar() or 0
    total_input_tokens = db.query(func.sum(ChatLog.input_tokens)).filter(ChatLog.bank_id == bank_id).scalar() or 0
    total_output_tokens = db.query(func.sum(ChatLog.output_tokens)).filter(ChatLog.bank_id == bank_id).scalar() or 0
    avg_response_time = db.query(func.avg(ChatLog.response_time_ms)).filter(ChatLog.bank_id == bank_id).scalar() or 0
    
    # Today's statistics
    today = datetime.utcnow().date()
    chats_today = db.query(func.count(ChatLog.id)).filter(
        ChatLog.bank_id == bank_id,
        func.date(ChatLog.created_at) == today
    ).scalar() or 0
    
    tokens_today = db.query(func.sum(ChatLog.tokens_used)).filter(
        ChatLog.bank_id == bank_id,
        func.date(ChatLog.created_at) == today
    ).scalar() or 0
    
    # LLM usage breakdown
    primary_llm_usage = db.query(func.count(ChatLog.id)).filter(
        ChatLog.bank_id == bank_id,
        ChatLog.llm_provider == bank.primary_llm_provider
    ).scalar() or 0
    
    fallback_llm_usage = 0
    if bank.fallback_llm_provider:
        fallback_llm_usage = db.query(func.count(ChatLog.id)).filter(
            ChatLog.bank_id == bank_id,
            ChatLog.llm_provider == bank.fallback_llm_provider
        ).scalar() or 0
    
    # Content statistics
    total_documents = db.query(func.count(ScrapedContent.id)).filter(
        ScrapedContent.bank_id == bank_id
    ).scalar() or 0
    
    total_scraping_jobs = db.query(func.count(ScrapingJob.id)).filter(
        ScrapingJob.bank_id == bank_id
    ).scalar() or 0
    
    completed_jobs = db.query(func.count(ScrapingJob.id)).filter(
        ScrapingJob.bank_id == bank_id,
        ScrapingJob.status == "completed"
    ).scalar() or 0
    
    # Rough cost estimation (based on typical pricing)
    # Gemini: ~$0.001 per 1K tokens
    # OpenAI GPT-4: ~$0.03 per 1K tokens
    # This is a rough estimate
    estimated_cost_usd = (total_tokens / 1000) * 0.002  # Average estimate
    
    return {
        "total_chats": total_chats,
        "total_tokens": total_tokens,
        "total_input_tokens": total_input_tokens,
        "total_output_tokens": total_output_tokens,
        "avg_response_time_ms": round(avg_response_time, 2),
        "chats_today": chats_today,
        "tokens_today": tokens_today,
        "primary_llm_usage": primary_llm_usage,
        "fallback_llm_usage": fallback_llm_usage,
        "estimated_cost_usd": round(estimated_cost_usd, 4),
        "total_documents": total_documents,
        "total_scraping_jobs": total_scraping_jobs,
        "completed_scraping_jobs": completed_jobs
    }


@router.get("/bank/{bank_id}/chat-logs")
async def get_chat_logs(
    bank_id: int,
    limit: int = 50,
    offset: int = 0,
    bank: Bank = Depends(get_bank_owner),
    db: Session = Depends(get_db)
):
    """Get recent chat logs for a bank"""
    logs = db.query(ChatLog).filter(
        ChatLog.bank_id == bank_id
    ).order_by(ChatLog.created_at.desc()).limit(limit).offset(offset).all()
    
    return logs


@router.get("/bank/{bank_id}/token-usage")
async def get_token_usage(
    bank_id: int,
    days: int = 30,
    bank: Bank = Depends(get_bank_owner),
    db: Session = Depends(get_db)
):
    """Get token usage over time"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Group by date
    usage_by_date = db.query(
        func.date(ChatLog.created_at).label('date'),
        func.sum(ChatLog.tokens_used).label('total_tokens'),
        func.sum(ChatLog.input_tokens).label('input_tokens'),
        func.sum(ChatLog.output_tokens).label('output_tokens'),
        func.count(ChatLog.id).label('chat_count')
    ).filter(
        ChatLog.bank_id == bank_id,
        ChatLog.created_at >= start_date
    ).group_by(func.date(ChatLog.created_at)).all()
    
    return [
        {
            "date": str(row.date),
            "total_tokens": row.total_tokens or 0,
            "input_tokens": row.input_tokens or 0,
            "output_tokens": row.output_tokens or 0,
            "chat_count": row.chat_count or 0
        }
        for row in usage_by_date
    ]


@router.get("/bank/{bank_id}/billing")
async def get_billing_info(
    bank_id: int,
    bank: Bank = Depends(get_bank_owner),
    db: Session = Depends(get_db)
):
    """Get billing information"""
    
    # Current month
    now = datetime.utcnow()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    month_tokens = db.query(func.sum(ChatLog.tokens_used)).filter(
        ChatLog.bank_id == bank_id,
        ChatLog.created_at >= month_start
    ).scalar() or 0
    
    month_chats = db.query(func.count(ChatLog.id)).filter(
        ChatLog.bank_id == bank_id,
        ChatLog.created_at >= month_start
    ).scalar() or 0
    
    # Provider breakdown
    provider_usage = db.query(
        ChatLog.llm_provider,
        ChatLog.llm_model,
        func.sum(ChatLog.tokens_used).label('tokens'),
        func.count(ChatLog.id).label('requests')
    ).filter(
        ChatLog.bank_id == bank_id,
        ChatLog.created_at >= month_start
    ).group_by(ChatLog.llm_provider, ChatLog.llm_model).all()
    
    provider_breakdown = [
        {
            "provider": row.llm_provider,
            "model": row.llm_model,
            "tokens": row.tokens or 0,
            "requests": row.requests or 0,
            "estimated_cost_usd": round((row.tokens or 0) / 1000 * 0.002, 4)
        }
        for row in provider_usage
    ]
    
    total_cost = sum(p["estimated_cost_usd"] for p in provider_breakdown)
    
    return {
        "current_month": {
            "month": now.strftime("%B %Y"),
            "total_tokens": month_tokens,
            "total_chats": month_chats,
            "estimated_cost_usd": round(total_cost, 4)
        },
        "provider_breakdown": provider_breakdown
    }


@router.get("/bank/{bank_id}/scraping-logs")
async def get_scraping_logs(
    bank_id: int,
    limit: int = 20,
    bank: Bank = Depends(get_bank_owner),
    db: Session = Depends(get_db)
):
    """Get scraping job logs"""
    jobs = db.query(ScrapingJob).filter(
        ScrapingJob.bank_id == bank_id
    ).order_by(ScrapingJob.created_at.desc()).limit(limit).all()
    
    return jobs


@router.get("/bank/{bank_id}/document-index")
async def get_document_index(
    bank_id: int,
    limit: int = 100,
    bank: Bank = Depends(get_bank_owner),
    db: Session = Depends(get_db)
):
    """Get indexed documents"""
    documents = db.query(ScrapedContent).filter(
        ScrapedContent.bank_id == bank_id
    ).order_by(ScrapedContent.scraped_at.desc()).limit(limit).all()
    
    return documents
