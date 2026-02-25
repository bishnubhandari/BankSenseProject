from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Bank, ChatSession, ChatLog
from app.schemas import ChatRequest, ChatResponse, CompareChatRequest, ContextUpdate
from app.services.rag_service import rag_service
from datetime import datetime
import uuid
from typing import Dict, Any

router = APIRouter()

from app.services.session_manager import SessionManager
from app.services.socket_manager import manager

def log_chat_interaction(
    db: Session,
    bank_id: int,
    session_id: str,
    user_message: str,
    assistant_response: str,
    decision_metadata: Dict[str, Any],
    llm_metadata: Dict[str, Any] = None
):
    """Helper to log chat interactions to DB"""
    try:
        llm_metadata = llm_metadata or {}
        log = ChatLog(
            bank_id=bank_id,
            session_id=session_id,
            user_message=user_message,
            assistant_response=assistant_response,
            decision_metadata=decision_metadata,
            llm_provider=llm_metadata.get('provider', 'internal'),
            llm_model=llm_metadata.get('model', 'system'),
            tokens_used=llm_metadata.get('tokens_used', 0),
            input_tokens=llm_metadata.get('input_tokens', 0),
            output_tokens=llm_metadata.get('output_tokens', 0),
            response_time_ms=llm_metadata.get('response_time_ms', 0)
        )
        db.add(log)
        db.commit()
    except Exception as e:
        print(f"Failed to audit log: {e}")
        # Don't fail the request if logging fails, but print error
        pass

router = APIRouter()

