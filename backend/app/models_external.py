from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, JSON, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base

class APIAuthConfig(Base):
    __tablename__ = "api_auth_configs"

    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, index=True) # Linked to Bank
    name = Column(String(255))
    type = Column(String(50)) # basic, bearer, api_key, none
    credentials = Column(JSON) # Encrypted or plain text for now: {username, password} etc.
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    endpoints = relationship("APIEndpoint", back_populates="auth_config")

class APIEndpoint(Base):
    __tablename__ = "api_endpoints"

    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, index=True)
    name = Column(String(255))
    description = Column(Text, nullable=True)
    
    method = Column(String(10)) # GET, POST, PUT, DELETE
    url = Column(String(1000)) # https://api.example.com/data
    
    # Schema / Definitions
    headers = Column(JSON, default={}) # Default headers
    params = Column(JSON, default=[]) # List of query parameters: [{name, type, required}]
    body_template = Column(JSON, default={}) # JSON body structure
    path_variables = Column(JSON, default=[]) # Path vars like {id}: [{name, type}]

    # Authentication override or link
    auth_config_id = Column(Integer, ForeignKey("api_auth_configs.id"), nullable=True)
    auth_config = relationship("APIAuthConfig", back_populates="endpoints")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        return f"<APIEndpoint {self.method} {self.url}>"
