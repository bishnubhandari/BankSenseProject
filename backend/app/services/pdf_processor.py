import pypdf
from typing import Optional, Dict
import os


class PDFProcessor:
    """Service for processing PDF files and extracting text"""
    
    def extract_text(self, pdf_path: str) -> Optional[str]:
        """Extract text from PDF using pypdf"""
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = pypdf.PdfReader(file)
                text = ""
                
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n\n"
                
                return text.strip()
        
        except Exception as e:
            print(f"Error extracting text with pypdf from {pdf_path}: {e}")
            return None
    
    def process_pdf(self, pdf_path: str) -> Optional[Dict]:
        """Process a PDF file and return structured data"""
        if not os.path.exists(pdf_path):
            print(f"PDF file not found: {pdf_path}")
            return None
        
        text = self.extract_text(pdf_path)
        
        if not text:
            return None
        
        # Get file metadata
        file_size = os.path.getsize(pdf_path)
        filename = os.path.basename(pdf_path)
        
        return {
            'filename': filename,
            'content': text,
            'file_size': file_size,
            'content_type': 'pdf'
        }


# Global PDF processor instance
pdf_processor = PDFProcessor()