# --- Endpoint: Standard Bank RAG Chat ---
@router.post("/bank/{bank_slug}", response_model=ChatResponse)
async def chat_with_bank(
    bank_slug: str,
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """Chat with a specific bank's bot (Persistent Session)"""
    # Verify bank exists
    bank = db.query(Bank).filter(Bank.slug == bank_slug, Bank.is_active == True).first()
    if not bank:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bank '{bank_slug}' not found or inactive"
        )
    
    # Initialize Session Manager
    session_manager = SessionManager(db)
    
    # Get or Create Persistent Session
    # We use request.session_id if provided, else None (creates new)
    session = session_manager.get_or_create_session(request.session_id, bank.id)
    session_id = session.id
    
    # Add User Message to History
    await session_manager.add_message(session_id, "user", request.message)
    
    # Prepare Context for RAG (Summary + Sliding Window)
    # context_data = {"summary": "...", "messages": [...]}
    context_data = session_manager.get_context_for_prompt(session)
    chat_history_for_llm = context_data['messages'] # pass last N messages
    
    # If summary exists, prepend it to system prompt or first message
    # We'll inject it into the system prompt construction
    
    # Build bank-specific system prompt with Safe Generation Policy
    current_summary = context_data.get('summary')
    summary_text = f"\n\n### Current Conversation Summary:\n{current_summary}" if current_summary else ""
    
    system_prompt = f"""You are BankSense AI, the official assistant for **{bank.name}**.
{summary_text}

### OBJECTIVE: SAFE & ACCURATE ASSISTANCE
You must process every user message safely by choosing the best response category:

1. **(A) FACTUAL ANSWER (RAG-Only)**: Use ONLY the provided context. Do NOT hallucinate. Valid for general info, rates, comparisons.
   - Allow SAFE reasoning (e.g. "5% of 10k is 500") but do not invent facts.
2. **(B) TOOL CALL (Action)**: If user explicitly wants to perform an action (e.g. "Check my balance", "File complaint", "Talk to agent"), output a Tool Call.
   - Allowed Tools: ["check_balance", "file_complaint", "live_agent_handover", "branch_locator"].
3. **(C) CLARIFYING QUESTION**: If the user's request is ambiguous (e.g. "features" without specifying account type), ask a clarifying question.
4. **(D) CRISIS/ESCALATION**: If user expresses self-harm, extreme distress, or reports severe fraud/theft, trigger specific crisis flow.

### OUTPUT FORMAT (MANDATORY JSON)
You MUST output a valid JSON object. Do not output anything else.
Schema:
{{
  "decision_type": "answer" | "tool_call" | "question" | "crisis",
  "content": "The text response to display to the user. Use beautiful Markdown (bold, lists) here.",
  "tool_call": {{ "name": "...", "parameters": {{...}} }} (Optional, only for tool_call),
  "audit_reason": "Brief explanation of why you chose this path"
}}

### TONE
Professional, Empathetic, Trustworthy.
"""
    
    # Generate response
    collection_name = f"bank_{bank_slug}"
    
    try:
        # Check if bank uses central LLM or bank-level LLM
        from app.config import settings
        
        if bank.llm_mode == "central":
            bank_llm_config = {
                'primary_llm_provider': settings.LLM_PROVIDER,
                'primary_llm_model': settings.LLM_MODEL,
                'primary_llm_api_key': settings.GOOGLE_API_KEY or settings.OPENAI_API_KEY or settings.ANTHROPIC_API_KEY,
                'fallback_llm_provider': None, 'fallback_llm_model': None, 'fallback_llm_api_key': None
            }
        else:
            bank_llm_config = {
                'primary_llm_provider': bank.primary_llm_provider or 'gemini',
                'primary_llm_model': bank.primary_llm_model or 'gemini-2.5-flash',
                'primary_llm_api_key': bank.primary_llm_api_key,
                'fallback_llm_provider': bank.fallback_llm_provider,
                'fallback_llm_model': bank.fallback_llm_model,
                'fallback_llm_api_key': bank.fallback_llm_api_key
            }
        
        result = rag_service.generate_response_with_bank_config(
            collection_name=collection_name,
            query=request.message,
            chat_history=chat_history_for_llm, 
            system_prompt=system_prompt,
            bank_config=bank_llm_config
        )
        
        # Parse Response (Safe Generation Handling)
        import json
        raw_response = result['response']
        final_text = raw_response
        decision_meta = {}
        
        try:
            # Attempt to parse strictly as JSON
            # Clean generic wrapping if LLM wraps in ```json ... ```
            clean_json = raw_response.replace('```json', '').replace('```', '').strip()
            parsed = json.loads(clean_json)
            
            final_text = parsed.get("content", raw_response)
            decision_meta = parsed
            
            # NOTE: If decision_type is 'tool_call', we currently just show the text 
            # and log the tool call. Future: Execute handle_tool_call(parsed['tool_call'])
            
        except json.JSONDecodeError:
            # Fallback: Treat as Text Answer (Constraint A/C)
            decision_meta = {"decision_type": "parse_error", "raw": raw_response}
            final_text = raw_response
        
        # Log the chat interaction
        from app.models import ChatLog
        chat_log = ChatLog(
            bank_id=bank.id,
            session_id=session_id,
            user_message=request.message,
            assistant_response=final_text, 
            llm_provider=result['metadata']['provider'],
            llm_model=result['metadata']['model'],
            tokens_used=result['metadata']['tokens_used'],
            input_tokens=result['metadata']['input_tokens'],
            output_tokens=result['metadata']['output_tokens'],
            response_time_ms=result['metadata']['response_time_ms'],
            decision_metadata=decision_meta # JSON Column
        )
        db.add(chat_log)
        db.commit()
        
        # Update chat history with Assistant response (Text)
        await session_manager.add_message(session_id, "assistant", final_text)
        
        return ChatResponse(
            response=final_text,
            session_id=session_id,
            sources=result.get('sources', []),
            metadata=decision_meta
        )
    
    except Exception as e:
        print(f"Error in chat: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating response: {str(e)}"
        )


