"""
Enhanced chat endpoint with agentic AI, menu routing, and tool execution
Add this to the existing chat.py file
"""

# Add these imports at the top of chat.py:
from app.services.menu_service import MenuService
from app.services.tool_service import ToolService
from app.models_agentic import ToolSession


# Add this new endpoint to chat.py:

@router.post("/bank/{bank_slug}/agentic", response_model=ChatResponse)
async def chat_with_agentic_ai(
    bank_slug: str,
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Enhanced chat with agentic AI features:
    - Menu-based navigation
    - Tool execution with OTP
    - Smart routing
    """
    # Verify bank exists
    bank = db.query(Bank).filter(Bank.slug == bank_slug, Bank.is_active == True).first()
    if not bank:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bank '{bank_slug}' not found or inactive"
        )
    
    # Get or create session ID
    session_id = request.session_id or str(uuid.uuid4())
    
    # Initialize services
    menu_service = MenuService(db)
    tool_service = ToolService(db)
    
    # Get chat history
    if session_id not in chat_sessions:
        chat_sessions[session_id] = []
    
    chat_history = chat_sessions[session_id]
    if request.history:
        chat_history = [msg.model_dump() for msg in request.history]
    
    user_message = request.message.strip()
    
    # Check if this is the first message
    if len(chat_history) == 0:
        config = menu_service.get_config(bank.id)
        menu = menu_service.get_bank_menu(bank.id)
        
        # Format menu as buttons/text
        menu_text = "\n\n📋 **Quick Menu:**\n"
        for item in menu:
            menu_text += f"\n• {item['title']}"
            if item['children']:
                for child in item['children']:
                    menu_text += f"\n  - {child['title']}"
        
        response_text = config['welcome_message'] + menu_text + f"\n\n⚠️ {config['disclaimer_message']}"
        
        return ChatResponse(
            response=response_text,
            session_id=session_id,
            sources=[]
        )
    
    # Check if user is in a tool session
    active_tool_session = db.query(ToolSession).filter(
        ToolSession.session_id == session_id,
        ToolSession.state.in_(['account_input', 'otp_verification'])
    ).order_by(ToolSession.created_at.desc()).first()
    
    if active_tool_session:
        # Continue tool execution
        result = tool_service.execute_tool(
            tool_name=active_tool_session.tool_name,
            session_id=session_id,
            user_input=user_message,
            bank_id=bank.id
        )
        
        chat_history.append({"role": "user", "content": user_message})
        chat_history.append({"role": "assistant", "content": result['response']})
        chat_sessions[session_id] = chat_history[-10:]
        
        return ChatResponse(
            response=result['response'],
            session_id=session_id,
            sources=[]
        )
    
    # Try to match with menu
    matched_menu = menu_service.match_menu_item(bank.id, user_message)
    
    if matched_menu:
        # Menu matched!
        if matched_menu.get('tool_name'):
            # Menu has a tool assigned - execute it
            tool_name = matched_menu['tool_name']
            initial_message = tool_service.get_tool_initial_message(tool_name)
            
            # Create new tool session
            new_session = ToolSession(
                session_id=session_id,
                tool_name=tool_name,
                state="account_input"
            )
            db.add(new_session)
            db.commit()
            
            response_text = initial_message
        
        elif matched_menu.get('children'):
            # Show sub-menu
            response_text = f"**{matched_menu['title']}**\n\n"
            if matched_menu.get('description'):
                response_text += f"{matched_menu['description']}\n\n"
            response_text += "Please select an option:\n"
            for child in matched_menu['children']:
                response_text += f"\n• {child['title']}"
        
        else:
            # No tool, no children - use LLM
            response_text = await _generate_llm_response(
                bank, user_message, chat_history, db, session_id
            )
        
        chat_history.append({"role": "user", "content": user_message})
        chat_history.append({"role": "assistant", "content": response_text})
        chat_sessions[session_id] = chat_history[-10:]
        
        return ChatResponse(
            response=response_text,
            session_id=session_id,
            sources=[]
        )
    
    # No menu match - use LLM
    response_text = await _generate_llm_response(
        bank, user_message, chat_history, db, session_id
    )
    
    chat_history.append({"role": "user", "content": user_message})
    chat_history.append({"role": "assistant", "content": response_text})
    chat_sessions[session_id] = chat_history[-10:]
    
    return ChatResponse(
        response=response_text,
        session_id=session_id,
        sources=[]
    )


async def _generate_llm_response(bank, user_message, chat_history, db, session_id):
    """Generate response using LLM"""
    from app.config import settings
    
    system_prompt = f"""You are a helpful assistant for {bank.name}, a commercial bank in Nepal. 
Your role is to provide accurate information about {bank.name}'s products, services, and policies based on the context provided.

Guidelines:
1. Answer questions based ONLY on the provided context about {bank.name}
2. If the context doesn't contain enough information, say so clearly
3. Be professional and helpful
4. Never make up information
5. If asked about other banks, politely redirect to {bank.name}'s offerings

Always maintain a helpful and professional tone."""
    
    collection_name = f"bank_{bank.slug}"
    
    try:
        # Check if bank uses central LLM or bank-level LLM
        if bank.llm_mode == "central":
            # Use central BankSense LLM configuration
            bank_llm_config = {
                'primary_llm_provider': settings.LLM_PROVIDER,
                'primary_llm_model': settings.LLM_MODEL,
                'primary_llm_api_key': settings.GOOGLE_API_KEY or settings.OPENAI_API_KEY or settings.ANTHROPIC_API_KEY,
                'fallback_llm_provider': None,
                'fallback_llm_model': None,
                'fallback_llm_api_key': None
            }
        else:
            # Use bank-level LLM configuration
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
            query=user_message,
            chat_history=chat_history,
            system_prompt=system_prompt,
            bank_config=bank_llm_config
        )
        
        # Log the chat interaction
        from app.models import ChatLog
        chat_log = ChatLog(
            bank_id=bank.id,
            session_id=session_id,
            user_message=user_message,
            assistant_response=result['response'],
            llm_provider=result['metadata']['provider'],
            llm_model=result['metadata']['model'],
            tokens_used=result['metadata']['tokens_used'],
            input_tokens=result['metadata']['input_tokens'],
            output_tokens=result['metadata']['output_tokens'],
            response_time_ms=result['metadata']['response_time_ms']
        )
        db.add(chat_log)
        db.commit()
        
        return result['response']
    
    except Exception as e:
        print(f"Error in LLM generation: {e}")
        import traceback
        traceback.print_exc()
        return "I apologize, but I'm having trouble processing your request right now. Please try again."
