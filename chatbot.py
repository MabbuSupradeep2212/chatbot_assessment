import streamlit as st
import ollama
import pymongo
from datetime import datetime
import os
from dotenv import load_dotenv
from typing import List, Dict, Optional, Tuple
import logging
import base64
from PIL import Image
import io
import PyPDF2
import pandas as pd
import pytesseract
from pdf2image import convert_from_path
import tempfile
from doctr.io import DocumentFile
from doctr.models import ocr_predictor
import torch
import docx
import json
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATA_DIR = Path("chat_data")
DATA_DIR.mkdir(exist_ok=True)


try:
    
    connection_string = "mongodb+srv://supradeepreddy:atlas%4012345@cluster0.r5zvdu8.mongodb.net/"
    mongo_client = pymongo.MongoClient(
        connection_string,
        serverSelectionTimeoutMS=5000,
        connectTimeoutMS=5000,
        socketTimeoutMS=20000
    )
    
    mongo_client.admin.command('ping')
    db = mongo_client['chatbot']
    chats_collection = db['chat_history']
    logger.info("Successfully connected to MongoDB")
    USE_MONGODB = True
except Exception as e:
    logger.warning(f"Failed to connect to MongoDB: {str(e)}")
    logger.info("Falling back to local file storage")
    USE_MONGODB = False


MODEL_NAME = "llama3.2-vision:latest"


device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
ocr_model = ocr_predictor(pretrained=True).to(device)

def extract_text_from_pdf(pdf_file) -> str:
    """Extract text from PDF using multiple methods"""
    try:
        text_content = []
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_pdf:
            temp_pdf.write(pdf_file.read())
            temp_pdf_path = temp_pdf.name

        
        try:
            pdf_reader = PyPDF2.PdfReader(temp_pdf_path)
            for page in pdf_reader.pages:
                text_content.append(page.extract_text())
        except Exception as e:
            logger.warning(f"Standard PDF extraction failed: {e}")

        
        if not any(text_content):
            logger.info("No text found in PDF, trying OCR...")
            
            try:
                doc = DocumentFile.from_pdf(temp_pdf_path)
                result = ocr_model(doc)
                for page in result.pages:
                    text_content.append(page.render())
            except Exception as e:
                logger.warning(f"doctr OCR failed: {e}")
                
                try:
                    images = convert_from_path(temp_pdf_path)
                    for image in images:
                        text = pytesseract.image_to_string(image)
                        text_content.append(text)
                except Exception as e:
                    logger.warning(f"Tesseract OCR failed: {e}")

        os.unlink(temp_pdf_path)
        return "\n".join(text for text in text_content if text.strip())
    
    except Exception as e:
        logger.error(f"PDF processing failed: {e}")
        return ""

def extract_text_from_excel(excel_file) -> str:
    """Extract text content from Excel file"""
    try:
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as temp_excel:
            temp_excel.write(excel_file.getvalue())
            temp_excel_path = temp_excel.name

        
        text_content = []
        text_content.append("Excel File Content:")
        
        
        xlsx = pd.ExcelFile(temp_excel_path)
        for sheet_name in xlsx.sheet_names:
            df = pd.read_excel(xlsx, sheet_name=sheet_name)
            if not df.empty:
                text_content.append(f"\n## Sheet: {sheet_name}")
                
                # Get column headers
                headers = df.columns.tolist()
                text_content.append("### Headers:")
                text_content.append(", ".join(str(h) for h in headers))
                
                # Get data rows
                text_content.append("\n### Data:")
                for idx, row in df.iterrows():
                    # Format each row as "Column: Value" pairs
                    row_content = []
                    for col in headers:
                        value = row[col]
                        if pd.notna(value):  # Only include non-null values
                            row_content.append(f"{col}: {value}")
                    if row_content:
                        text_content.append(" | ".join(row_content))

        os.unlink(temp_excel_path)
        
        final_text = "\n".join(text_content)
        
        logger.info(f"Extracted Excel content length: {len(final_text)} characters")
        logger.info("First 500 characters of content: " + final_text[:500])
        
        return final_text

    except Exception as e:
        logger.error(f"Excel processing failed: {str(e)}")
        return ""

def extract_text_from_docx(docx_file) -> str:
    """Extract text from Word document"""
    try:
        # Create a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.docx') as temp_docx:
            temp_docx.write(docx_file.getvalue())  # Use getvalue() instead of read()
            temp_docx_path = temp_docx.name

        # Read Word document
        doc = docx.Document(temp_docx_path)
        text_content = []

        # Extract text from paragraphs
        for para in doc.paragraphs:
            if para.text.strip():
                text_content.append(para.text)

        # Extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    text_content.append(row_text)

        os.unlink(temp_docx_path)
        return "\n".join(text_content)

    except Exception as e:
        logger.error(f"Word document processing failed: {e}")
        return ""

