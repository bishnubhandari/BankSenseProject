from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import ChatSession, User, ChatMessage
from app.schemas import AgentSessionResponse, DetailedChatMessage
from app.api.auth import get_current_active_user
from typing import List
from datetime import datetime
from app.services.socket_manager import manager
import uuid

router = APIRouter()

@router.get("/queue", response_model=List[AgentSessionResponse])
async def get_queue(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get sessions waiting for an agent"""
    # Filter by user's bank
    # status='waiting_for_agent'
    
    if current_user.role == 'admin':
        # Admin sees all? Or restrict to specific bank? Admin dashboard usually context aware.
        # For simplicity, assuming agent is logged in context of a bank or we use their linked bank.
        # But 'admin' might not have bank_id set.
        pass
    
    # Assuming standard agent flow: user has bank_id
    if not current_user.bank_id and current_user.role != 'admin':
         raise HTTPException(status_code=400, detail="User not associated with a bank")

    bank_id = current_user.bank_id
    
    query = db.query(ChatSession).filter(
        ChatSession.status == "waiting_for_agent"
    )
    
    if current_user.role != 'admin':
        query = query.filter(ChatSession.bank_id == bank_id)
        
    sessions = query.all()
    return sessions

@router.get("/my-chats", response_model=List[AgentSessionResponse])
async def get_my_chats(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get sessions assigned to current agent"""
    sessions = db.query(ChatSession).filter(
        ChatSession.assigned_agent_id == current_user.id,
        ChatSession.status == "agent_assigned" # Only active ones
    ).all()
    return sessions

@router.post("/claim/{session_id}")
async def claim_chat(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    if session.status != "waiting_for_agent":
        raise HTTPException(status_code=400, detail="Session not available for claim")
        
    session.assigned_agent_id = current_user.id
    session.status = "agent_assigned"
    
    # Auto-send Intro Message
    intro_text = f"{current_user.full_name or 'Agent'} has joined the conversation. How can I help you today?"
    
    # Save to SQL
    new_msg = ChatMessage(
        id=str(uuid.uuid4()),
        session_id=session_id,
        sender_type="agent",
        sender_id=current_user.id,
        content=intro_text,
        is_read=False,
        message_metadata={"type": "system_notification"}
    )
    db.add(new_msg)
    
    # Sync to JSON
    try:
        current_msgs = list(session.messages) if session.messages else []
        current_msgs.append({
            "role": "assistant",
            "content": intro_text,
            "timestamp": datetime.utcnow().isoformat()
        })
        session.messages = current_msgs
        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(session, "messages")
    except Exception as e:
        print(f"Error syncing intro msg: {e}")

    db.commit()
    
    # Broadcast to User
    await manager.send_personal_message_to_user({
        "type": "new_message",
        "content": intro_text,
        "sender_type": "agent",
        "sender_name": current_user.full_name or "Agent",
        "timestamp": str(new_msg.created_at)
    }, session_id)

    return {"message": "Chat claimed", "session_id": session_id}

@router.post("/close/{session_id}")
async def close_chat(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    if session.assigned_agent_id != current_user.id and current_user.role != 'admin':
        raise HTTPException(status_code=403, detail="Not authorized")
        
    session.status = "closed"
    
    # Auto-send Termination Message
    term_text = f"This chat session has been terminated by {current_user.full_name or 'the agent'}. Thank you for contacting us."
    
    # Save to SQL
    new_msg = ChatMessage(
        id=str(uuid.uuid4()),
        session_id=session_id,
        sender_type="agent",
        sender_id=current_user.id,
        content=term_text,
        is_read=False,
        message_metadata={"type": "system_notification"}
    )
    db.add(new_msg)
    
    # Sync to JSON
    try:
        current_msgs = list(session.messages) if session.messages else []
        current_msgs.append({
            "role": "assistant",
            "content": term_text,
            "timestamp": datetime.utcnow().isoformat()
        })
        session.messages = current_msgs
        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(session, "messages")
    except Exception as e:
        print(f"Error syncing term msg: {e}")

    db.commit()

    # Broadcast to User
    await manager.send_personal_message_to_user({
        "type": "new_message",
        "content": term_text,
        "sender_type": "agent",
        "sender_name": current_user.full_name or "Agent",
        "timestamp": str(new_msg.created_at)
    }, session_id)

    return {"message": "Chat closed"}

@router.post("/transfer/{session_id}")
async def transfer_chat(
    session_id: str,
    target_queue: str = "supervisor", # Default escalate
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    # Unassign
    session.assigned_agent_id = None
    session.status = "waiting_for_agent"
    session.queue_id = target_queue
    session.priority = 2 # High priority
    
    db.commit()
    
    # Notify all agents
    await manager.broadcast_to_agents({"type": "new_ticket"}, session.bank_id)
    
    return {"message": "Chat transferred"}

@router.get("/history/{session_id}", response_model=List[DetailedChatMessage])
async def get_chat_history(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    # Verify access
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if current_user.role != 'admin' and session.bank_id != current_user.bank_id:
        raise HTTPException(status_code=403, detail="Access denied")

    # Fetch from ChatMessage table
    sql_messages = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at).all()
    
    # Hybrid Merge Logic: Combine SQL (Primary) with JSON (Backup/Legacy)
    json_messages = session.messages or []
    
    final_messages = list(sql_messages)
    
    # Create a set of signatures for existing SQL messages to avoid duplicates
    # Signature: (content, sender_type)
    # Note: We need to handle 'assistant' mapping carefully.
    existing_signatures = set()
    for m in final_messages:
        # SQL sender_types: user, bot, agent
        existing_signatures.add((m.content, m.sender_type))
        # Also add 'assistant' equiv for bot/agent
        if m.sender_type in ['bot', 'agent']:
             existing_signatures.add((m.content, 'assistant'))

    legacy_msgs_objects = []
    for i, m in enumerate(json_messages):
        role = m.get('role')
        content = m.get('content')
        timestamp = m.get('timestamp')
        
        # Map role 'assistant' -> 'bot' for consistency in display
        # If it was an agent, SQL should have it. If SQL missed it, 'bot' is a safe fallback for display.
        mapped_sender = "user" if role == "user" else "bot"
        
        # Check if this message already exists in SQL results
        # We check both exact mapped type and raw role match
        if (content, mapped_sender) not in existing_signatures and (content, role) not in existing_signatures:
             # Logic to parse timestamp string to datetime for sorting
             created_dt = session.created_at
             if timestamp and isinstance(timestamp, str):
                 try:
                     created_dt = datetime.fromisoformat(timestamp)
                 except: pass
             elif timestamp and isinstance(timestamp, datetime):
                 created_dt = timestamp

             legacy_msgs_objects.append(DetailedChatMessage(
                id=f"legacy-{i}",
                session_id=session_id,
                sender_type=mapped_sender,
                content=content,
                created_at=created_dt,
                is_read=True
             ))
             
             
    final_messages.extend(legacy_msgs_objects)
    
    # Merge and Sort
    final_messages.sort(key=lambda x: x.created_at if isinstance(x.created_at, datetime) else datetime.fromisoformat(str(x.created_at)) if x.created_at else datetime.min)
    
    return final_messages

# --- New Features ---
from fastapi import File, UploadFile
import shutil
import os
from app.config import settings
from app.models import CannedResponse
from pydantic import BaseModel

class CannedResponseCreate(BaseModel):
    category: str
    title: str
    content: str
    shortcut: str = None

@router.get("/canned-responses")
async def get_canned_responses(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not current_user.bank_id and current_user.role != 'admin':
        return []
    
    query = db.query(CannedResponse)
    if current_user.role != 'admin':
        query = query.filter(CannedResponse.bank_id == current_user.bank_id)
    return query.all()

@router.post("/canned-responses")
async def create_canned_response(
    data: CannedResponseCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not current_user.bank_id and current_user.role != 'admin':
        raise HTTPException(status_code=400, detail="User has no bank context")

    resp = CannedResponse(
        bank_id=current_user.bank_id if current_user.bank_id else 1, # Default fallback
        category=data.category,
        title=data.title,
        content=data.content
    )
    db.add(resp)
    db.commit()
    db.refresh(resp)
    return resp

@router.put("/canned-responses/{resp_id}")
async def update_canned_response(
    resp_id: int,
    data: CannedResponseCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    resp = db.query(CannedResponse).filter(CannedResponse.id == resp_id).first()
    if not resp:
        raise HTTPException(status_code=404, detail="Not found")
    
    resp.category = data.category
    resp.title = data.title
    resp.content = data.content
    db.commit()
    return resp

@router.delete("/canned-responses/{resp_id}")
async def delete_canned_response(
    resp_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
     resp = db.query(CannedResponse).filter(CannedResponse.id == resp_id).first()
     if not resp:
         raise HTTPException(status_code=404, detail="Not found")
     db.delete(resp)
     db.commit()
     return {"message": "Deleted"}

@router.get("/history/by-mobile/{mobile_number}", response_model=List[AgentSessionResponse])
async def get_history_by_mobile(
    mobile_number: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not current_user.bank_id and current_user.role != 'admin':
        raise HTTPException(status_code=403, detail="Access denied")

    # JSON Query for Postgres
    sessions = db.query(ChatSession).filter(
        ChatSession.bank_id == current_user.bank_id,
        ChatSession.user_context['mobile_number'].astext == mobile_number
    ).order_by(ChatSession.created_at.desc()).all()
    
    return sessions

@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user)
):
    filename = f"{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Backend URL might be localhost:8000
    base_url = "http://127.0.0.1:8000" 
    url = f"{base_url}/uploads/{filename}"
    return {"url": url, "filename": file.filename, "content_type": file.content_type}
