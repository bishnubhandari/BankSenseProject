from sqlalchemy.orm import Session
from app.database import SessionLocal, engine, Base
from app.models import Role, Permission, User, Bank, Branch, AuditLog, role_permissions
from app.auth_security import get_password_hash
from sqlalchemy import text

def reset_and_seed_system():
    db = SessionLocal()
    try:
        print("WARNING: This will delete ALL users and roles. Proceeding...")
        
        # 1. Clean Slate - Delete Data
        # Delete using ORM to handle cascades if possible, or raw SQL for speed/certainty
        print("Deleting existing data...")
        db.query(User).delete()
        db.execute(role_permissions.delete()) # Association table
        db.query(Role).delete()
        db.query(Permission).delete()
        # db.query(Branch).delete() # Optional
        db.commit()
        print("Data cleared.")

        # 2. Seed Permissions Catalog (AI Chatbot Focused)
        permissions_catalog = [
            # User & Role Management
            ("users.view", "View user list and details"),
            ("users.create", "Create new users"),
            ("users.update", "Edit user profiles"),
            ("users.delete", "Delete users"),
            ("roles.view", "View available roles"),
            ("roles.manage", "Create/Edit roles"),
            
            # Chatbot Configuration
            ("bot.config", "Configure Bot Persona, Welcome Message, etc."),
            ("bot.avatar", "Update Bot Avatar"),
            
            # Knowledge Base (RAG)
            ("kb.view", "View knowledge base documents"),
            ("kb.upload", "Upload documents (PDF/Text)"),
            ("kb.scrape", "Manage web scraping jobs"),
            ("kb.delete", "Remove content from knowledge base"),
            
            # Analytics & Logs
            ("analytics.view", "View dashboard analytics (tokens, cost)"),
            ("chat_logs.view", "View detailed chat history"),
            
            # Tools & Integrations
            ("tools.manage", "Enable/Disable AI Tools (APIs)"),
            ("integrations.manage", "Manage API Keys and External Services"),
            
            # System (Super Admin)
            ("system.banks.manage", "Create and Manage Banks"),
        ]

        print("Seeding Permissions...")
        perm_objects = []
        for codename, desc in permissions_catalog:
            name = codename.replace(".", " ").title()
            perm = Permission(name=name, codename=codename, description=desc)
            db.add(perm)
            perm_objects.append(perm)
        db.commit()
        
        # Re-fetch for IDs
        all_perms = db.query(Permission).all()
        perm_map = {p.codename: p for p in all_perms}

        # 3. Seed Standard Roles
        roles_def = [
            {
                "name": "Super Admin",
                "desc": "System Owner - Full Access",
                "is_system": True,
                "perms": ["*"] 
            },
            {
                "name": "Bank Admin",
                "desc": "Bank AI Administrator",
                "is_system": True,
                "perms": [
                    "users.view", "users.create", "users.update", "users.delete",
                    "roles.view", "roles.manage",
                    "bot.config", "bot.avatar",
                    "kb.view", "kb.upload", "kb.scrape", "kb.delete",
                    "analytics.view", "chat_logs.view",
                    "tools.manage"
                ]
            },
            {
                "name": "Content Manager",
                "desc": "Knowledge Base Specialist",
                "is_system": False,
                "perms": [
                    "kb.view", "kb.upload", "kb.scrape", "kb.delete",
                    "chat_logs.view" 
                ]
            },
            {
                "name": "Analyst",
                "desc": "Reporting & Analytics",
                "is_system": False,
                "perms": [
                    "analytics.view", "chat_logs.view"
                ]
            }
        ]
        
        print("Seeding Roles...")
        for r_def in roles_def:
            role = Role(
                name=r_def["name"], 
                description=r_def["desc"], 
                is_system=r_def["is_system"],
                bank_id=None # Global
            )
            db.add(role)
            db.flush() # get ID
            
            # Assign Perms
            if r_def["perms"] == ["*"]:
                role.permissions = all_perms
            else:
                role.permissions = [perm_map[code] for code in r_def["perms"] if code in perm_map]
            
            db.commit()

        # 4. Create Super Admin User
        print("Creating Super Admin User...")
        super_role = db.query(Role).filter(Role.name == "Super Admin").first()
        
        admin_user = User(
            email="admin@banksense.com",
            hashed_password=get_password_hash("admin123"),
            full_name="System Administrator",
            is_active=True,
            is_deleted=False,
            role_id=super_role.id,
            role="admin", # Legacy compat
            bank_id=None
        )
        db.add(admin_user)
        db.commit()
        
        print(f"Success! Created admin@banksense.com with Role: {super_role.name}")

    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    reset_and_seed_system()
