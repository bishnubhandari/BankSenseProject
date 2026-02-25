"""
Simplified BankSense Backend - Demo Version
This version works with Python 3.13 and uses mock data
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict
import uvicorn

app = FastAPI(
    title="BankSense API - Demo",
    description="Simplified demo version with mock data",
    version="1.0.0-demo"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mock Data
MOCK_BANKS = [
    {"id": 1, "name": "NIC Asia Bank", "slug": "nic-asia", "website_url": "https://www.nicasiabank.com", "theme_color": "#1E40AF", "is_active": True},
    {"id": 2, "name": "Himalayan Bank", "slug": "himalayan", "website_url": "https://www.himalayanbank.com", "theme_color": "#DC2626", "is_active": True},
    {"id": 3, "name": "Standard Chartered Bank", "slug": "standard-chartered", "website_url": "https://www.sc.com/np", "theme_color": "#059669", "is_active": True},
    {"id": 4, "name": "Nepal Investment Bank", "slug": "nib", "website_url": "https://www.nibl.com.np", "theme_color": "#7C3AED", "is_active": True},
    {"id": 5, "name": "Global IME Bank", "slug": "global-ime", "website_url": "https://www.globalimebank.com", "theme_color": "#EA580C", "is_active": True},
    {"id": 6, "name": "Nabil Bank", "slug": "nabil", "website_url": "https://www.nabilbank.com", "theme_color": "#0891B2", "is_active": True},
    {"id": 7, "name": "Everest Bank", "slug": "everest", "website_url": "https://www.everestbankltd.com", "theme_color": "#DB2777", "is_active": True},
    {"id": 8, "name": "Kumari Bank", "slug": "kumari", "website_url": "https://www.kumaribank.com", "theme_color": "#65A30D", "is_active": True},
]

@app.get("/")
def root():
    return {"message": "BankSense API - Demo Version", "status": "running"}

@app.get("/api/banks")
def get_banks():
    return MOCK_BANKS

@app.get("/api/banks/{slug}")
def get_bank(slug: str):
    for bank in MOCK_BANKS:
        if bank["slug"] == slug:
            return bank
    return {"error": "Bank not found"}, 404

@app.post("/api/chat/bank/{slug}")
def chat_with_bank(slug: str, request: Dict):
    bank_name = next((b["name"] for b in MOCK_BANKS if b["slug"] == slug), "Bank")
    
    responses = {
        "interest": f"At {bank_name}, we offer competitive interest rates: Savings Account: 5-7% p.a., Fixed Deposit: 8-11% p.a., and Home Loans starting from 9.5% p.a.",
        "loan": f"{bank_name} provides various loan products including Home Loans, Personal Loans, Auto Loans, and Business Loans with flexible repayment options.",
        "account": f"You can open a savings account at {bank_name} with just NPR 500. We offer online banking, mobile banking, and debit card facilities.",
        "credit": f"{bank_name} offers premium credit cards with cashback, reward points, and exclusive discounts at partner merchants.",
    }
    
    message = request.get("message", "").lower()
    
    for keyword, response in responses.items():
        if keyword in message:
            return {
                "response": response,
                "session_id": "demo-session",
                "sources": []
            }
    
    return {
        "response": f"Thank you for your question about {bank_name}. I can help you with information about our interest rates, loans, accounts, and credit cards. What would you like to know?",
        "session_id": "demo-session",
        "sources": []
    }

@app.post("/api/chat/compare")
def compare_banks(request: Dict):
    message = request.get("message", "").lower()
    
    if "interest" in message or "rate" in message:
        response = """Here's a comparison of savings account interest rates across major banks:

- **NIC Asia Bank**: 6.5% p.a.
- **Himalayan Bank**: 6.0% p.a.
- **Standard Chartered**: 5.5% p.a.
- **Nepal Investment Bank**: 6.8% p.a.
- **Global IME Bank**: 6.2% p.a.

*Note: Rates may vary based on account balance and tenure.*"""
    
    elif "loan" in message or "home" in message:
        response = """Home Loan Interest Rates Comparison:

- **NIC Asia Bank**: 9.5% - 11.5%
- **Himalayan Bank**: 9.8% - 11.8%
- **Standard Chartered**: 10.0% - 12.0%
- **Nepal Investment Bank**: 9.3% - 11.3%
- **Global IME Bank**: 9.6% - 11.6%

*Best rate: Nepal Investment Bank at 9.3%*"""
    
    elif "credit card" in message or "card" in message:
        response = """Credit Card Comparison:

- **NIC Asia**: Visa Platinum - 2% cashback
- **Himalayan**: Mastercard Gold - Reward points
- **Standard Chartered**: Visa Infinite - Travel benefits
- **Nabil**: Mastercard World - Dining discounts

*Best for cashback: NIC Asia Visa Platinum*"""
    
    else:
        response = """I can help you compare:
- **Interest Rates** - Savings, FD, and loan rates
- **Home Loans** - Best rates and terms
- **Credit Cards** - Benefits and rewards
- **Account Features** - Minimum balance, fees

What would you like to compare?"""
    
    return {
        "response": response,
        "session_id": "demo-session",
        "sources": []
    }

if __name__ == "__main__":
    print("🚀 Starting BankSense Demo Backend...")
    print("📍 API running at: http://localhost:8000")
    print("📖 API Docs at: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)
