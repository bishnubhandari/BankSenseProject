"""
Agentic AI APIs - Menu, Tools, and Configuration
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy.sql import func
from app.database import get_db
from app.models_agentic import MenuItem, AITool, BankTool, BankConfig
from app.services.menu_service import MenuService
from app.api.auth import get_admin_user, get_bank_owner
from app.models import User, Bank
from pydantic import BaseModel
from typing import Optional, List

router = APIRouter()


# Schemas
class BankConfigUpdate(BaseModel):
    welcome_message: Optional[str] = None
    disclaimer_message: Optional[str] = None
    bot_avatar_url: Optional[str] = None


class MenuItemCreate(BaseModel):
    title: str
    parent_id: Optional[int] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    tool_id: Optional[int] = None
    order_index: int = 0


class MenuItemUpdate(BaseModel):
    title: Optional[str] = None
    parent_id: Optional[int] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    tool_id: Optional[int] = None
    order_index: Optional[int] = None
    is_active: Optional[bool] = None


class BankToolUpdate(BaseModel):
    is_enabled: bool
    api_endpoint: Optional[str] = None
    api_method: Optional[str] = "POST"
    api_headers: Optional[str] = None
    parameter_mapping: Optional[str] = None
    response_mapping: Optional[str] = None
    # Advanced Security Config
    requires_verification: Optional[bool] = False
    verification_api: Optional[str] = None
    requires_otp: Optional[bool] = False
    otp_channel: Optional[str] = "mobile"
    otp_gen_api: Optional[str] = None
    otp_verify_api: Optional[str] = None

# ... (omitted code)
@router.get("/tools")
async def list_tools(db: Session = Depends(get_db)):
    """List all available AI tools (Global)"""
    tools = db.query(AITool).all()
    return tools
@router.get("/banks/{bank_id}/tools")
async def get_bank_tools(
    bank_id: int,
    db: Session = Depends(get_db),
    bank: dict = Depends(get_bank_owner)
):
    """Get bank's tool configuration"""
    # Get all tools
    all_tools = db.query(AITool).filter(AITool.is_active == True).all()
    
    # Get bank's tool config
    bank_tools = db.query(BankTool).filter(BankTool.bank_id == bank_id).all()
    bank_tool_map = {bt.tool_id: bt for bt in bank_tools}
    
    result = []
    for tool in all_tools:
        bank_tool = bank_tool_map.get(tool.id)
        result.append({
            "id": tool.id,
            "name": tool.name,
            "display_name": tool.display_name,
            "description": tool.description,
            "requires_account_number": tool.requires_account_number,
            # Current Config
            "is_enabled": bank_tool.is_enabled if bank_tool else False,
            "api_endpoint": bank_tool.api_endpoint if bank_tool else None,
            "api_method": bank_tool.api_method if bank_tool else "POST",
            "api_headers": bank_tool.api_headers if bank_tool else None,
            "parameter_mapping": bank_tool.parameter_mapping if bank_tool else None,
            "response_mapping": bank_tool.response_mapping if bank_tool else None,
            # Security Config
            "requires_verification": bank_tool.requires_verification if bank_tool else False,
            "verification_api": bank_tool.verification_api if bank_tool else None,
            "requires_otp": bank_tool.requires_otp if bank_tool else False,
            "otp_channel": bank_tool.otp_channel if bank_tool else "mobile",
            "otp_gen_api": bank_tool.otp_gen_api if bank_tool else None,
            "otp_verify_api": bank_tool.otp_verify_api if bank_tool else None
        })
    
    return result


@router.put("/banks/{bank_id}/tools/{tool_id}")
async def update_bank_tool(
    bank_id: int,
    tool_id: int,
    tool_update: BankToolUpdate,
    db: Session = Depends(get_db),
    bank: dict = Depends(get_bank_owner)
):
    """Update bank's tool configuration"""
    # Get or create bank tool
    bank_tool = db.query(BankTool).filter(
        BankTool.bank_id == bank_id,
        BankTool.tool_id == tool_id
    ).first()
    
    if not bank_tool:
        bank_tool = BankTool(bank_id=bank_id, tool_id=tool_id)
        db.add(bank_tool)
    
    bank_tool.is_enabled = tool_update.is_enabled
    # Update fields if provided (allowing unsetting if needed, but Optional defaults to None in schema so careful)
    # Actually, we should probably allow updating to None or empty string.
    # For simplicity, we just assign what's passed if it's not None.
    
    if tool_update.api_endpoint is not None: bank_tool.api_endpoint = tool_update.api_endpoint
    if tool_update.api_method is not None: bank_tool.api_method = tool_update.api_method
    if tool_update.api_headers is not None: bank_tool.api_headers = tool_update.api_headers
    if tool_update.parameter_mapping is not None: bank_tool.parameter_mapping = tool_update.parameter_mapping
    if tool_update.response_mapping is not None: bank_tool.response_mapping = tool_update.response_mapping
    
    # Security Fields
    if tool_update.requires_verification is not None: bank_tool.requires_verification = tool_update.requires_verification
    if tool_update.verification_api is not None: bank_tool.verification_api = tool_update.verification_api
    if tool_update.requires_otp is not None: bank_tool.requires_otp = tool_update.requires_otp
    if tool_update.otp_channel is not None: bank_tool.otp_channel = tool_update.otp_channel
    if tool_update.otp_gen_api is not None: bank_tool.otp_gen_api = tool_update.otp_gen_api
    if tool_update.otp_verify_api is not None: bank_tool.otp_verify_api = tool_update.otp_verify_api
    
    db.commit()
    
    return {"message": "Tool configuration updated successfully"}


