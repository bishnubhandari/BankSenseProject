from app.database import SessionLocal
import app.models # Register Banks table
from app.models_agentic import CustomerAccount, AgentWorkflow, BankTool, AITool, BankConfig
import json

def seed_scenario():
    print("🌱 Seeding Mobile Banking Scenario...")
    db = SessionLocal()

    # 1. Seed Customer Data
    print("👤 Creating Customer Accounts...")
    customers = [
        # Subscriber & Active (Happy Path)
        CustomerAccount(
            account_number="0010010001",
            customer_name="Happy Customer",
            mobile_number="9841000001",
            email="happy@example.com",
            is_mobank_subscribed=True,
            is_mobank_blocked=False,
            balance=50000.0,
            is_active=True
        ),
        # Not Subscribed
        CustomerAccount(
             account_number="0010010002",
             customer_name="Unsubscribed User",
             mobile_number="9841000002",
             email="unsub@example.com",
             is_mobank_subscribed=False,
             is_mobank_blocked=False,
             balance=10000.0,
             is_active=True
        ),
        # Blocked
        CustomerAccount(
             account_number="0010010003",
             customer_name="Blocked User",
             mobile_number="9841000003",
             email="blocked@example.com",
             is_mobank_subscribed=True,
             is_mobank_blocked=True,
             balance=25000.0,
             is_active=True
        )
    ]

    for cust in customers:
        # Check if exists
        exists = db.query(CustomerAccount).filter(CustomerAccount.account_number == cust.account_number).first()
        if not exists:
            db.add(cust)
            print(f"   + Added Customer: {cust.customer_name} ({cust.account_number})")
        else:
            # Update status
            exists.is_mobank_subscribed = cust.is_mobank_subscribed
            exists.is_mobank_blocked = cust.is_mobank_blocked
            print(f"   * Updated Customer: {cust.customer_name}")
    
    db.commit()

    # 2. Configure Pin Regeneration Tool (BankTool)
    print("🛠️ Configuring 'mobank_pin_regen' Tool...")
    tool_name = "mobank_pin_regen"
    tool = db.query(AITool).filter(AITool.name == tool_name).first()
    
    if not tool:
        print(f"❌ Error: Tool '{tool_name}' not found. Please run seed_tools.py first.")
    else:
        bank_id = 1
        bank_tool = db.query(BankTool).filter(BankTool.bank_id == bank_id, BankTool.tool_id == tool.id).first()
        if not bank_tool:
            bank_tool = BankTool(bank_id=bank_id, tool_id=tool.id)
            db.add(bank_tool)
        
        # Configure for Mock API (Legacy fields still used for Final Action)
        bank_tool.is_enabled = True
        bank_tool.api_endpoint = "http://localhost:8000/api/external/mobank/pin-regen-final"
        bank_tool.api_method = "POST"
        
        # New Advanced Config
        bank_tool.requires_verification = True
        bank_tool.verification_api = "http://localhost:8000/api/external/verify-customer"
        
        bank_tool.requires_otp = True
        bank_tool.otp_channel = "mobile"
        bank_tool.otp_gen_api = "http://localhost:8000/api/external/otp/generate"
        bank_tool.otp_verify_api = "http://localhost:8000/api/external/otp/verify"
        
        # Mapping: Workflow Variables -> API Parameters
        # Note: We need a smarter mapping that applies to all these endpoints?
        # Or assumes standard param names?
        # Let's assume the WorkflowExecutor sends the mapped 'account_number' to all APIs if they match.
        mapping_regen = {
            "account_number": "accNo",
            "mobile_number": "mobNo",
            "customer_name": "custName"
        }
        bank_tool.parameter_mapping = json.dumps(mapping_regen)
        bank_tool.response_mapping = "{message}" 
        db.commit()
        print("   ✅ Tool 'mobank_pin_regen' configured with Advanced Security.")

    # 3. Create Workflow
    print("⚡ Creating 'Pin Regeneration' Workflow...")
    workflow_name = "Regenerate Mobile Banking PIN"
    
    # Check if exists
    wf = db.query(AgentWorkflow).filter(AgentWorkflow.bank_id == 1, AgentWorkflow.name == workflow_name).first()
    if wf:
         db.delete(wf) # recreate for clean state
         db.commit()

    steps = [
        {
            "id": "accNo",
            "label": "Please enter your 10-digit Account Number.",
            "type": "text",
            "validation": {
                "regex": "^\\d{10}$",
                "error": "Invalid format. Must be 10 digits."
            }
        },
        {
            "id": "mobNo",
            "label": "Enter your Registered Mobile Number (must start with 9).",
            "type": "text",
             "validation": {
                "regex": "^9\\d{9}$",
                "error": "Invalid mobile number. Must be 10 digits starting with 9."
            }
        },
        {
            "id": "custName",
            "label": "Please enter your full Name as per bank records.",
            "type": "text"
        }
        # OTP Step REMOVED - Handled by Tool Logic now
    ]

    new_wf = AgentWorkflow(
        bank_id=1,
        name=workflow_name,
        description="Self-service PIN reset for Mobile Banking",
        trigger_phrases=json.dumps(["forgot pin", "reset pin", "mobile banking pin", "regenerate pin"]),
        steps=json.dumps(steps),
        final_tool="mobank_pin_regen", # Must match AITool.name
        initial_message="**Mobile Banking PIN Reset**\n\nI can help you reset your PIN. I'll need to verify your details first.",
        success_message="✅ **PIN Successfully Reset!**\n\nYour new PIN has been sent via SMS. Please change it after your first login.",
        is_active=True
    )
    db.add(new_wf)
    db.commit()
    print("   ✅ Workflow created.")

    print("🚀 Scenario Setup Complete!")

if __name__ == "__main__":
    seed_scenario()
