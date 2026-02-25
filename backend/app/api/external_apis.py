import requests
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from app.database import get_db
from app.models_external import APIEndpoint, APIAuthConfig
from pydantic import BaseModel
from typing import List, Optional, Any, Dict
import json

router = APIRouter(prefix="/api/external", tags=["External APIs"])

# --- Pydantic Models ---

class AuthConfigCreate(BaseModel):
    bank_id: int
    name: str
    type: str
    credentials: Dict[str, Any]

class AuthConfigResponse(AuthConfigCreate):
    id: int
    class Config:
        orm_mode = True

class EndpointCreate(BaseModel):
    bank_id: int
    name: str
    description: Optional[str] = None
    method: str
    url: str
    headers: Optional[Dict[str, str]] = {}
    params: Optional[List[Dict[str, Any]]] = []
    body_template: Optional[Dict[str, Any]] = {}
    path_variables: Optional[List[Dict[str, Any]]] = []
    auth_config_id: Optional[int] = None

class EndpointResponse(EndpointCreate):
    id: int
    class Config:
        orm_mode = True

class TestRequest(BaseModel):
    method: str
    url: str
    headers: Dict[str, str] = {}
    params: Dict[str, Any] = {}
    body: Any = None
    auth_config_id: Optional[int] = None
    auth_override: Optional[Dict[str, Any]] = None

# --- Auth Config Routes ---

@router.get("/auth-configs/{bank_id}", response_model=List[AuthConfigResponse])
def get_auth_configs(bank_id: int, db: Session = Depends(get_db)):
    return db.query(APIAuthConfig).filter(APIAuthConfig.bank_id == bank_id).all()

@router.post("/auth-configs", response_model=AuthConfigResponse)
def create_auth_config(config: AuthConfigCreate, db: Session = Depends(get_db)):
    db_config = APIAuthConfig(**config.dict())
    db.add(db_config)
    db.commit()
    db.refresh(db_config)
    return db_config

@router.delete("/auth-configs/{id}")
def delete_auth_config(id: int, db: Session = Depends(get_db)):
    db.query(APIAuthConfig).filter(APIAuthConfig.id == id).delete()
    db.commit()
    return {"status": "success"}

# --- Endpoint Routes ---

@router.get("/endpoints/{bank_id}", response_model=List[EndpointResponse])
def get_endpoints(bank_id: int, db: Session = Depends(get_db)):
    return db.query(APIEndpoint).filter(APIEndpoint.bank_id == bank_id).all()

@router.post("/endpoints", response_model=EndpointResponse)
def create_endpoint(endpoint: EndpointCreate, db: Session = Depends(get_db)):
    db_endpoint = APIEndpoint(**endpoint.dict())
    db.add(db_endpoint)
    db.commit()
    db.refresh(db_endpoint)
    return db_endpoint

@router.put("/endpoints/{id}", response_model=EndpointResponse)
def update_endpoint(id: int, endpoint: EndpointCreate, db: Session = Depends(get_db)):
    db_endpoint = db.query(APIEndpoint).filter(APIEndpoint.id == id).first()
    if not db_endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    
    for key, value in endpoint.dict().items():
        setattr(db_endpoint, key, value)
    
    db.commit()
    db.refresh(db_endpoint)
    return db_endpoint

@router.delete("/endpoints/{id}")
def delete_endpoint(id: int, db: Session = Depends(get_db)):
    db.query(APIEndpoint).filter(APIEndpoint.id == id).delete()
    db.commit()
    return {"status": "success"}

# --- Execution ---

@router.post("/test-execution")
def execute_endpoint(request: TestRequest, db: Session = Depends(get_db)):
    """
    Proxy endpoint to test external APIs. 
    Handles Auth injection based on auth_config_id or override.
    """
    req_headers = request.headers.copy()
    req_auth = None

    # Handle Auth
    if request.auth_config_id:
        auth_config = db.query(APIAuthConfig).get(request.auth_config_id)
        if auth_config:
            if auth_config.type == "basic":
                req_auth = (auth_config.credentials.get("username"), auth_config.credentials.get("password"))
            elif auth_config.type == "bearer":
                token = auth_config.credentials.get("token")
                req_headers["Authorization"] = f"Bearer {token}"
            elif auth_config.type == "api_key":
                key = auth_config.credentials.get("key")
                val = auth_config.credentials.get("value")
                in_loc = auth_config.credentials.get("in", "header")
                if in_loc == "header":
                    req_headers[key] = val
                # Implement 'query' param auth later if needed

    try:
        response = requests.request(
            method=request.method,
            url=request.url,
            headers=req_headers,
            params=request.params,
            json=request.body if request.body else None,
            auth=req_auth,
            timeout=10
        )
        
        try:
            json_response = response.json()
        except:
            json_response = None

        return {
            "status": response.status_code,
            "headers": dict(response.headers),
            "body": json_response or response.text,
            "time_ms": response.elapsed.total_seconds() * 1000
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- Banking Domain Services (New) ---

class ComplaintRequest(BaseModel):
    account_number: str
    email: str
    customer_name: str
    complaint_nature: str
    complaint_description: str


@router.post("/banks/{bank_id}/complaints")
def register_complaint(bank_id: int, request: ComplaintRequest):
    """
    Simulates a Core Banking API for registering complaints.
    Sends an email to the customer upon success.
    """
    import uuid
    import datetime
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart

    # 1. Generate ID
    complaint_id = f"CMP-{uuid.uuid4().hex[:8].upper()}"
    initiated_date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 2. Prepare Email
    sender_email = "bishnubhandari2013@gmail.com"
    sender_password = "F3%vL8#mP1@xR6*nY"  # Using provided credentials
    
    subject = f"Complaint Received: {complaint_id}"
    body = f"""
    Dear {request.customer_name},

    We have received your complaint.

    Complaint ID: {complaint_id}
    Date: {initiated_date}
    Nature: {request.complaint_nature}
    Description: {request.complaint_description}
    Account: {request.account_number}

    Our team will review this shortly.

    Regards,
    Bank Support Team
    """

    # 3. Send Email
    try:
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = request.email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        # Connect to Gmail SMTP
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password) # Note: This usually requires App Password
        server.send_message(msg)
        server.quit()
        email_status = "sent"
    except Exception as e:
        print(f"Failed to send email: {e}")
        email_status = f"failed: {str(e)}"

    # 4. Return API Response
    return {
        "status": "success",
        "complaint_id": complaint_id,
        "initiated_date": initiated_date,
        "email_status": email_status,
        "message": "Complaint registered successfully."
    }