def process_uploaded_file(uploaded_file) -> Tuple[Optional[str], Optional[str]]:
    """Process uploaded file and return extracted text and image data"""
    try:
        if uploaded_file is None:
            return None, None

        # Get file extension
        file_extension = uploaded_file.name.lower().split('.')[-1] if '.' in uploaded_file.name else ''
        file_type = uploaded_file.type
        logger.info(f"Processing file: {uploaded_file.name}, type: {file_type}, extension: {file_extension}")
        
        image_data = None
        text_content = None

        # Handle files based on extension and type
        if file_extension in ['jpg', 'jpeg', 'png'] or file_type.startswith('image/'):
            image_data = encode_image_to_base64(uploaded_file)
            try:
                image = Image.open(uploaded_file)
                text_content = pytesseract.image_to_string(image)
            except Exception as e:
                logger.warning(f"Image OCR failed: {e}")

        elif file_extension == 'pdf' or file_type == 'application/pdf':
            text_content = extract_text_from_pdf(uploaded_file)

        elif file_extension in ['xlsx', 'xls'] or file_type in [
            'application/vnd.ms-excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'application/octet-stream'
        ]:
            try:
                # Reset file pointer
                uploaded_file.seek(0)
                text_content = extract_text_from_excel(uploaded_file)
                if not text_content:
                    logger.warning("No content extracted from Excel file")
                    return None, None
            except Exception as e:
                logger.error(f"Excel processing error: {e}")
                return None, None

        return text_content, image_data

    except Exception as e:
        logger.error(f"File processing failed: {e}")
        return None, None

def encode_image_to_base64(image_file) -> str:
    """Convert uploaded image to base64 string"""
    if image_file is None:
        return None
    try:
        bytes_data = image_file.getvalue()
        base64_str = base64.b64encode(bytes_data).decode('utf-8')
        return base64_str
    except Exception as e:
        logger.error(f"Error encoding image: {str(e)}")
        return None

def initialize_session_state():
    """Initialize Streamlit session state variables"""
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    if 'conversation_id' not in st.session_state:
        st.session_state.conversation_id = datetime.now().strftime("%Y%m%d_%H%M%S")

def save_chat_to_storage(role: str, content: str, image_data: str = None, file_text: str = None):
    """Save chat message to storage (MongoDB or local file)"""
    try:
        chat_document = {
            'conversation_id': st.session_state.conversation_id,
            'timestamp': datetime.utcnow().isoformat(),
            'role': role,
            'content': content,
            'image_data': image_data,
            'file_text': file_text
        }
        
        if USE_MONGODB:
            try:
                chats_collection.insert_one(chat_document)
            except Exception as e:
                logger.error(f"Failed to save to MongoDB: {str(e)}")
                # Fallback to local storage if MongoDB fails
                save_locally(chat_document)
        else:
            save_locally(chat_document)
            
    except Exception as e:
        logger.error(f"Failed to save chat: {str(e)}")

def save_locally(chat_document: Dict):
    """Save chat message to local JSON file"""
    try:
        conv_id = chat_document['conversation_id']
        file_path = DATA_DIR / f"chat_{conv_id}.json"
        
        # Load existing messages
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                messages = json.load(f)
        else:
            messages = []
        
        
        messages.append(chat_document)
        
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(messages, f, ensure_ascii=False, indent=2)
            
    except Exception as e:
        logger.error(f"Failed to save locally: {str(e)}")

def load_chat_history(conversation_id: str) -> List[Dict]:
    """Load chat history from storage"""
    try:
        if USE_MONGODB:
            try:
                chats = chats_collection.find(
                    {'conversation_id': conversation_id},
                    {'_id': 0, 'role': 1, 'content': 1, 'image_data': 1, 'file_text': 1}
                ).sort('timestamp', 1)
                return list(chats)
            except Exception as e:
                logger.error(f"Failed to load from MongoDB: {str(e)}")
                # Fallback to local storage
                return load_locally(conversation_id)
        else:
            return load_locally(conversation_id)
    except Exception as e:
        logger.error(f"Failed to load chat history: {str(e)}")
        return []

def load_locally(conversation_id: str) -> List[Dict]:
    """Load chat history from local JSON file"""
    try:
        file_path = DATA_DIR / f"chat_{conversation_id}.json"
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    except Exception as e:
        logger.error(f"Failed to load locally: {str(e)}")
        return []

