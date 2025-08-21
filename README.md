# AI Document Analysis Chatbot

A powerful chatbot implementation using Streamlit for the frontend, Ollama's Vision model for AI processing, and MongoDB/local storage for chat history. The chatbot can analyze images, PDFs, and Excel files with advanced OCR capabilities.

## Features

### Document Processing
- PDF text extraction with OCR fallback
- Excel spreadsheet analysis with insights
- Image analysis and OCR
- Automatic content formatting

### AI Capabilities
- Powered by llama3.2-vision:latest model
- Image understanding and analysis
- Structured data analysis
- Context-aware responses
- Markdown formatting support

### Storage Options
- MongoDB integration for chat history
- Local file fallback storage
- Automatic failover handling
- Session management

### User Interface
- Clean and intuitive chat interface
- Real-time file processing
- Content preview support
- File upload capabilities
- Responsive design

## Supported File Types

### Images
- PNG files
- JPG/JPEG files
- Automatic OCR for text in images

### Documents
- PDF files with text extraction
- PDF OCR for scanned documents
- Excel files (XLS/XLSX) with data analysis

## Prerequisites

- Python 3.8 or higher
- MongoDB Atlas account (optional)
- Ollama installed locally
- pip (Python package manager)

## Installation

1. Clone the repository:
```bash
git clone <your-repo-url>
cd Chatbot_assessment
```

2. Install the required dependencies:
```bash
pip install -r requirements.txt
```

3. Create a `.env` file in the project root (optional for MongoDB):
```env
MONGO_URI=your_mongodb_connection_string
```

## Running the Application

1. Start the Streamlit application:
```bash
streamlit run chatbot.py
```

2. Open your browser and navigate to the URL shown in the terminal (typically http://localhost:8501)

## Usage Guide

### Chat Interface
1. Type your message in the chat input
2. Upload files using the file uploader
3. View responses with markdown formatting
4. Start new conversations as needed

### File Analysis
1. **Images**:
   - Upload PNG or JPG files
   - Get text extraction from images
   - Receive visual analysis

2. **PDFs**:
   - Upload PDF documents
   - Get text content extracted
   - OCR for scanned documents

3. **Excel Files**:
   - Upload XLS/XLSX files
   - Get structured data analysis
   - Receive insights about content
   - View formatted data presentation

### Storage
- Automatically saves to MongoDB if connected
- Falls back to local storage if MongoDB unavailable
- Maintains chat history across sessions
- Handles connection issues gracefully

## Project Structure

- `chatbot.py`: Main application file containing:
  - Streamlit UI implementation
  - File processing logic
  - MongoDB/local storage handling
  - Ollama integration
- `requirements.txt`: Python dependencies
- `README.md`: Documentation
- `chat_data/`: Local storage directory (created automatically)

## Error Handling

The application includes comprehensive error handling for:
- File processing issues
- MongoDB connection problems
- OCR processing errors
- Invalid file types
- Content extraction failures
- Storage failures

## Best Practices

### File Uploads
- Use clear, well-scanned documents
- Ensure Excel files are properly formatted
- Keep file sizes reasonable
- Check supported file types

### Data Analysis
- Be specific in questions about data
- Allow processing time for large files
- Check extracted content previews
- Use context-specific queries

## Contributing

Feel free to submit issues, fork the repository, and create pull requests for any improvements.

## License

This project is licensed under the MIT License - see the LICENSE file for details. 