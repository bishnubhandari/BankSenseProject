from app.database import SessionLocal
from app.models_agentic import AITool, BankTool
import app.models # Register Bank model


def seed_tools():
    db = SessionLocal()
    
    tools = [
        # MoBank Services
        {
            "name": "mobank_register",
            "display_name": "MoBank Registration",
            "description": "Register for new Mobile Banking service.",
            "requires_account_number": True,
            "requires_otp": True
        },
        {
            "name": "mobank_block",
            "display_name": "Block Mobile Banking",
            "description": "Indyvidually block Mobile Banking access.",
            "requires_account_number": True,
            "requires_otp": True
        },
        {
            "name": "mobank_unblock",
            "display_name": "Unblock Mobile Banking",
            "description": "Restore Mobile Banking access.",
            "requires_account_number": True,
            "requires_otp": True
        },
        {
            "name": "mobank_pin_regen",
            "display_name": "Regenerate MoBank PIN",
            "description": "Reset your Mobile Banking Login/Transaction PIN.",
            "requires_account_number": True,
            "requires_otp": True
        },
        
        # Card Services
        {
            "name": "card_block",
            "display_name": "Block Card",
            "description": "Permanently or temporarily block your Debit/Credit card.",
            "requires_account_number": True,
            "requires_otp": True
        },
        {
            "name": "card_unblock",
            "display_name": "Unblock Card",
            "description": "Re-activate your blocked card.",
            "requires_account_number": True,
            "requires_otp": True
        },
        
        # Account Services
        {
            "name": "balance_enquiry",
            "display_name": "Balance Enquiry",
            "description": "Check your current account balance.",
            "requires_account_number": True,
            "requires_otp": True
        },
        {
            "name": "account_block",
            "display_name": "Freeze Account",
            "description": "Temporarily freeze all transactions in your account.",
            "requires_account_number": True,
            "requires_otp": True
        },
        {
            "name": "cheque_request",
            "display_name": "Request Cheque Book",
            "description": "Order a new cheque book to your registered address.",
            "requires_account_number": True,
            "requires_otp": True
        },
        {
            "name": "statement_request",
            "display_name": "Statement Request",
            "description": "Request account statement via Email.",
            "requires_account_number": True,
            "requires_otp": True
        }
    ]
    
    print("🌱 Seeding Tools...")
    for t in tools:
        existing = db.query(AITool).filter(AITool.name == t['name']).first()
        if not existing:
            new_tool = AITool(**t)
            db.add(new_tool)
            print(f"   Created: {t['display_name']}")
        else:
            print(f"   Skipped (Exists): {t['display_name']}")
            
    db.commit()
    
    # Associate with Bank ID 1 (Default)
    all_tools = db.query(AITool).all()
    print("\n🔗 Linking to Bank ID 1...")
    for tool in all_tools:
        exists = db.query(BankTool).filter(BankTool.bank_id == 1, BankTool.tool_id == tool.id).first()
        if not exists:
            bt = BankTool(bank_id=1, tool_id=tool.id, is_enabled=True)
            db.add(bt)
            print(f"   Linked: {tool.name}")
            
    db.commit()
    db.close()
    print("✅ Seeding Complete.")

if __name__ == "__main__":
    seed_tools()