@router.post("/compare", response_model=ChatResponse)
async def compare_banks(
    request: CompareChatRequest,
    db: Session = Depends(get_db)
):
    """Chat with the master comparison bot"""
    # NOTE: Comparison bot currently doesn't have a specific 'Bank' to attach session to easily,
    # unless we use a System Bank ID. For now, we will assume generic session handling or create a System Bank.
    # To keep looking robust, we'll create a dummy session or assume bank_id=0 if constrained.
    # But SessionManager requires valid bank_id.
    # WORKAROUND: Use the first bank or a specific system bank id?
    # Let's check if 'BankSense' exists as a bank?
    # Ideally, pass bank_id=0 or 1.
    system_bank = db.query(Bank).first() # Fallback
    bank_id = system_bank.id if system_bank else 1

    session_manager = SessionManager(db)
    session = session_manager.get_or_create_session(request.session_id, bank_id)
    session_id = session.id
    
    await session_manager.add_message(session_id, "user", request.message)
    context = session_manager.get_context_for_prompt(session)
    
    # Build comparison system prompt
    current_summary = context.get('summary')
    summary_text = f"\n\n### Conversation History Summary:\n{current_summary}" if current_summary else ""

    system_prompt = f"""You are BankSense Master Assistant, an expert in comparing banking products and services across multiple Nepalese commercial banks.
{summary_text}

Your role is to:
1. Compare products, services, interest rates, and features across different banks
2. Provide objective, data-driven comparisons
3. Help users make informed decisions
4. Answer questions about the Nepalese banking sector

Guidelines:
1. Base your comparisons ONLY on the provided context
2. Present information in a clear, comparative format
3. Highlight key differences and similarities
4. Be objective and unbiased
5. If data is missing for some banks, mention it clearly
6. Never make up information

Always maintain a professional and helpful tone."""
    
    # Use the master collection that contains all banks' data
    collection_name = "all_banks"
    
    try:
        result = rag_service.generate_response(
            collection_name=collection_name,
            query=request.message,
            chat_history=context['messages'],
            system_prompt=system_prompt
        )
        
        await session_manager.add_message(session_id, "assistant", result['response'])
        
        return ChatResponse(
            response=result['response'],
            session_id=session_id,
            sources=result.get('sources', [])
        )
    
    except Exception as e:
        print(f"Error in comparison chat: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error generating response. Please try again."
        )


@router.delete("/session/{session_id}")
async def clear_chat_session(session_id: str, db: Session = Depends(get_db)):
    """Clear a chat session (Expire immediately)"""
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if session:
        # We can physically delete or just expire
        # session.expires_at = datetime.utcnow()
        db.delete(session) # Physical delete for 'Clear' action
        db.commit()
        return {"message": "Session cleared"}
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Session not found"
    )

@router.put("/session/{session_id}/context")
async def update_session_context(
    session_id: str,
    context: ContextUpdate,
    db: Session = Depends(get_db)
):
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    current_ctx = dict(session.user_context or {})
    
    # Update with any set fields from the request
    update_data = context.model_dump(exclude_unset=True)
    current_ctx.update(update_data)
        
    session.user_context = current_ctx
    from sqlalchemy.orm.attributes import flag_modified
    flag_modified(session, "user_context")
    db.commit()
    
    # Notify Agents 
    if session.status in ['waiting_for_agent', 'agent_assigned']:
        await manager.broadcast_to_agents({
            "type": "ticket_updated",
            "session_id": session_id,
            "bank_id": session.bank_id,
            "user_context": current_ctx
        }, session.bank_id)
        
    return {"message": "Context updated"}

@router.post("/session/{session_id}/handoff")
async def request_handoff(
    session_id: str,
    db: Session = Depends(get_db)
):
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Only set if not already assigned/waiting/closed
    if session.status == "bot":
        session.status = "waiting_for_agent"
        # Optional: Set Priority
        session.priority = 2
        db.commit()
        
        # Notify Agents
        await manager.broadcast_to_agents({
            "type": "new_ticket",
            "session_id": session_id,
            "bank_id": session.bank_id,
            "preview":  "(Customer requested handoff)", 
            "priority": 2,
            "user_context": session.user_context
        }, session.bank_id)

    return {"message": "Handoff requested"}