def get_chatbot_response(user_input: str, image_data: str = None, file_text: str = None) -> str:
    """Get response from Ollama model"""
    try:
        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful and knowledgeable AI assistant with vision capabilities. "
                    "You can understand text, images, and documents including Excel spreadsheets. "
                    "When analyzing Excel data, focus on providing insights about the data structure and content. "
                    "Provide clear, accurate, and detailed responses. "
                    "If you're unsure about something, say so. "
                    "Use markdown formatting when appropriate to make responses more readable."
                )
            }
        ]
        
        
        for msg in st.session_state.chat_history[-5:]:
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        
        user_message = user_input
        if file_text:
            user_message += f"\n\nExtracted content from file:\n{file_text}\n\nPlease analyze this content and provide insights."
        
        # Add current user input with image if provided
        if image_data:
            formatted_message = f"[Image: Base64 encoded image]\n\nUser message: {user_message}"
            messages.append({
                "role": "user",
                "content": formatted_message,
                "images": [image_data]
            })
        else:
            messages.append({
                "role": "user",
                "content": user_message
            })
        
        # Get response from Ollama
        with st.spinner("Analyzing content..."):
            response = ollama.chat(
                model=MODEL_NAME,
                messages=messages,
                options={
                    "temperature": 0.3,
                    "max_tokens": 2048
                }
            )
            
            return response.get("message", {}).get("content", "I apologize, but I couldn't generate a response.")
        
    except Exception as e:
        logger.error(f"Error getting chatbot response: {str(e)}")
        return f"I apologize, but I encountered an error: {str(e)}"

def create_new_chat():
    """Create a new chat conversation"""
    st.session_state.conversation_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    st.session_state.chat_history = []

def main():
    st.set_page_config(
        page_title="Vision AI Chatbot",
        page_icon="🤖",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Initialize session state
    initialize_session_state()
    
    # Sidebar
    with st.sidebar:
        st.title("Chat Options")
        if st.button("New Chat", key="new_chat"):
            create_new_chat()
        
        # Show storage status
        st.divider()
        st.markdown("### Storage Status")
        if USE_MONGODB:
            st.success("✅ Using MongoDB")
        else:
            st.warning("⚠️ Using Local Storage")
            st.info("Chat history is stored in local files")
        
        st.divider()
        st.markdown("### About")
        st.markdown(
            """
            This is an AI chatbot powered by Ollama's Vision model.
            - Using llama3.2-vision:latest
            - Can understand images and documents
            - Supports PDF, Excel files
            - OCR capabilities for images and scanned documents
            - Stores chat history in MongoDB/Local storage
            - Provides markdown support
            """
        )
        
        st.divider()
        st.markdown("### Supported Files")
        st.markdown(
            """
            - Images (PNG, JPG, JPEG)
            - PDF documents
            - Excel files (XLS, XLSX)
            """
        )
    
    
    st.title("📄 Document AI Chatbot")
    
    # Display chat history
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            
            if message.get("image_data"):
                try:
                    image_bytes = base64.b64decode(message["image_data"])
                    image = Image.open(io.BytesIO(image_bytes))
                    st.image(image, caption="Uploaded Image")
                except Exception as e:
                    logger.error(f"Error displaying image: {str(e)}")
            
            st.markdown(message["content"])
    
    # File upload and chat input
    uploaded_file = st.file_uploader(
        "Upload a file (optional)",
        type=['png', 'jpg', 'jpeg', 'pdf', 'xlsx', 'xls']
    )
    
    # Chat input
    if user_input := st.chat_input("Type your message here..."):
        # Process uploaded file
        file_text = None
        image_data = None
        if uploaded_file:
            file_text, image_data = process_uploaded_file(uploaded_file)
            if image_data:
                with st.chat_message("user"):
                    st.image(uploaded_file, caption="Uploaded File")
            if file_text:
                with st.chat_message("user"):
                    with st.expander("View Extracted Text"):
                        st.text(file_text)
        

        with st.chat_message("user"):
            st.markdown(user_input)
        
        st.session_state.chat_history.append({
            "role": "user",
            "content": user_input,
            "image_data": image_data,
            "file_text": file_text
        })
        save_chat_to_storage("user", user_input, image_data, file_text)
        
        with st.chat_message("assistant"):
            response = get_chatbot_response(user_input, image_data, file_text)
            st.markdown(response)
            
        
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": response
            })
            save_chat_to_storage("assistant", response)

if __name__ == "__main__":
    main()
