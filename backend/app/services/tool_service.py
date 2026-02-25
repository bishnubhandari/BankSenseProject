"""
Agentic AI Tool Service
Handles tool execution, OTP verification, and account validation
"""
from typing import Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy.orm import Session
from app.models_agentic import AITool, BankTool, CustomerAccount, ToolSession
from langsmith import traceable
import json
import random


class ToolService:
    """Service for executing AI tools"""
    
    def __init__(self, db: Session):
        self.db = db
        self.demo_otp = "1234"  # Demo OTP
    
    def execute_tool(
        self,
        tool_name: str,
        session_id: str,
        user_input: str,
        bank_id: int
    ) -> Dict[str, Any]:
        """
        Execute a tool based on current state
        
        Returns:
            Dict with response, next_state, and any additional data
        """
        # Get or create tool session
        session = self.db.query(ToolSession).filter(
            ToolSession.session_id == session_id,
            ToolSession.tool_name == tool_name
        ).order_by(ToolSession.created_at.desc()).first()
        
        if not session:
            # Create new session
            session = ToolSession(
                session_id=session_id,
                tool_name=tool_name,
                state="account_input"
            )
            self.db.add(session)
            self.db.commit()
            self.db.refresh(session)
        
        # Execute based on current state
        if session.state == "account_input":
            return self._handle_account_input(session, user_input, tool_name)
        
        elif session.state == "otp_verification":
            return self._handle_otp_verification(session, user_input, bank_id, tool_name)
        
        else:
            return {
                "response": "Something went wrong. Please start again.",
                "state": "completed",
                "success": False
            }
    
    def _handle_account_input(
        self,
        session: ToolSession,
        account_number: str,
        tool_name: str
    ) -> Dict[str, Any]:
        """Handle account number input"""
        
        # Validate account number format
        account_number = account_number.strip()
        if not account_number.isdigit() or len(account_number) != 10:
            return {
                "response": "❌ Invalid account number. Please enter a valid 10-digit account number.",
                "state": "account_input",
                "success": False
            }
        
        # Validate account exists (demo validation)
        account = self.db.query(CustomerAccount).filter(
            CustomerAccount.account_number == account_number,
            CustomerAccount.is_active == True
        ).first()
        
        if not account:
            return {
                "response": f"❌ Account number {account_number} not found. Please check and try again.",
                "state": "account_input",
                "success": False
            }
        
        # Generate and "send" OTP
        otp = self.demo_otp
        session.account_number = account_number
        session.otp_sent = otp
        session.state = "otp_verification"
        session.data = json.dumps({"customer_name": account.customer_name})
        self.db.commit()
        
        return {
            "response": f"✅ Account verified for {account.customer_name}.\n\n🔐 We've sent an OTP to your registered mobile number ending in **{account.mobile_number[-4:]}**.\n\nPlease enter the OTP to proceed.\n\n💡 Demo OTP: {otp}",
            "state": "otp_verification",
            "success": True,
            "account_number": account_number
        }
    
    def _handle_otp_verification(
        self,
        session: ToolSession,
        otp_input: str,
        bank_id: int,
        tool_name: str
    ) -> Dict[str, Any]:
        """Handle OTP verification and execute tool"""
        
        otp_input = otp_input.strip()
        
        if otp_input != session.otp_sent:
            return {
                "response": "❌ Invalid OTP. Please try again.\n\n💡 Demo OTP: " + session.otp_sent,
                "state": "otp_verification",
                "success": False
            }
        
        # OTP verified - execute the actual tool
        result = self._execute_tool_action(session, bank_id, tool_name)
        
        # Mark session as completed
        session.state = "completed"
        self.db.commit()
        
        return result
    
    @traceable(run_type="tool", name="execute_tool_action")
    def _execute_tool_action(
        self,
        session: ToolSession,
        bank_id: int,
        tool_name: str
    ) -> Dict[str, Any]:
        """Execute the actual tool action"""
        
        account = self.db.query(CustomerAccount).filter(
            CustomerAccount.account_number == session.account_number
        ).first()
        
        if not account:
            return {
                "response": "❌ Account not found.",
                "state": "completed",
                "success": False
            }
        
        # 1. Check for Configured API Endpoint first
        bank_tool = self.db.query(BankTool).join(AITool).filter(
            BankTool.bank_id == bank_id,
            AITool.name == tool_name
        ).first()

        if bank_tool and bank_tool.api_endpoint:
            try:
                api_response = self._call_external_api(bank_tool, account, session)
                return {
                    "response": api_response,
                    "state": "completed",
                    "success": True
                }
            except Exception as e:
                return {
                    "response": f"⚠️ **System Error:** Failed to connect to bank server.\n\nError: {str(e)}",
                    "state": "completed",
                    "success": False
                }

        # 2. Fallback to Mock Logic (Demo Mode)
        if tool_name == "balance_enquiry":
            return {
                "response": f"✅ **Balance Enquiry Successful**\n\n👤 Account Holder: {account.customer_name}\n💰 Available Balance: **NPR {account.balance:,.2f}**\n📱 Mobile: {account.mobile_number}\n\nThank you for using our service! 🙏",
                "state": "completed",
                "success": True,
                "data": {
                    "balance": account.balance,
                    "account_number": account.account_number
                }
            }
        
        elif tool_name == "account_blocked":  # Old tool name fallback
            return {
                "response": f"✅ **Account Unblock Request Submitted**\n\n👤 Account Holder: {account.customer_name}\n📋 Request ID: #{random.randint(10000, 99999)}\n\nYour account unblock request has been submitted successfully.\n\nThank you! 🙏",
                "state": "completed",
                "success": True
            }

        # Handle seeded tool names
        elif tool_name == "mobank_register":
             return {
                "response": f"✅ **Mobile Banking Registration Successful**\n\n👤 Account Holder: {account.customer_name}\n📱 Registered Mobile: {account.mobile_number}\n🆔 User ID: {account.account_number}\n\n📲 Download our mobile app from Play Store/App Store.\n\nThank you! 🙏",
                "state": "completed",
                "success": True
            }
            
        elif tool_name in ["mobank_block", "card_block", "account_block"]:
             return {
                "response": f"✅ **Block Request Processed**\n\nService: {tool_name.replace('_', ' ').title()}\n👤 Account Holder: {account.customer_name}\n\nYour request has been processed immediately for security.",
                "state": "completed",
                "success": True
            }

        elif tool_name in ["mobank_unblock", "card_unblock"]:
             return {
                "response": f"✅ **Unblock Request Submitted**\n\nService: {tool_name.replace('_', ' ').title()}\n👤 Account Holder: {account.customer_name}\n\nYour request is under review. You will receive an SMS shortly.",
                "state": "completed",
                "success": True
            }
            
        elif tool_name == "cheque_request":
            return {
                "response": f"✅ **Cheque Book Request Submitted**\n\n👤 Account Holder: {account.customer_name}\n📋 Request ID: #{random.randint(10000, 99999)}\n📦 Cheque Leaves: 25\n\nYour new cheque book will be dispatched to your registered address within 5 working days.\n\nThank you! 🙏",
                "state": "completed",
                "success": True
            }
            
        elif tool_name == "statement_request":
             return {
                "response": f"✅ **Statement Request Submitted**\n\n👤 Account Holder: {account.customer_name}\n📧 Email: {account.email}\n\nYour statement has been generated and sent to your email address.",
                "state": "completed",
                "success": True
            }
        
        elif tool_name == "complain":
            return {
                "response": f"✅ **Complaint Registered Successfully**\n\n👤 Name: {account.customer_name}\n📋 Complaint ID: #{random.randint(10000, 99999)}\n📧 Email: {account.email}\n\nYour complaint has been registered. Our customer service team will contact you within 24 hours.\n\nThank you for your feedback! 🙏",
                "state": "completed",
                "success": True
            }
            
        return {
            "response": "✅ Request submitted successfully!",
            "state": "completed",
            "success": True
        }

    @traceable(run_type="llm", name="call_external_api")
    def _call_external_api(self, bank_tool: BankTool, account: CustomerAccount, session: ToolSession) -> str:
        """
        Dynamically call external API based on configuration.
        """
        import requests
        
        # 1. Parse Parameters
        params = {}
        if bank_tool.parameter_mapping:
            mapping = json.loads(bank_tool.parameter_mapping)
            # mapping format: {"api_field": "source_field"}
            # sources: account_number, customer_name, mobile, email, input...
            
            source_data = {
                "account_number": account.account_number,
                "customer_name": account.customer_name,
                "mobile_number": account.mobile_number,
                "email": account.email,
                "otp_source": session.otp_sent # If API needs to verify OTP
            }
            
            for api_field, source_field in mapping.items():
                if source_field in source_data:
                    params[api_field] = source_data[source_field]
                else:
                    # literal value? or strict error? Use empty string for now
                    params[api_field] = ""
        else:
            # Default simple payload
            params = {"account_number": account.account_number}

        # 2. Make Request
        headers = {"Content-Type": "application/json"}
        if bank_tool.api_headers:
            headers.update(json.loads(bank_tool.api_headers))

        try:
            if bank_tool.api_method == "GET":
                resp = requests.get(bank_tool.api_endpoint, params=params, headers=headers, timeout=10)
            else:
                resp = requests.post(bank_tool.api_endpoint, json=params, headers=headers, timeout=10)
            
            resp.raise_for_status()
            data = resp.json()
            
            # 3. Map Response
            # If a response mapping template exists, use it (Simple python format string for now)
            # e.g. "Your balance is {balance}"
            if bank_tool.response_mapping:
                 # Very simple text interpolation
                 # response_mapping value: "Success! TxID: {transaction_id}"
                 # API returns: {"transaction_id": 123}
                 return bank_tool.response_mapping.format(**data)
            
            # Default to dumping JSON if no map
            return f"✅ **Request Successful**\n\nResponse:\n```json\n{json.dumps(data, indent=2)}\n```"

        except Exception as e:
            raise Exception(f"API Call Failed: {str(e)}")
    
    def get_tool_initial_message(self, tool_name: str) -> str:
        """Get the initial message for a tool"""
        tool = self.db.query(AITool).filter(AITool.name == tool_name).first()
        
        if not tool:
            return "Please enter your 10-digit account number to proceed."
        
        if tool.requires_account_number:
            return f"**{tool.display_name}**\n\n{tool.description}\n\nPlease enter your 10-digit account number to proceed."
        else:
            return f"**{tool.display_name}**\n\n{tool.description}\n\nHow can I assist you?"
    
    def clear_session(self, session_id: str, tool_name: str):
        """Clear a tool session"""
        self.db.query(ToolSession).filter(
            ToolSession.session_id == session_id,
            ToolSession.tool_name == tool_name
        ).delete()
        self.db.commit()
