from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Bank, ScrapedContent
from app.services.pdf_processor import pdf_processor
from app.services.rag_service import rag_service
from app.config import settings
import os
import shutil
import uuid

router = APIRouter()

@router.post("/banks/{bank_id}/upload")
async def upload_document(
    bank_id: int, 
    file: UploadFile = File(...), 
    db: Session = Depends(get_db)
):
    """Upload a document (PDF) for a bank and index it for RAG"""
    
    # Check if bank exists
    bank = db.query(Bank).filter(Bank.id == bank_id).first()
    if not bank:
        raise HTTPException(status_code=404, detail="Bank not found")
    
    # Create upload directory
    upload_dir = os.path.join(settings.UPLOAD_DIR, "documents", str(bank_id))
    os.makedirs(upload_dir, exist_ok=True)
    
    # Generate safe filename
    safe_filename = file.filename.replace(" ", "_").lower()
    file_path = os.path.join(upload_dir, safe_filename)
    
    # Save file
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not save file: {str(e)}")
        
    # Process file based on extension
    content_text = ""
    file_type = "unknown"
    
    if safe_filename.endswith(".pdf"):
        file_type = "uploaded_pdf"
        content_text = pdf_processor.extract_text(file_path)
    else:
        # TODO: Add DOCX support
        raise HTTPException(status_code=400, detail="Only PDF files are currently supported")
        
    if not content_text:
        raise HTTPException(status_code=400, detail="Could not extract text from file")
        
    # Save to database
    document = ScrapedContent(
        bank_id=bank_id,
        url=f"upload://{safe_filename}",
        content_type=file_type,
        title=safe_filename,
        raw_content=content_text,
        processed_content=content_text,
        meta_data={
            "filename": safe_filename,
            "original_filename": file.filename,
            "file_size": os.path.getsize(file_path),
            "source": "manual_upload"
        }
    )
    
    db.add(document)
    db.commit()
    db.refresh(document)
    
    # Add to Vector Store (RAG)
    collection_name = f"bank_{bank.slug}"
    
    rag_service.add_documents(
        collection_name=collection_name,
        documents=[
            {
                'content': content_text,
                'metadata': {
                    'url': f"upload://{safe_filename}",
                    'title': safe_filename,
                    'bank_slug': bank.slug,
                    'bank_name': bank.name,
                    'content_type': file_type,
                    'doc_id': str(document.id)
                },
                'id': str(document.id)
            }
        ]
    )
    
    # Add to master collection
    rag_service.add_documents(
        collection_name="all_banks",
        documents=[
            {
                'content': content_text,
                'metadata': {
                    'url': f"upload://{safe_filename}",
                    'title': safe_filename,
                    'bank_slug': bank.slug,
                    'bank_name': bank.name,
                    'content_type': file_type,
                    'doc_id': str(document.id)
                },
                'id': f"{bank.slug}_{document.id}"
            }
        ]
    )
    
    return {
        "id": document.id,
        "filename": safe_filename,
        "message": "Document uploaded and indexed successfully"
    }

@router.get("/banks/{bank_id}/documents")
async def get_documents(bank_id: int, db: Session = Depends(get_db)):
    """List manually uploaded documents for a bank"""
    documents = db.query(ScrapedContent).filter(
        ScrapedContent.bank_id == bank_id,
        ScrapedContent.content_type.like("uploaded_%")
    ).order_by(ScrapedContent.scraped_at.desc()).all()
    
    return documents
