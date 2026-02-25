from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from app.database import get_db
from sqlalchemy import or_, cast, String, Text
from app.models import User, Role, Permission, Bank, ChatSession, ChatLog
from app.schemas import (
    UserResponse, UserCreate, UserUpdate, 
    RoleResponse, RoleCreate, RoleUpdate, 
    PermissionResponse,
    AdminChatSessionResponse, AdminChatLogResponse
)
from app.api.auth import get_admin_user
from app.auth_security import get_password_hash

router = APIRouter()

# --- User Management ---

@router.get("/users", response_model=List[UserResponse])
async def get_all_users(
    show_deleted: bool = False,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    """List all users (Superadmin only)"""
    # Filter out soft-deleted users
    query = db.query(User)
    if not show_deleted:
        query = query.filter(User.is_deleted == False)
        
    users = query.all()
    # Ensure role is populated for legacy support if needed, but relationships logic handles role_details
    return users

@router.post("/users", response_model=UserResponse)
async def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    """Create a new user"""
    if db.query(User).filter(User.email == user_data.email).first():
        # Maybe check if it was deleted? Ideally email should be unique among active users.
        # But for now let's just complain.
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Default role
    role_id = user_data.role_id
    if not role_id:
        # Assign Bank Admin role by default for new creations via this UI? Or make it mandatory?
        # Let's find "Bank Admin" role ID
        bank_admin_role = db.query(Role).filter(Role.name == "Bank Admin").first()
        if bank_admin_role:
            role_id = bank_admin_role.id
    
    new_user = User(
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        role="user", # Legacy compat
        role_id=role_id,
        bank_id=user_data.bank_id, # Assign Tenant
        is_active=True,
        is_deleted=False
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # Assign Requesting Bank Owner if needed (Legacy)
    if user_data.bank_id:
        bank = db.query(Bank).filter(Bank.id == user_data.bank_id).first()
        if bank and not bank.owner_id: # Only if not owned? Or overwrite? 
            pass # We rely on user.bank_id now. Keeping owner_id for legacy if needed.

    return new_user

@router.put("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    user_update: UserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    """Update user"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    if user_update.email is not None:
        user.email = user_update.email
    if user_update.password is not None and user_update.password != "":
        user.hashed_password = get_password_hash(user_update.password)
    if user_update.is_active is not None:
        user.is_active = user_update.is_active
    if user_update.role_id is not None:
        user.role_id = user_update.role_id
        role_obj = db.query(Role).filter(Role.id == user_update.role_id).first()
        if role_obj:
            user.role = "admin" if role_obj.name == "Super Admin" else "user"

    # Handle Bank Assignment
    if user_update.bank_id is not None:
        user.bank_id = user_update.bank_id # Update Tenant Link
        if user_update.bank_id > 0:
             bank = db.query(Bank).filter(Bank.id == user_update.bank_id).first()
             # Optional: Update owner_id logic if specific to that field
             if bank:
                 print(f"Assigned bank {bank.name} to user {user.id}")
    
    db.commit()
    db.refresh(user)
    
    # Refresh to get updated role_details and banks
    # Force reload of relationships
    db.expire(user)
    return user

@router.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    """Soft Delete User"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Prevent deleting self
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
    
    # Soft Delete
    user.is_deleted = True
    user.is_active = False # Also deactivate
    db.commit()
    return {"message": "User deleted successfully"}

@router.post("/users/{user_id}/restore")
async def restore_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    """Restore Soft Deleted User"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    user.is_deleted = False
    # User remains inactive until explicitly activated? Or restore previous state?
    # For safety, let's keep them inactive and admin can activate.
    user.is_active = True 
    db.commit()
    return {"message": "User restored successfully"}

# --- Role Management ---

@router.get("/roles", response_model=List[RoleResponse])
async def get_all_roles(
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    """List all roles"""
    roles = db.query(Role).all()
    return roles

@router.post("/roles", response_model=RoleResponse)
async def create_role(
    role_data: RoleCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    """Create a new role"""
    if db.query(Role).filter(Role.name == role_data.name).first():
        raise HTTPException(status_code=400, detail="Role already exists")
    
    new_role = Role(name=role_data.name, description=role_data.description)
    db.add(new_role)
    db.commit()
    db.refresh(new_role)
    return new_role

@router.put("/roles/{role_id}", response_model=RoleResponse)
async def update_role(
    role_id: int,
    role_update: RoleUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    """Update role and permissions"""
    role = db.query(Role).filter(Role.id == role_id).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    
    # Update Allowed fields
    if role_update.name is not None:
        role.name = role_update.name
    if role_update.description is not None:
        role.description = role_update.description
    
    # Update Permissions (Association)
    if role_update.permission_ids is not None:
        # Clear existing
        role.permissions = []
        # Add new
        for perm_id in role_update.permission_ids:
            perm = db.query(Permission).filter(Permission.id == perm_id).first()
            if perm:
                role.permissions.append(perm)
    
    db.commit()
    db.refresh(role)
    return role

@router.delete("/roles/{role_id}")
async def delete_role(
    role_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    """Delete Role"""
    role = db.query(Role).filter(Role.id == role_id).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    
    # Prevent deleting critical roles
    if role.name in ["Super Admin", "Bank Admin"]:
        raise HTTPException(status_code=400, detail="Cannot delete system roles")
    
    db.delete(role)
    db.commit()
    return {"message": "Role deleted successfully"}


@router.get("/permissions", response_model=List[PermissionResponse])
async def get_all_permissions(
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    """List all available permissions"""
    perms = db.query(Permission).all()
    return perms


# --- Chat Audit Management ---

@router.get("/chat/sessions", response_model=List[AdminChatSessionResponse])
async def get_chat_sessions(
    search: Optional[str] = None,
    time_filter: Optional[str] = None,  # today, week, month
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    """List chat sessions with filtering and pagination"""
    query = db.query(ChatSession)
    
    # 1. Multi-Tenant Scope
    if hasattr(admin, 'bank_id') and admin.bank_id:
         query = query.filter(ChatSession.bank_id == admin.bank_id)

    # 2. Search (ID or Content)
    if search:
        search_term = f"%{search}%"
        # Search ID or JSON content (casted to string)
        query = query.filter(
            or_(
                ChatSession.conversation_id.ilike(search_term),
                cast(ChatSession.messages, Text).ilike(search_term)
            )
        )
    
    # 3. Date Filter
    now = datetime.utcnow()
    if time_filter == "today":
        start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
        query = query.filter(ChatSession.updated_at >= start_date)
    elif time_filter == "week":
        start_date = now - timedelta(days=7)
        query = query.filter(ChatSession.updated_at >= start_date)
    elif time_filter == "month":
        start_date = now - timedelta(days=30)
        query = query.filter(ChatSession.updated_at >= start_date)

    # 4. Sorting & Pagination
    sessions = query.order_by(ChatSession.updated_at.desc())\
                    .offset(offset)\
                    .limit(limit)\
                    .all()
    
    return sessions

@router.get("/chat/sessions/{session_id}/logs", response_model=List[AdminChatLogResponse])
async def get_session_logs(
    session_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user)
):
    """Get audit logs for a specific session"""
    # Verify session exists and belongs to admin's bank
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    if hasattr(admin, 'bank_id') and admin.bank_id and session.bank_id != admin.bank_id:
        raise HTTPException(status_code=403, detail="Unauthorized access to this session")
        
    logs = db.query(ChatLog).filter(ChatLog.session_id == session_id)\
             .order_by(ChatLog.created_at.asc()).all()
    return logs
