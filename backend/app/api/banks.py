from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models import Bank, User
from app.schemas import BankCreate, BankUpdate, BankResponse
from app.config import settings
from app.auth_security import get_password_hash
from urllib.parse import urlparse
import os
import shutil
from datetime import datetime

router = APIRouter()


@router.post("/admin/banks", response_model=BankResponse, status_code=status.HTTP_201_CREATED)
async def create_bank(bank: BankCreate, db: Session = Depends(get_db)):
    """Create a new bank (Admin only)"""
    # Check if slug already exists
    existing_bank = db.query(Bank).filter(Bank.slug == bank.slug).first()
    if existing_bank:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Bank with slug '{bank.slug}' already exists"
        )
    
    # 1. Generate Default Admin Email from Domain
    try:
        domain = urlparse(bank.website_url).netloc.replace('www.', '')
        if not domain:
            domain = f"{bank.slug}.com"
        admin_email = f"admin@{domain}"
    except Exception:
        admin_email = f"admin@{bank.slug}.com"
        
    # 2. Check or Create the Admin User
    admin_user = db.query(User).filter(User.email == admin_email).first()
    if not admin_user:
        hashed_pwd = get_password_hash("admin123")
        admin_user = User(
            email=admin_email,
            hashed_password=hashed_pwd,
            role="user",  # Bank Admin is a 'user' role restricted to their bank
            is_active=True
        )
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
    
    # 3. Create Bank and Assign Owner
    bank_data = bank.model_dump()
    db_bank = Bank(**bank_data)
    db_bank.owner_id = admin_user.id
    
    db.add(db_bank)
    db.commit()
    db.refresh(db_bank)
    return db_bank


@router.get("/admin/banks", response_model=List[BankResponse])
async def list_all_banks(db: Session = Depends(get_db)):
    """List all banks including inactive ones (Admin only)"""
    banks = db.query(Bank).order_by(Bank.name).all()
    return banks


@router.get("/banks", response_model=List[BankResponse])
async def list_active_banks(db: Session = Depends(get_db)):
    """List all active banks (Public endpoint)"""
    banks = db.query(Bank).filter(Bank.is_active == True).order_by(Bank.name).all()
    return banks


@router.get("/admin/banks/{bank_id}", response_model=BankResponse)
async def get_admin_bank(bank_id: int, db: Session = Depends(get_db)):
    """Get a specific bank by ID (Admin only)"""
    bank = db.query(Bank).filter(Bank.id == bank_id).first()
    if not bank:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bank with id {bank_id} not found"
        )
    return bank


@router.get("/banks/{bank_slug}", response_model=BankResponse)
async def get_bank(bank_slug: str, db: Session = Depends(get_db)):
    """Get a specific bank by slug"""
    bank = db.query(Bank).filter(Bank.slug == bank_slug).first()
    if not bank:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bank with slug '{bank_slug}' not found"
        )
    return bank


@router.put("/admin/banks/{bank_id}", response_model=BankResponse)
async def update_bank(bank_id: int, bank_update: BankUpdate, db: Session = Depends(get_db)):
    """Update a bank (Admin only)"""
    db_bank = db.query(Bank).filter(Bank.id == bank_id).first()
    if not db_bank:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bank with id {bank_id} not found"
        )
    
    # Check if slug is being changed and if it conflicts
    if bank_update.slug and bank_update.slug != db_bank.slug:
        existing_bank = db.query(Bank).filter(Bank.slug == bank_update.slug).first()
        if existing_bank:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Bank with slug '{bank_update.slug}' already exists"
            )
    
    # Update fields
    update_data = bank_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_bank, field, value)
    
    db_bank.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_bank)
    return db_bank


@router.delete("/admin/banks/{bank_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bank(bank_id: int, db: Session = Depends(get_db)):
    """Delete a bank (Admin only)"""
    db_bank = db.query(Bank).filter(Bank.id == bank_id).first()
    if not db_bank:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bank with id {bank_id} not found"
        )
    
    db.delete(db_bank)
    db.commit()
    return None


@router.post("/admin/banks/{bank_id}/upload-logo")
async def upload_bank_logo(
    bank_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload a logo for a bank (Admin only)"""
    db_bank = db.query(Bank).filter(Bank.id == bank_id).first()
    if not db_bank:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bank with id {bank_id} not found"
        )
    
    # Validate file type
    allowed_types = ["image/png", "image/jpeg", "image/jpg", "image/svg+xml"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PNG, JPG, JPEG, and SVG files are allowed"
        )
    
    # Create logos directory
    logos_dir = os.path.join(settings.UPLOAD_DIR, "logos")
    os.makedirs(logos_dir, exist_ok=True)
    
    # Generate filename
    file_extension = file.filename.split(".")[-1]
    filename = f"{db_bank.slug}.{file_extension}"
    file_path = os.path.join(logos_dir, filename)
    
    # Save file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Update bank logo URL
    logo_url = f"{settings.BACKEND_URL}/uploads/logos/{filename}"
    db_bank.logo_url = logo_url
    db_bank.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_bank)
    
    return {"logo_url": logo_url, "message": "Logo uploaded successfully"}