@router.get("/session/{session_id}", response_model=ChatResponse)
async def get_session_history(session_id: str, db: Session = Depends(get_db)):
    """Get chat history for a session"""
    try:
        session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        # Check expiry
        if session.expires_at < datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, # Or 410 Gone
                detail="Session expired"
            )

        # Return history
        # HYBRID LOAD: Check ChatMessage table for reliable history (including Agent messages)
        from app.models import ChatMessage
        sql_messages = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at).all()
        
        msgs = []
        if sql_messages:
            for m in sql_messages:
                # convert to {"role": ..., "content": ...}
                # User side expects 'assistant' for both bot and agent
                role = "assistant" if m.sender_type in ["bot", "agent"] else "user"
                msgs.append({
                    "role": role,
                    "content": m.content,
                    "timestamp": str(m.created_at)
                })
        else:
            # Fallback to JSON
            msgs = session.messages or []
        
        return {
            "session_id": session.id,
            "response": "History retrieved",
            "history": msgs,
            "sources": [] 
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error fetching session history: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching history: {str(e)}"
        )

# Agentic AI endpoint with menu routing and tool execution
from app.services.menu_service import MenuService
from app.services.tool_service import ToolService
from app.services.menu_service import MenuService
from app.services.tool_service import ToolService
from app.services.workflow_executor import WorkflowExecutor
from app.models_agentic import ToolSession, AgentWorkflow
import json


