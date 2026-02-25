from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from app.database import get_db
from app.models import User, Bank
from app.schemas import UserCreate, UserResponse, Token, BusinessRegistration
from app.auth_security import verify_password, get_password_hash, create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
from jose import JWTError, jwt
from app.auth_security import SECRET_KEY, ALGORITHM
import uuid
from typing import Optional

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

# --- Dependencies ---

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    """Get current user from JWT token"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception
    return user

async def get_current_active_user(current_user: User = Depends(get_current_user)):
    """Ensure user is active"""
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

async def get_admin_user(current_user: User = Depends(get_current_active_user)):
    """Ensure user is admin"""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Admin privileges required"
        )
    return current_user

async def get_bank_owner(bank_id: int, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Ensure user owns the bank or is admin"""
    bank = db.query(Bank).filter(Bank.id == bank_id).first()
    if not bank:
        raise HTTPException(status_code=404, detail="Bank not found")
    
    # Admin can access any bank, or user must own the bank
    if current_user.role != "admin" and bank.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to access this bank"
        )
    return bank

# --- Endpoints ---

@router.post("/register", response_model=UserResponse)
async def register(registration: BusinessRegistration, db: Session = Depends(get_db)):
    """Register a new business and user (pending approval)"""
    # Check if user exists
    if db.query(User).filter(User.email == registration.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
        
    # Check if business/bank slug exists
    slug = registration.business_name.lower().replace(" ", "-")
    if db.query(Bank).filter(Bank.slug == slug).first():
        slug = f"{slug}-{str(uuid.uuid4())[:4]}"
        
    # Create User (inactive by default, needs admin approval)
    user = User(
        email=registration.email,
        hashed_password=get_password_hash(registration.password),
        role="user",
        is_active=False  # Requires admin approval
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Create Business (Bank)
    bank = Bank(
        owner_id=user.id,
        name=registration.business_name,
        slug=slug,
        website_url=registration.website_url,
        sitemap_url=registration.sitemap_url,
        theme_color=registration.theme_color,
        primary_llm_provider="gemini",
        primary_llm_model=registration.llm_model,
        primary_llm_api_key=registration.llm_api_key,
        is_active=False  # Inactive until approved
    )
    db.add(bank)
    db.commit()
    
    return user

@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Login endpoint"""
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is pending approval. Please contact administrator."
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "role": user.role, "user_id": user.id}, 
        expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=UserResponse)
async def read_users_me(current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Get current user info"""
    try:
        # Explicitly refresh to load new columns and relationships
        db.refresh(current_user)
        # Force load relationships to avoid Pydantic errors
        print(f"User: {current_user.email}, Role: {current_user.role_model}, Banks: {len(current_user.banks)}")
        return current_user
    except Exception as e:
        print(f"Error in /me: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/my-banks")
async def get_my_banks(current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Get banks owned by current user"""
    if current_user.role == "admin":
        # Admin sees all banks
        banks = db.query(Bank).all()
    else:
        # Regular user sees only their banks
        banks = db.query(Bank).filter(Bank.owner_id == current_user.id).all()
    
    return banks

# Admin-only endpoints

@router.post("/admin/create-user", response_model=UserResponse)
async def admin_create_user(
    user_data: UserCreate,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Admin creates a new user"""
    if db.query(User).filter(User.email == user_data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user = User(
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        role="user",
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@router.post("/admin/assign-bank/{user_id}/{bank_id}")
async def admin_assign_bank(
    user_id: int,
    bank_id: int,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Admin assigns a bank to a user"""
    user = db.query(User).filter(User.id == user_id).first()
    bank = db.query(Bank).filter(Bank.id == bank_id).first()
    
    if not user or not bank:
        raise HTTPException(status_code=404, detail="User or Bank not found")
    
    bank.owner_id = user.id
    db.commit()
    
    return {"message": f"Bank {bank.name} assigned to {user.email}"}

@router.post("/admin/approve-user/{user_id}")
async def admin_approve_user(
    user_id: int,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Admin approves a pending user"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.is_active = True
    
    # Also activate their banks
    for bank in user.banks:
        bank.is_active = True
    
    db.commit()
    
    return {"message": f"User {user.email} approved and activated"}

@router.get("/admin/pending-users")
async def get_pending_users(
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Get all pending user registrations"""
    users = db.query(User).filter(User.is_active == False).all()
    return users
