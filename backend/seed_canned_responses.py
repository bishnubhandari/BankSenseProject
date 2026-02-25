import sys
import os

# Ensure backend directory is in path
sys.path.append(os.path.join(os.path.dirname(__file__)))

from app.database import SessionLocal
from app.models import CannedResponse, Bank, User

def seed_responses():
    db = SessionLocal()
    try:
        # Fetch the primary bank (usually ID 1 or the first one)
        # In multi-tenant, we might want to seed for ALL banks.
        banks = db.query(Bank).all()
        
        if not banks:
            print("❌ No banks found in database. Cannot seed responses.")
            return

        sample_responses = [
            {
                "category": "Greeting",
                "title": "Professional Welcome", 
                "content": "Hello! Thank you for contacting BankSense Support. My name is [Agent Name]. How may I assist you today?"
            },
            {
                "category": "Greeting", 
                "title": "Follow-up Greeting",
                "content": "I hope you're having a good day! I see you have a query about your account. I'd be happy to help."
            },
            {
                "category": "Verification", 
                "title": "Identity Verification",
                "content": "For security purposes, could you please confirm your full name and the last 4 digits of your account number?"
            },
            {
                "category": "Verification", 
                "title": "ID Upload Request",
                "content": "To proceed with this request, we require a valid government-issued ID. Please use the attachment icon to upload a clear copy."
            },
            {
                "category": "Account", 
                "title": "Balance Check",
                "content": "Let me check your current account balance and recent transactions. Please give me a moment."
            },
            {
                "category": "Account", 
                "title": "Address Update Success",
                "content": "Great news! I have successfully updated your billing address in our system. Is there anything else you need?"
            },
            {
                "category": "Account", 
                "title": "Unlock Account",
                "content": "I have unlocked your account access. Please try logging in again now. Let me know if it works!"
            },
            {
                "category": "Loans & Credit", 
                "title": "Loan Application Status",
                "content": "Your loan application is currently under review by our credit team. You should receive an email update within 24-48 hours."
            },
            {
                "category": "Loans & Credit", 
                "title": "Credit Limit Increase",
                "content": "To request a credit limit increase, you can go to the 'Cards' section in your mobile app or I can submit a request for you right now."
            },
            {
                "category": "Technical", 
                "title": "App Troubleshooting",
                "content": "Please try clearing your app cache or reinstalling the application. This often resolves login errors."
            },
            {
                "category": "Technical", 
                "title": "Screenshot Request",
                "content": "Could you please provide a screenshot of the error message you are seeing? This will help us diagnose the issue faster."
            },
            {
                "category": "Transfer", 
                "title": "Transfer Escalation",
                "content": "I need to escalate this issue to our technical team for further investigation. They will contact you via email shortly."
            },
            {
                "category": "Transfer", 
                "title": "Live Agent Handoff",
                "content": "I am connecting you with a specialist who has more expertise in this area. Please hold for a moment."
            },
            {
                "category": "Closing", 
                "title": "Standard Closing",
                "content": "Thank you for choosing BankSense. If you have no further questions, I'll go ahead and close this chat. Have a wonderful day!"
            },
            {
                "category": "Closing", 
                "title": "After-hours Closing",
                "content": "Our live support hours are 9 AM to 6 PM. Since we are closed now, I will log a ticket for you, and someone will reach out tomorrow."
            }
        ]

        print(f"Found {len(banks)} banks. Seeding responses...")

        count = 0
        for bank in banks:
            for resp_data in sample_responses:
                # Check if exists to avoid duplicates
                exists = db.query(CannedResponse).filter(
                    CannedResponse.bank_id == bank.id,
                    CannedResponse.title == resp_data["title"]
                ).first()

                if not exists:
                    new_canned = CannedResponse(
                        bank_id=bank.id,
                        category=resp_data["category"],
                        title=resp_data["title"],
                        content=resp_data["content"]
                    )
                    db.add(new_canned)
                    count += 1
        
        db.commit()
        print(f"✅ Successfully added {count} canned responses across {len(banks)} banks.")

    except Exception as e:
        print(f"❌ Error seeding data: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_responses()
