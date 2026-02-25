"""
Menu Service for smart routing and menu management
"""
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models_agentic import MenuItem, AITool, BankConfig


class MenuService:
    """Service for menu operations and smart routing"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_bank_menu(self, bank_id: int) -> List[Dict[str, Any]]:
        """Get hierarchical menu structure for a bank"""
        # Get root menu items
        root_items = self.db.query(MenuItem).filter(
            MenuItem.bank_id == bank_id,
            MenuItem.parent_id == None,
            MenuItem.is_active == True
        ).order_by(MenuItem.order_index).all()
        
        menu = []
        for item in root_items:
            menu.append(self._build_menu_item(item))
        
        return menu
    
    def _build_menu_item(self, item: MenuItem) -> Dict[str, Any]:
        """Build menu item with children"""
        menu_dict = {
            "id": item.id,
            "title": item.title,
            "description": item.description,
            "icon": item.icon,
            "tool_id": item.tool_id,
            "children": []
        }
        
        # Get children
        children = self.db.query(MenuItem).filter(
            MenuItem.parent_id == item.id,
            MenuItem.is_active == True
        ).order_by(MenuItem.order_index).all()
        
        for child in children:
            menu_dict["children"].append(self._build_menu_item(child))
        
        # Get tool info if assigned
        if item.tool_id:
            tool = self.db.query(AITool).filter(AITool.id == item.tool_id).first()
            if tool:
                menu_dict["tool_name"] = tool.name
        
        return menu_dict
    
    def match_menu_item(self, bank_id: int, user_input: str) -> Optional[Dict[str, Any]]:
        """
        Try to match user input with menu items using fuzzy matching
        Uses title, description, and intent keywords with priority scoring
        Now includes context awareness to avoid false matches
        """
        user_input_lower = user_input.lower().strip()
        
        # Detect if this is a question (not a menu request)
        question_indicators = [
            'do you know', 'who is', 'what is', 'where is', 'when is', 'why is', 'how is',
            'tell me about', 'can you tell', 'information about', 'details about',
            'explain', 'describe', 'what are', 'who are', 'tell me',
            '?'  # Question mark
        ]
        
        is_question = any(indicator in user_input_lower for indicator in question_indicators)
        
        # If it's a question, require much higher confidence for menu match
        min_score_threshold = 60 if is_question else 30
        
        # Get all menu items for this bank
        all_items = self.db.query(MenuItem).filter(
            MenuItem.bank_id == bank_id,
            MenuItem.is_active == True
        ).all()
        
        # Try exact match first (only if not a question)
        if not is_question:
            for item in all_items:
                if item.title.lower() == user_input_lower:
                    return self._build_menu_item(item)
        
        # Primary intent keywords (highest priority - these indicate main user intent)
        # Only match if the user input is clearly a request, not a question
        primary_intents = {
            'complain': ['complain', 'complaint', 'issue', 'problem', 'feedback', 'dispute'],
            'blocked': ['blocked', 'block', 'locked', 'freeze', 'unblock', 'unlock'],
            'register': ['register', 'registration', 'signup', 'enroll', 'activate'],
        }
        
        # Check for primary intents first (skip if it's a question)
        if not is_question:
            for intent, keywords in primary_intents.items():
                for keyword in keywords:
                    # Check if keyword is a standalone word or at word boundary
                    if f' {keyword} ' in f' {user_input_lower} ' or user_input_lower.startswith(keyword) or user_input_lower.endswith(keyword):
                        # Find menu item matching this primary intent
                        for item in all_items:
                            title_lower = item.title.lower()
                            desc_lower = (item.description or "").lower()
                            if intent in title_lower or intent in desc_lower:
                                return self._build_menu_item(item)
        
        # Score-based matching for other cases
        best_match = None
        best_score = 0
        
        for item in all_items:
            score = 0
            title_lower = item.title.lower()
            desc_lower = (item.description or "").lower()
            
            # Exact title match (high score)
            if title_lower == user_input_lower:
                score += 100
            
            # Check if menu title appears as a complete phrase in user input
            # (not just as part of another word)
            title_words_list = title_lower.split()
            if len(title_words_list) > 1:
                # Multi-word title - check if it appears as a phrase
                if title_lower in user_input_lower:
                    # Check if it's surrounded by word boundaries
                    import re
                    pattern = r'\b' + re.escape(title_lower) + r'\b'
                    if re.search(pattern, user_input_lower):
                        score += 70
                    else:
                        score += 30
            else:
                # Single word title - be more careful
                single_word = title_words_list[0]
                # Check if it's a complete word match (not substring)
                if f' {single_word} ' in f' {user_input_lower} ':
                    score += 40
                elif user_input_lower == single_word:
                    score += 60
            
            # Word-by-word matching
            user_words = set(user_input_lower.split())
            title_words = set(title_lower.split())
            desc_words = set(desc_lower.split()) if desc_lower else set()
            
            # Remove common words that don't add meaning
            stop_words = {
                'i', 'want', 'to', 'my', 'the', 'a', 'an', 'is', 'are', 'on', 'for', 'in', 
                'about', 'regarding', 'do', 'you', 'know', 'who', 'what', 'where', 'when',
                'why', 'how', 'tell', 'me', 'can', 'please', 'help'
            }
            user_words = user_words - stop_words
            title_words = title_words - stop_words
            
            # Title word overlap (only count if significant)
            title_overlap = user_words.intersection(title_words)
            if len(title_overlap) > 0:
                # Give higher score if most of the title words are present
                overlap_ratio = len(title_overlap) / len(title_words) if title_words else 0
                score += len(title_overlap) * 15 * overlap_ratio
            
            # Description word overlap (lower weight)
            desc_overlap = user_words.intersection(desc_words)
            score += len(desc_overlap) * 3
            
            # Secondary intent keywords (only if not a question)
            if not is_question:
                secondary_keywords = {
                    'balance': ['balance', 'amount', 'money', 'funds'],
                    'cheque': ['cheque', 'check', 'checkbook', 'chequebook'],
                    'card': ['card', 'debit', 'credit', 'atm'],
                    'mobile': ['mobile', 'app', 'mobank', 'mo bank'],
                    'account': ['account', 'savings', 'current']
                }
                
                # Check if user input has keywords matching this menu item
                for keyword, synonyms in secondary_keywords.items():
                    if keyword in title_lower or keyword in desc_lower:
                        for synonym in synonyms:
                            # Check for word boundary match
                            if f' {synonym} ' in f' {user_input_lower} ':
                                score += 8
            
            if score > best_score:
                best_score = score
                best_match = item
        
        # Only return if we have a confident match
        # Higher threshold for questions to avoid false matches
        if best_match and best_score >= min_score_threshold:
            return self._build_menu_item(best_match)
        
        return None
    
    def get_config(self, bank_id: int) -> Dict[str, str]:
        """Get bank chatbot configuration"""
        config = self.db.query(BankConfig).filter(
            BankConfig.bank_id == bank_id
        ).first()
        
        if not config:
            # Create default config
            config = BankConfig(bank_id=bank_id)
            self.db.add(config)
            self.db.commit()
            self.db.refresh(config)
        
        return {
            "welcome_message": config.welcome_message,
            "disclaimer_message": config.disclaimer_message
        }
    
    def update_config(
        self,
        bank_id: int,
        welcome_message: Optional[str] = None,
        disclaimer_message: Optional[str] = None
    ):
        """Update bank chatbot configuration"""
        config = self.db.query(BankConfig).filter(
            BankConfig.bank_id == bank_id
        ).first()
        
        if not config:
            config = BankConfig(bank_id=bank_id)
            self.db.add(config)
        
        if welcome_message is not None:
            config.welcome_message = welcome_message
        if disclaimer_message is not None:
            config.disclaimer_message = disclaimer_message
        
        self.db.commit()
        return config
    
    def create_menu_item(
        self,
        bank_id: int,
        title: str,
        parent_id: Optional[int] = None,
        description: Optional[str] = None,
        icon: Optional[str] = None,
        tool_id: Optional[int] = None,
        order_index: int = 0
    ) -> MenuItem:
        """Create a new menu item"""
        menu_item = MenuItem(
            bank_id=bank_id,
            parent_id=parent_id,
            title=title,
            description=description,
            icon=icon,
            tool_id=tool_id,
            order_index=order_index
        )
        self.db.add(menu_item)
        self.db.commit()
        self.db.refresh(menu_item)
        return menu_item
    
    def update_menu_item(
        self,
        menu_id: int,
        **kwargs
    ) -> Optional[MenuItem]:
        """Update a menu item"""
        menu_item = self.db.query(MenuItem).filter(MenuItem.id == menu_id).first()
        if not menu_item:
            return None
        
        for key, value in kwargs.items():
            if hasattr(menu_item, key):
                setattr(menu_item, key, value)
        
        self.db.commit()
        self.db.refresh(menu_item)
        return menu_item
    
    def delete_menu_item(self, menu_id: int) -> bool:
        """Delete a menu item"""
        menu_item = self.db.query(MenuItem).filter(MenuItem.id == menu_id).first()
        if not menu_item:
            return False
        
        self.db.delete(menu_item)
        self.db.commit()
        return True


    def match_faq(self, bank_id: int, user_input: str) -> Optional[str]:
        """
        Try to match user input with FAQs
        Returns FAQ answer if match found
        """
        from app.models_agentic import FAQ
        
        user_input_lower = user_input.lower().strip()
        
        # Get all active FAQs for this bank
        faqs = self.db.query(FAQ).filter(
            FAQ.bank_id == bank_id,
            FAQ.is_active == True
        ).all()
        
        best_match = None
        best_score = 0
        
        for faq in faqs:
            score = 0
            question_lower = faq.question.lower()
            keywords = (faq.keywords or "").lower().split(',')
            
            # Exact question match
            if question_lower == user_input_lower:
                return faq.answer
            
            # Question contains user input
            if user_input_lower in question_lower:
                score += 50
            
            # User input contains question
            if question_lower in user_input_lower:
                score += 40
            
            # Keyword matching
            for keyword in keywords:
                keyword = keyword.strip()
                if keyword and keyword in user_input_lower:
                    score += 20
            
            # Word overlap
            user_words = set(user_input_lower.split())
            question_words = set(question_lower.split())
            
            # Remove stop words
            stop_words = {'what', 'how', 'when', 'where', 'why', 'is', 'are', 'the', 'a', 'an', 'do', 'does', 'can', 'i', 'my'}
            user_words = user_words - stop_words
            question_words = question_words - stop_words
            
            overlap = user_words.intersection(question_words)
            score += len(overlap) * 10
            
            if score > best_score:
                best_score = score
                best_match = faq
        
        # Return if we have a good match (score > 30)
        if best_match and best_score > 30:
            return best_match.answer
        
        return None


# Import at bottom to avoid circular import
from sqlalchemy import func
