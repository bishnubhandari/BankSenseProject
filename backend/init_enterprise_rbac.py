from sqlalchemy.orm import Session
from app.database import SessionLocal, engine, Base
from app.models import Role, Permission, User, Bank, Branch, AuditLog
from sqlalchemy import text

def init_enterprise_rbac():
    db = SessionLocal()
    try:
        print("Creating new tables for Branch and AuditLog...")
        # Create all tables if they don't exist (Base.metadata.create_all is usually safer than raw SQL)
        # But we need to handle migrations. Since it's SQLite Dev, we can try robust create_all
        Base.metadata.create_all(bind=engine)
        
        # 1. Seed Permissions Catalog (AI Chatbot Focused)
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
        for codename, desc in permissions_catalog:
            # Check if exists
            perm = db.query(Permission).filter(Permission.codename == codename).first()
            if not perm:
                name = codename.replace(".", " ").title()
                if not db.query(Permission).filter(Permission.name == name).first():
                    perm = Permission(name=name, codename=codename, description=desc)
                    db.add(perm)
        db.commit()

        # 2. Seed Standard Roles (AI Context)
        # Helper to get perms
        def get_perms(codenames):
            return db.query(Permission).filter(Permission.codename.in_(codenames)).all()

        roles_def = [
            {
                "name": "Super Admin",
                "desc": "System Owner - Full Access",
                "is_system": True,
                "perms": ["*"] # All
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
                    "chat_logs.view" # To see what questions are being asked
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
            role = db.query(Role).filter(Role.name == r_def["name"]).first()
            if not role:
                role = Role(
                    name=r_def["name"], 
                    description=r_def["desc"], 
                    is_system=r_def["is_system"],
                    bank_id=None # Global standard roles
                )
                db.add(role)
                db.commit()
                db.refresh(role)
            
            # Assign Perms
            if r_def["perms"] == ["*"]:
                all_perms = db.query(Permission).all()
                role.permissions = all_perms
            else:
                perms = get_perms(r_def["perms"])
                # update permissions ensuring no dupes (SQLAlchemy relationship handles minimal diff usually)
                role.permissions = perms
            
            db.commit()

        print("Done.")

    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    init_enterprise_rbac()
