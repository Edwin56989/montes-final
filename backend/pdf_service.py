"""
PDF processing service - extract text from uploaded PDFs
"""
import fitz  # PyMuPDF
from typing import Tuple


class PDFService:
    """Service for extracting text from PDF files"""
    
    @staticmethod
    def extract_text(pdf_path: str) -> Tuple[str, int]:
        """
        Extract all text from a PDF file.
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Tuple of (extracted_text, page_count)
            
        Raises:
            Exception: If PDF cannot be read or processed
        """
        try:
            # Open PDF document
            doc = fitz.open(pdf_path)
            page_count = len(doc)
            
            # Extract text from all pages
            full_text = ""
            for page_num in range(page_count):
                page = doc[page_num]
                full_text += page.get_text()
                full_text += "\n\n"  # Separate pages
            
            doc.close()
            
            # Clean up text
            full_text = full_text.strip()
            
            if not full_text:
                raise ValueError("PDF appears to be empty or contains only images")
            
            return full_text, page_count
            
        except Exception as e:
            raise Exception(f"Error extracting text from PDF: {str(e)}")
    
    @staticmethod
    def validate_pdf(file_path: str) -> bool:
        """
        Validate that file is a valid PDF.
        
        Args:
            file_path: Path to the file
            
        Returns:
            True if valid PDF, False otherwise
        """
        try:
            doc = fitz.open(file_path)
            is_valid = doc.is_pdf
            doc.close()
            return is_valid
        except:
            return False
