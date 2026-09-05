import PyPDF2
import io
from typing import List, Dict, Any


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF file bytes."""
    try:
        pdf_file = io.BytesIO(file_bytes)
        pdf_reader = PyPDF2.PdfReader(pdf_file)
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        return text.strip()
    except Exception as e:
        raise Exception(f"Error extracting text from PDF: {str(e)}")


def extract_text_from_txt(file_bytes: bytes) -> str:
    """Extract text from text file bytes."""
    try:
        return file_bytes.decode('utf-8').strip()
    except UnicodeDecodeError:
        try:
            return file_bytes.decode('latin-1').strip()
        except Exception as e:
            raise Exception(f"Error decoding text file: {str(e)}")


def process_uploaded_file(uploaded_file) -> Dict[str, Any]:
    """Process uploaded file and return extracted text and metadata."""
    file_bytes = uploaded_file.read()
    file_name = uploaded_file.name
    file_type = uploaded_file.type
    
    result = {
        "file_name": file_name,
        "file_type": file_type,
        "file_size": len(file_bytes),
        "content": "",
        "success": False,
        "error": None
    }
    
    try:
        if file_type == "application/pdf" or file_name.lower().endswith('.pdf'):
            result["content"] = extract_text_from_pdf(file_bytes)
            result["success"] = True
        elif file_type == "text/plain" or file_name.lower().endswith('.txt'):
            result["content"] = extract_text_from_txt(file_bytes)
            result["success"] = True
        else:
            result["error"] = f"Unsupported file type: {file_type}"
    except Exception as e:
        result["error"] = str(e)
    
    return result


def get_document_summary(documents: List[Dict[str, Any]]) -> str:
    """Create a summary of all uploaded documents for context."""
    if not documents:
        return "No documents uploaded."
    
    summary = "Uploaded Documents:\n\n"
    for i, doc in enumerate(documents, 1):
        if doc["success"]:
            preview = doc["content"][:500] + "..." if len(doc["content"]) > 500 else doc["content"]
            summary += f"Document {i}: {doc['file_name']}\n"
            summary += f"Type: {doc['file_type']}\n"
            summary += f"Size: {doc['file_size']} bytes\n"
            summary += f"Content Preview:\n{preview}\n\n"
        else:
            summary += f"Document {i}: {doc['file_name']} - ERROR: {doc['error']}\n\n"
    
    return summary