@router.get("/banks/{bank_id}/config")
async def get_bank_config(
    bank_id: int,
    db: Session = Depends(get_db),
    bank: dict = Depends(get_bank_owner)
):
    """Get bank chatbot configuration"""
    config = db.query(BankConfig).filter(BankConfig.bank_id == bank_id).first()
    if not config:
        config = BankConfig(bank_id=bank_id)
        db.add(config)
        db.commit()
        db.refresh(config)
    
    # Get bank for avatar
    bank_obj = db.query(Bank).filter(Bank.id == bank_id).first()
    
    return {
        "welcome_message": config.welcome_message,
        "disclaimer_message": config.disclaimer_message,
        "bot_avatar_url": bank_obj.bot_avatar_url if bank_obj else None
    }


@router.put("/banks/{bank_id}/config")
async def update_bank_config(
    bank_id: int,
    config_update: BankConfigUpdate,
    db: Session = Depends(get_db),
    bank: dict = Depends(get_bank_owner)
):
    """Update bank chatbot configuration"""
    config = db.query(BankConfig).filter(BankConfig.bank_id == bank_id).first()
    if not config:
        config = BankConfig(bank_id=bank_id)
        db.add(config)
    
    if config_update.welcome_message is not None:
        config.welcome_message = config_update.welcome_message
    if config_update.disclaimer_message is not None:
        config.disclaimer_message = config_update.disclaimer_message
        
    config.updated_at = func.now()
    
    # Update avatar on Bank model
    if config_update.bot_avatar_url is not None:
         bank_obj = db.query(Bank).filter(Bank.id == bank_id).first()
         if bank_obj:
             bank_obj.bot_avatar_url = config_update.bot_avatar_url
    
    db.commit()
    
    return {"message": "Configuration updated successfully"}
    return {"message": "Configuration updated successfully"}


@router.post("/banks/{bank_id}/upload-avatar")
async def upload_bank_avatar(
    bank_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    bank: dict = Depends(get_bank_owner)
):
    """Upload a bot avatar for a bank"""
    from fastapi import UploadFile, File
    import os
    import shutil
    from app.config import settings
    
    db_bank = db.query(Bank).filter(Bank.id == bank_id).first()
    if not db_bank:
            raise HTTPException(
                status_code=404,
                detail=f"Bank with id {bank_id} not found"
            )
    
    # Validate file type
    allowed_types = ["image/png", "image/jpeg", "image/jpg", "image/svg+xml", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Only PNG, JPG, JPEG, SVG, and WEBP files are allowed"
        )
    
    # Create avatars directory
    avatars_dir = os.path.join(settings.UPLOAD_DIR, "avatars")
    os.makedirs(avatars_dir, exist_ok=True)
    
    # Generate filename
    file_extension = file.filename.split(".")[-1]
    filename = f"{db_bank.slug}_avatar.{file_extension}"
    file_path = os.path.join(avatars_dir, filename)
    
    # Save file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Update bank avatar URL
    avatar_url = f"{settings.BACKEND_URL}/uploads/avatars/{filename}"
    db_bank.bot_avatar_url = avatar_url
    db_bank.updated_at = func.now()
    db.commit()
    
    return {"avatar_url": avatar_url, "message": "Avatar uploaded successfully"}


# Menu APIs

@router.get("/banks/{bank_id}/menu")
async def get_bank_menu(
    bank_id: int,
    db: Session = Depends(get_db),
    bank: dict = Depends(get_bank_owner)
):
    """Get bank's menu structure"""
    menu_service = MenuService(db)
    return menu_service.get_bank_menu(bank_id)


@router.post("/banks/{bank_id}/menu")
async def create_menu_item(
    bank_id: int,
    item: MenuItemCreate,
    db: Session = Depends(get_db),
    bank: dict = Depends(get_bank_owner)
):
    """Create a new menu item"""
    menu_service = MenuService(db)
    return menu_service.create_menu_item(
        bank_id=bank_id,
        title=item.title,
        parent_id=item.parent_id,
        description=item.description,
        icon=item.icon,
        tool_id=item.tool_id,
        order_index=item.order_index
    )


@router.put("/banks/{bank_id}/menu/{menu_id}")
async def update_menu_item(
    bank_id: int,
    menu_id: int,
    item_update: MenuItemUpdate,
    db: Session = Depends(get_db),
    bank: dict = Depends(get_bank_owner)
):
    """Update a menu item"""
    menu_service = MenuService(db)
    
    # Verify menu item belongs to bank
    menu_item = db.query(MenuItem).filter(MenuItem.id == menu_id, MenuItem.bank_id == bank_id).first()
    if not menu_item:
        raise HTTPException(status_code=404, detail="Menu item not found")
    
    update_data = item_update.model_dump(exclude_unset=True)
    return menu_service.update_menu_item(menu_id, **update_data)


@router.delete("/banks/{bank_id}/menu/{menu_id}")
async def delete_menu_item(
    bank_id: int,
    menu_id: int,
    db: Session = Depends(get_db),
    bank: dict = Depends(get_bank_owner)
):
    """Delete a menu item"""
    menu_service = MenuService(db)
    
    # Verify menu item belongs to bank
    menu_item = db.query(MenuItem).filter(MenuItem.id == menu_id, MenuItem.bank_id == bank_id).first()
    if not menu_item:
        raise HTTPException(status_code=404, detail="Menu item not found")
        
    if menu_service.delete_menu_item(menu_id):
        return {"message": "Menu item deleted successfully"}
    else:
        raise HTTPException(status_code=400, detail="Failed to delete menu item")