@router.post("/bank/{bank_slug}/agentic", response_model=ChatResponse)
async def chat_with_agentic_ai(
    bank_slug: str,
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """Enhanced chat with agentic AI features (Persistent Session)"""
    bank = db.query(Bank).filter(Bank.slug == bank_slug, Bank.is_active == True).first()
    if not bank:
        raise HTTPException(status_code=404, detail=f"Bank '{bank_slug}' not found")
    
    # Initialize Services
    session_manager = SessionManager(db)
    menu_service = MenuService(db)
    tool_service = ToolService(db)
    
    # Get or Create Persistent Session
    session = session_manager.get_or_create_session(request.session_id, bank.id)
    session_id = session.id
    
    user_message = request.message.strip()
    
    # Check if session is new (empty history)
    # We can check session.messages length
    history_len = len(session.messages or [])
    
    # First message - show welcome and menu
    if history_len == 0:
        config = menu_service.get_config(bank.id)
        menu = menu_service.get_bank_menu(bank.id)
        
        menu_text = "\n\n📋 **Quick Menu:**\n"
        for item in menu:
            menu_text += f"\n• {item['title']}"
            if item['children']:
                for child in item['children']:
                    menu_text += f"\n  - {child['title']}"
        
        response_text = config['welcome_message'] + menu_text + f"\n\n{config['disclaimer_message']}"
        
        # Save this interaction
        # Save this interaction
        log_chat_interaction(db, bank.id, session_id, "<NEW_SESSION>", response_text, {"decision_type": "welcome_menu"})
        await session_manager.add_message(session_id, "assistant", response_text)
        
        return ChatResponse(response=response_text, session_id=session_id, sources=[])
    
    # Add Current User Message
    await session_manager.add_message(session_id, "user", user_message)

    # --- Live Agent Interception ---
    # --- Live Agent Interception ---
    if session.status == "agent_assigned" and session.assigned_agent_id:
        # Log interaction as 'sent_to_agent'
        log_chat_interaction(db, bank.id, session_id, user_message, "<WAITING_FOR_AGENT_RESPONSE>", {"decision_type": "forwarded_to_agent"})
        
        # Notify Agent
        await manager.broadcast_to_agents({
            "type": "new_message",
            "session_id": session_id,
            "content": user_message,
            "sender_type": "user",
            "timestamp": str(datetime.utcnow()),
            "sound": "message"
        }, bank.id)
        
        return ChatResponse(response="", session_id=session_id, sources=[])

    if session.status == "waiting_for_agent":
        # Broadcast update to agents (so Queue shows latest message)
        await manager.broadcast_to_agents({
            "type": "new_ticket", 
            "session_id": session_id,
            "bank_id": bank.id,
            "preview": user_message,
            "sound": "notification"
        }, bank.id)
        
        # Notify user
        return ChatResponse(response="An agent will be with you shortly.", session_id=session_id, sources=[])
    # --- End Live Agent Interception ---

    # Check if user is in a tool session
    active_tool_session = db.query(ToolSession).filter(
        ToolSession.session_id == session_id,
        ToolSession.state.in_(['account_input', 'otp_verification', 'running', 'awaiting_confirmation', 'awaiting_tool_otp', 'awaiting_retry'])
    ).order_by(ToolSession.created_at.desc()).first()
    
    if active_tool_session:
        # Check if it is a Workflow Session
        if active_tool_session.tool_name.startswith("workflow:"):
             executor = WorkflowExecutor(db)
             result = await executor.process_step(session_id, user_message, active_tool_session)
             
             log_chat_interaction(db, bank.id, session_id, user_message, result['response'], {"decision_type": "workflow_step"})
             await session_manager.add_message(session_id, "assistant", result['response'])
             return ChatResponse(response=result['response'], session_id=session_id, sources=[])

        # Check for Confirmation Session
        if active_tool_session.tool_name.startswith("confirm_workflow:"):
             if user_message.lower() in ['yes', 'y', 'sure', 'ok', 'proceed']:
                 # Start the pending workflow
                 wf_id = active_tool_session.tool_name.split(":")[1]
                 
                 # Close confirmation session
                 active_tool_session.state = "completed"
                 db.commit()
                 
                 # Start Real Workflow
                 executor = WorkflowExecutor(db)
                 initial_msg = executor.start_workflow(session_id, int(wf_id))
                 
                 log_chat_interaction(db, bank.id, session_id, user_message, initial_msg, {"decision_type": "workflow_start", "audit_reason": f"User confirmed workflow {wf_id}"})
                 await session_manager.add_message(session_id, "assistant", initial_msg)
                 return ChatResponse(response=initial_msg, session_id=session_id, sources=[])
             else:
                 # Cancel
                 active_tool_session.state = "cancelled"
                 db.commit()
                 response_text = "Okay, I understand. How else can I help you?"
                 
                 log_chat_interaction(db, bank.id, session_id, user_message, response_text, {"decision_type": "workflow_cancel"})
                 await session_manager.add_message(session_id, "assistant", response_text)
                 return ChatResponse(response=response_text, session_id=session_id, sources=[])

        result = tool_service.execute_tool(
            tool_name=active_tool_session.tool_name,
            session_id=session_id,
            user_input=user_message,
            bank_id=bank.id
        )
        
        log_chat_interaction(db, bank.id, session_id, user_message, result['response'], {"decision_type": "tool_execution", "audit_reason": f"Tool {active_tool_session.tool_name} executed"})
        await session_manager.add_message(session_id, "assistant", result['response'])
        return ChatResponse(response=result['response'], session_id=session_id, sources=[])
        
    # Check for Workflow Triggers (Dynamic Intent Matching)
    workflows = db.query(AgentWorkflow).filter(AgentWorkflow.bank_id == bank.id, AgentWorkflow.is_active == True).all()
    for wf in workflows:
        if wf.trigger_phrases:
            try:
                import json
                triggers = json.loads(wf.trigger_phrases)
                if any(t.lower() in user_message.lower() for t in triggers):
                    executor = WorkflowExecutor(db)
                    initial_msg = executor.start_workflow(session_id, wf.id)
                    
                    log_chat_interaction(db, bank.id, session_id, user_message, initial_msg, {"decision_type": "workflow_start_trigger", "audit_reason": f"Trigger match for workflow {wf.id}"})
                    await session_manager.add_message(session_id, "assistant", initial_msg)
                    return ChatResponse(response=initial_msg, session_id=session_id, sources=[])
            except Exception as e:
                print(f"Error starting workflow: {e}")
                continue

    # 4. Fallback: LLM-based Intent Classifier
    if workflows:
        try:
            workflow_list = [{'id': wf.id, 'name': wf.name, 'description': wf.description or wf.name} for wf in workflows]
            matched_wf_id = rag_service.classify_intent(user_message, workflow_list)
            
            if matched_wf_id:
                if matched_wf_id.startswith("CONFIRM:"):
                    wf_id = matched_wf_id.split(":")[1]
                    wf_name = next((w.name for w in workflows if str(w.id) == wf_id), "Process")
                    new_session = ToolSession(session_id=session_id, tool_name=f"confirm_workflow:{wf_id}", state="awaiting_confirmation")
                    db.add(new_session); db.commit()
                    
                    response_text = f"It sounds like you want to **{wf_name}**. Would you like to proceed?\n\nOptions:\n- Yes\n- No"
                    log_chat_interaction(db, bank.id, session_id, user_message, response_text, {"decision_type": "clarification_question"})
                    await session_manager.add_message(session_id, "assistant", response_text)
                    return ChatResponse(response=response_text, session_id=session_id, sources=[])
                
                executor = WorkflowExecutor(db)
                initial_msg = executor.start_workflow(session_id, int(matched_wf_id))
                
                log_chat_interaction(db, bank.id, session_id, user_message, initial_msg, {"decision_type": "workflow_start_intent", "audit_reason": f"Intent match for workflow {matched_wf_id}"})
                await session_manager.add_message(session_id, "assistant", initial_msg)
                return ChatResponse(response=initial_msg, session_id=session_id, sources=[])
                
        except Exception as e:
            print(f"Smart Routing Error: {e}")
    
    # Try to match with menu
    matched_menu = menu_service.match_menu_item(bank.id, user_message)
    if matched_menu:
        if matched_menu.get('tool_name'):
            tool_name = matched_menu['tool_name']
            initial_message = tool_service.get_tool_initial_message(tool_name)
            new_session = ToolSession(session_id=session_id, tool_name=tool_name, state="account_input")
            db.add(new_session); db.commit()
            response_text = initial_message
            decision_type = "tool_start"
        elif matched_menu.get('children'):
            response_text = f"**{matched_menu['title']}**\n\n"
            if matched_menu.get('description'): response_text += f"{matched_menu['description']}\n\n"
            response_text += "🔘 SUBMENU:\n"
            for child in matched_menu['children']: response_text += f"{child['title']}|"
            response_text = response_text.rstrip('|')
            decision_type = "menu_submenu"
        else:
            response_text = "I'll help you with that. Let me find the information..."
            decision_type = "menu_llm"
        
        log_chat_interaction(db, bank.id, session_id, user_message, response_text, {"decision_type": decision_type})
        await session_manager.add_message(session_id, "assistant", response_text)
        return ChatResponse(response=response_text, session_id=session_id, sources=[])

    # Try to match with FAQ
    faq_answer = menu_service.match_faq(bank.id, user_message)
    if faq_answer:
        log_chat_interaction(db, bank.id, session_id, user_message, faq_answer, {"decision_type": "faq_match"})
        await session_manager.add_message(session_id, "assistant", faq_answer)
        return ChatResponse(response=faq_answer, session_id=session_id, sources=[])


    
    # 5. Fallback: Standard Safe RAG Generation
    context_data = session_manager.get_context_for_prompt(session)
    chat_history_for_llm = context_data['messages']
    current_summary = context_data.get('summary')
    summary_text = f"\n\n### Current Conversation Summary:\n{current_summary}" if current_summary else ""
    
    system_prompt = f"""You are BankSense AI, the official assistant for **{bank.name}**.
{summary_text}

### OBJECTIVE: SAFE & ACCURATE ASSISTANCE
You must process every user message safely by choosing the best response category:

1. **(A) FACTUAL ANSWER (RAG-Only)**: Use ONLY the provided context. Do NOT hallucinate. Valid for general info, rates, comparisons.
   - Allow SAFE reasoning (e.g. "5% of 10k is 500") but do not invent facts.
2. **(B) TOOL CALL (Action)**: If user explicitly wants to perform an action (e.g. "Check my balance", "File complaint", "Talk to agent"), output a Tool Call.
   - Allowed Tools: ["check_balance", "file_complaint", "live_agent_handover", "branch_locator"].
3. **(C) CLARIFYING QUESTION**: If the user's request is ambiguous (e.g. "features" without specifying account type), ask a clarifying question.
4. **(D) CRISIS/ESCALATION**: If user expresses self-harm, extreme distress, or reports severe fraud/theft, trigger specific crisis flow.

### OUTPUT FORMAT (MANDATORY JSON)
You MUST output a valid JSON object. Do not output anything else.
Schema:
{{
  "decision_type": "answer" | "tool_call" | "question" | "crisis",
  "content": "The text response to display to the user. Use beautiful Markdown (bold, lists) here.",
  "tool_call": {{ "name": "...", "parameters": {{...}} }} (Optional, only for tool_call),
  "audit_reason": "Brief explanation of why you chose this path"
}}

### TONE
Professional, Empathetic, Trustworthy.
"""
    
    collection_name = f"bank_{bank_slug}"
    
    # Determine LLM Config (Simplified for brevity, assuming defaults or bank config)
    # Using defaults for robustness in this fallback
    from app.config import settings
    bank_llm_config = {
        'primary_llm_provider': bank.primary_llm_provider or settings.LLM_PROVIDER,
        'primary_llm_model': bank.primary_llm_model or settings.LLM_MODEL,
        'primary_llm_api_key': bank.primary_llm_api_key or settings.GOOGLE_API_KEY,
        'fallback_llm_provider': None, 'fallback_llm_model': None, 'fallback_llm_api_key': None
    }

    try:
        result = rag_service.generate_response_with_bank_config(
            collection_name=collection_name,
            query=request.message,
            chat_history=chat_history_for_llm, 
            system_prompt=system_prompt,
            bank_config=bank_llm_config
        )
        
        # Parse Safe Response
        import json
        raw_response = result['response']
        final_text = raw_response
        decision_meta = {}
        
        try:
            clean_json = raw_response.replace('```json', '').replace('```', '').strip()
            parsed = json.loads(clean_json)
            final_text = parsed.get("content", raw_response)
            decision_meta = parsed
        except json.JSONDecodeError:
            decision_meta = {"decision_type": "parse_error", "raw": raw_response}
            final_text = raw_response
            
        # Log Audit
        log_chat_interaction(
            db, bank.id, session_id, user_message, final_text, 
            decision_metadata=decision_meta,
            llm_metadata=result['metadata']
        )
        
        # --- Handle Live Agent Tool Call ---
        if decision_meta.get("decision_type") == "tool_call":
            tool_call = decision_meta.get("tool_call", {})
            if tool_call.get("name") in ["live_agent_handover", "handoff_to_agent"]:
                # Do NOT set status 'waiting_for_agent' here. 
                # The frontend will receive this metadata, show the User Details Form, 
                # and THEN call POST /session/{id}/handoff to actually queue the user.
                
                final_text = "I can connect you to a live agent. Please provide your details."
                
                await session_manager.add_message(session_id, "assistant", final_text)
                return ChatResponse(
                    response=final_text,
                    session_id=session_id,
                    sources=result.get('sources', []),
                    metadata=decision_meta # Frontend uses this to trigger form
                )
        # --- End Handle Live Agent Tool Call ---
        
        await session_manager.add_message(session_id, "assistant", final_text)
        
        return ChatResponse(
            response=final_text,
            session_id=session_id,
            sources=result.get('sources', []),
            metadata=decision_meta
        )
    except Exception as e:
        print(f"Fallback Error: {e}")
        # Final safety net
        err_msg = "I'm having trouble connecting right now."
        await session_manager.add_message(session_id, "assistant", err_msg)
        return ChatResponse(response=err_msg, session_id=session_id, sources=[])

