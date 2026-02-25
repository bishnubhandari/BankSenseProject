from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, status, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from app.database import get_db
from app.services.socket_manager import manager
from app.models import ChatSession, ChatMessage, User
from jose import JWTError, jwt
from app.auth_security import SECRET_KEY, ALGORITHM
import json
import logging
import uuid
from datetime import datetime

router = APIRouter()
logger = logging.getLogger(__name__)

async def get_user_from_token(token: str, db: Session):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            return None
    except JWTError:
        return None
    except Exception:
        return None
    
    return db.query(User).filter(User.email == email).first()

@router.websocket("/chat/user/{session_id}")
async def websocket_endpoint_user(websocket: WebSocket, session_id: str, db: Session = Depends(get_db)):
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        await websocket.close(code=4004)
        return

    await manager.connect_user(session_id, websocket)
    try:
        await websocket.send_json({"type": "status", "content": "connected"})
    except Exception as e:
        logger.error(f"Error sending welcome: {e}")
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            content = message_data.get("content")
            
            if content:
                new_msg = ChatMessage(
                    id=str(uuid.uuid4()),
                    session_id=session.id,
                    sender_type="user",
                    content=content,
                    is_read=False,
                    message_metadata={}
                )
                db.add(new_msg)
                db.commit()
                
                await manager.broadcast_to_agents({
                    "type": "new_message",
                    "session_id": session_id,
                    "content": content,
                    "sender_type": "user",
                    "timestamp": str(new_msg.created_at),
                    "sound": "message"
                }, session.bank_id)

    except WebSocketDisconnect:
        manager.disconnect_user(session_id)
    except Exception as e:
        logger.error(f"Error in user websocket: {e}")
        try:
            await websocket.close()
        except:
            pass
        manager.disconnect_user(session_id)


@router.websocket("/chat/agent/{bank_id}")
async def websocket_endpoint_agent(
    websocket: WebSocket, 
    bank_id: int, 
    token: str, 
    db: Session = Depends(get_db)
):
    user = await get_user_from_token(token, db)
    if not user:
        await websocket.close(code=4003)
        return
        
    has_access = False
    if user.role == "admin":
        has_access = True
    elif user.bank_id == bank_id:
        has_access = True
    elif any(b.id == bank_id for b in user.banks):
        has_access = True
        
    if not has_access:
         await websocket.close(code=4003)
         return

    await manager.connect_agent(bank_id, websocket)
    try:
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)
            
            event_type = payload.get("type")
            
            if event_type == "agent_message":
                target_session_id = payload.get("session_id")
                content = payload.get("content")
                
                session = db.query(ChatSession).filter(ChatSession.id == target_session_id, ChatSession.bank_id == bank_id).first()
                if session:
                    new_msg = ChatMessage(
                        id=str(uuid.uuid4()),
                        session_id=target_session_id,
                        sender_type="agent",
                        sender_id=user.id,
                        content=content,
                        is_read=False,
                        message_metadata={}
                    )
                    db.add(new_msg)
                    
                    try:
                        current_msgs = list(session.messages) if session.messages else []
                        current_msgs.append({
                            "role": "assistant",
                            "content": content,
                            "timestamp": datetime.utcnow().isoformat()
                        })
                        session.messages = current_msgs
                        flag_modified(session, "messages")
                    except Exception as e:
                        logger.error(f"Error syncing agent message to JSON: {e}")

                    db.commit()
                    
                    await manager.send_personal_message_to_user({
                        "type": "new_message",
                        "content": content,
                        "sender_type": "agent",
                        "sender_name": user.full_name or "Agent",
                        "timestamp": str(new_msg.created_at)
                    }, target_session_id)
                else:
                    logger.warning(f"Agent Message Failed - Session {target_session_id} not found for bank {bank_id}")

    except WebSocketDisconnect:
        manager.disconnect_agent(bank_id, websocket)
    except Exception as e:
        logger.error(f"Error in agent websocket: {e}")
        try:
            await websocket.close()
        except:
            pass
        manager.disconnect_agent(bank_id, websocket)
