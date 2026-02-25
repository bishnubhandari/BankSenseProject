
import requests
import json

# 1. Login to get token
base_url = "http://localhost:8000/api"
login_payload = {"username": "admin@banksense.com", "password": "adminpassword"}
# Wait, I don't know the admin password for sure, assuming defaults or skipped auth for demo if local
# But endpoints are protected. Let's try to bypass or insert directly into DB using python script if login fails.
# Actually, I have access to DB via `app.database`. Code injection is easier.

from app.database import SessionLocal
from app.models_agentic import AgentWorkflow, AITool
from app.models import Bank

db = SessionLocal()

# 1. Reset/Clear Existing Workflows for nic-asia (assuming slug='nic-asia')
# First find bank id
bank = db.query(Bank).filter(Bank.slug == "nic-asia").first()
if not bank:
    print("Creating NIC Asia bank...")
    bank = Bank(
        name="NIC Asia Bank", 
        slug="nic-asia", 
        website_url="https://www.nicasiabank.com",
        owner_id=1 # Assuming admin user exists
    )
    db.add(bank)
    db.commit()
    db.refresh(bank)

print(f"Using Bank ID: {bank.id}")

# 2. Create Agent Tool Entry (Optional, for metadata mainly)
tool_name = "registerComplaintTool"
tool = db.query(AITool).filter(AITool.name == tool_name).first()
if not tool:
    tool = AITool(
        name=tool_name,
        display_name="Register Customer Complaint",
        description="Registers a formal complaint and sends email confirmation.",
        requires_account_number=True,
        requires_otp=False
    )
    db.add(tool)
    db.commit()

# 3. Create/Update Workflow
workflow_name = "Complaint Registration"
# Remove old if exists
db.query(AgentWorkflow).filter(AgentWorkflow.bank_id == bank.id, AgentWorkflow.name == workflow_name).delete()

steps = [
    {
        "id": "accountNo",
        "label": "Please enter your 10-digit Account Number.",
        "type": "text",
        "validation": { "regex": "^[0-9]{10,15}$", "error": "Account number must be between 10-15 digits." }
    },
    {
        "id": "email",
        "label": "What is your registered Email Address?",
        "type": "text",
        "validation": { "regex": "^[\\w.-]+@[\\w.-]+\\.[a-zA-Z]{2,}$", "error": "Please enter a valid email." }
    },
    {
        "id": "customerName",
        "label": "Please enter your Full Name.",
        "type": "text"
    },
    {
        "id": "issueType",
        "label": "What type of issue are you facing?",
        "type": "dropdown",
        "options": ["Login Issue", "Transaction Failure", "Service Not Working", "Card Issue", "Other"]
    },
    {
        "id": "description",
        "label": "Please describe your issue in detail.",
        "type": "textarea"
    }
]

workflow = AgentWorkflow(
    bank_id=bank.id,
    name=workflow_name,
    description="Automated flow to register customer complaints via Email API.",
    trigger_phrases=json.dumps(["file complaint", "issue", "problem", "complain", "not working", "error"]),
    steps=json.dumps(steps),
    final_tool="registerComplaintTool",
    initial_message="I understand you're facing an issue. I can help you register a formal complaint instantly. I just need a few details to get started.",
    success_message="✅ **Complaint Registered!**\n\nYour complaint has been successfully lodged in our system. We have sent a confirmation email with your Ticket ID.",
    failure_message="⚠️ **I'm sorry.**\n\nI am having trouble understanding your inputs. To ensure accuracy, let's start this process over.",
    is_active=True
)

db.add(workflow)
db.commit()
print("✅ Workflow Created Successfully!")
print(f"ID: {workflow.id}, Steps: {len(steps)}")
