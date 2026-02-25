from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from app.database import get_db
from app.models_agentic import CustomerAccount
from sqlalchemy.orm import Session
import random

router = APIRouter()

# Reusing previous models + new ones
class OTPRequest(BaseModel):
    account_number: str
    mobile_number: str

class VerificationRequest(BaseModel):
    account_number: str
    mobile_number: str
    customer_name: str

class OTPVerifyRequest(BaseModel):
    account_number: str
    otp: str

class PinRegenRequest(BaseModel):
    account_number: str
    # Logic now assumes PIN regen is final step, maybe no params needed if trusted?
    # But usually backend still needs context.
    # We will pass 'account_number' at minimum or 'otp_token' if using real tokens.
    # For this mock, we'll just take account number to confirm.

@router.post("/verify-customer")
async def verify_customer(request: VerificationRequest, db: Session = Depends(get_db)):
    """
    Step 1: Verify Customer Identity
    """
    account = db.query(CustomerAccount).filter(
        CustomerAccount.account_number == request.account_number,
        CustomerAccount.mobile_number == request.mobile_number
    ).first()

    if not account:
        raise HTTPException(status_code=404, detail="Account or Mobile Number mismatch")

    if account.customer_name.strip().lower() != request.customer_name.strip().lower():
        raise HTTPException(status_code=400, detail="Customer Name mismatch")
    
    if account.is_mobank_blocked:
        raise HTTPException(status_code=403, detail="Mobile Banking is BLOCKED. Cannot proceed.")

    if not account.is_mobank_subscribed:
        raise HTTPException(status_code=403, detail="Mobile Banking NOT subscribed.")

    return {"status": "Success", "message": "Customer Verified"}


@router.post("/otp/generate")
async def generate_otp(request: OTPRequest, db: Session = Depends(get_db)):
    """
    Step 2: Generate OTP
    """
    # ... (Same logic, maybe lighter validaton since Verify passed)
    # Generate 6 digit
    mock_otp = str(random.randint(100000, 999999))
    print(f"📡 [Mock SMS] Sending OTP {mock_otp} to {request.mobile_number}")
    
    return {
        "status": "Success", 
        "message": "OTP Sent", 
        "debug_otp": mock_otp
    }

@router.post("/otp/verify")
async def verify_otp(request: OTPVerifyRequest):
    """
    Step 3: Verify OTP
    """
    if len(request.otp) == 6 and request.otp.isdigit():
        return {"status": "Success", "message": "OTP Verified"}
    else:
        raise HTTPException(status_code=400, detail="Invalid OTP format")


@router.post("/mobank/pin-regen-final")
async def regenerate_pin_final(request: PinRegenRequest):
    """
    Step 4: Final Action
    """
    new_pin = str(random.randint(1000, 9999))
    return {
        "status": "Success", 
        "message": "PIN Regeneration Successful! Your new PIN has been sent via SMS.",
        "data": {"new_pin": new_pin}
    }
