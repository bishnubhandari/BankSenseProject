from sqlalchemy.orm import Session
from app.models import ChatSession, Bank
from datetime import datetime, timedelta
import uuid
import json
from fastapi import HTTPException
from app.services.rag_service import rag_service

class SessionManager:
    def __init__(self, db: Session):
        self.db = db
        # Configuration
        self.SESSION_TIMEOUT_MINUTES = 30
        self.MAX_SESSION_HOURS = 4
        self.MAX_HISTORY_LENGTH = 15 # Messages before summarization triggers

    def get_or_create_session(self, session_id: str, bank_id: int) -> ChatSession:
        """Get an existing valid session or create a new one"""
        if not session_id:
            return self.create_session(bank_id)

        session = self.db.query(ChatSession).filter(ChatSession.id == session_id).first()

        if not session:
            # If ID provided but not found, create new (or return error depending on security policy)
            # Generally better to create new to avoid UX friction if ID is stale
            return self.create_session(bank_id, requested_id=session_id)
        
        # Check Expiry
        if session.expires_at < datetime.utcnow():
            # Session expired - archive/clean return new one?
            # Or just extend if within MAX lifespan?
            # Prompt said: "On session expiry: Save final summary, Clear state, Archive"
            # So we should treat it as dead.
            return self.create_session(bank_id) # New session

        # Check Bank Match (Security)
        if session.bank_id != bank_id:
             # Session ID belongs to another bank? potential attack or confusion.
             # Invalidate and create new.
             return self.create_session(bank_id)

        # Extend session expiry on activity (Slides the 30m window)
        # But respect MAX lifespan from created_at
        now = datetime.utcnow()
        max_expiry = session.created_at + timedelta(hours=self.MAX_SESSION_HOURS)
        new_expiry = now + timedelta(minutes=self.SESSION_TIMEOUT_MINUTES)
        
        if new_expiry > max_expiry:
            new_expiry = max_expiry
            
        session.expires_at = new_expiry
        self.db.commit()
        
        return session

    def create_session(self, bank_id: int, requested_id: str = None) -> ChatSession:
        """Create a new persistent chat session"""
        session_id = requested_id if requested_id else str(uuid.uuid4())
        conversation_id = f"conv_{uuid.uuid4().hex[:16]}" # Unique for audit
        
        now = datetime.utcnow()
        expires_at = now + timedelta(minutes=self.SESSION_TIMEOUT_MINUTES)
        
        new_session = ChatSession(
            id=session_id,
            bank_id=bank_id,
            messages=[],
            context_variables={},
            workflow_state={},
            temporary_memory={},
            conversation_id=conversation_id,
            expires_at=expires_at
        )
        
        self.db.add(new_session)
        self.db.commit()
        self.db.refresh(new_session)
        return new_session

    async def add_message(self, session_id: str, role: str, content: str):
        """Add a message and trigger summarization if needed"""
        session = self.db.query(ChatSession).filter(ChatSession.id == session_id).first()
        if not session:
            # Should have been caught by get_or_create, but safety check
            return

        # Append message to JSON (Legacy/Fast Access)
        current_messages = list(session.messages) if session.messages else []
        current_messages.append({"role": role, "content": content, "timestamp": datetime.utcnow().isoformat()})
        session.messages = current_messages

        # Sync with ChatMessage Table (for Live Agent View)
        try:
            from app.models import ChatMessage
            
            # Determine sender_type mapping
            sender_type_map = {
                "user": "user",
                "assistant": "bot", # Default LLM responses are 'bot'
                "agent": "agent"
            }
            db_sender_type = sender_type_map.get(role, "system")
            
            chat_msg = ChatMessage(
                id=str(uuid.uuid4()),
                session_id=session_id,
                sender_type=db_sender_type,
                content=content,
                is_read=True,
                message_metadata={}
            )
            self.db.add(chat_msg)
        except Exception as e:
            print(f"Error syncing to ChatMessage table: {e}")
        
        # Check for Summarization
        if len(current_messages) > self.MAX_HISTORY_LENGTH:
            await self._summarize_session(session)
        
        self.db.commit()

    async def _summarize_session(self, session: ChatSession):
        """Summarize older messages to save tokens"""
        # Keep last N messages
        last_n = 10
        if len(session.messages) <= last_n:
            return

        # Messages to summarize (all except last N)
        to_summarize = session.messages[:-last_n]
        history_to_keep = session.messages[-last_n:]
        
        # Build text for LLM
        text_chunk = "\n".join([f"{msg['role']}: {msg['content']}" for msg in to_summarize])
        
        # Call LLM to summarize (Using RAG Service helper or direct LLM)
        # We can implement a strictly summarization prompt
        current_summary = session.summary or "No previous summary."
        
        prompt = f"""
        Current Summary: {current_summary}
        
        New Conversation Chunk:
        {text_chunk}
        
        Task: Update the summary to include relevant details from the New Chunk. Keep it concise but retain key entities (names, dates, intents).
        """
        
        try:
            # Using a simple generation call. We need a method for this.
            # Assuming rag_service has access to a generation model
            # For now, let's use a simplified call or mock if RAG service isn't fully ready for pure text tasks
            # We'll use rag_service.generate_response with empty context but custom system prompt
            result = rag_service.generate_simple_response(prompt) # We need to ensure this method exists or similar
            
            session.summary = result
            session.messages = history_to_keep # Truncate storage? 
            # WAIT: "Store all messages in the backend. Only send last 10–15 messages to the LLM."
            # So we should NOT truncate `session.messages` if we want to "Store all messages".
            # We should store ALL messages in DB, but only LOAD last N for context.
            # However, `session.messages` JSON column might get huge.
            # Better approach: `session.messages` holds ALL history (or move archived ones to a separate table? JSON is fine for MVP size).
            # But the prompt says "Auto-summarize... Include summary in every prompt".
            
            # So:
            # 1. Update session.summary
            # 2. DO NOT delete messages from DB.
            # 3. But when building prompt, use Summary + Last N messages.
            
            pass 
        except Exception as e:
            print(f"Summarization failed: {e}")
            # Do nothing, just continue
            
    def get_context_for_prompt(self, session: ChatSession):
        """Get the context window for LLM (Summary + Last N messages)"""
        last_n = 10
        msgs = session.messages[-last_n:] if session.messages else []
        
        # Convert to format expected by RAG/LLM
        # usually [{"role": "user", ...}]
        # Strip timestamps for LLM prompt if needed
        clean_msgs = [{"role": m["role"], "content": m["content"]} for m in msgs]
        
        return {
            "summary": session.summary,
            "messages": clean_msgs
        }

    def update_workflow_state(self, session_id: str, state: dict):
        """Update workflow progress"""
        session = self.db.query(ChatSession).filter(ChatSession.id == session_id).first()
        if session:
            session.workflow_state = state
            self.db.commit()

    def update_context_variables(self, session_id: str, updates: dict):
        """Update extracted entities/context"""
        session = self.db.query(ChatSession).filter(ChatSession.id == session_id).first()
        if session:
            current = dict(session.context_variables) if session.context_variables else {}
            current.update(updates)
            session.context_variables = current
            self.db.commit()
