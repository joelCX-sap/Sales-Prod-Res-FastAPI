# 🏭 Eaton Data Analysis FastAPI

This FastAPI module provides a REST interface for uploading SAP data Excel files (sales, production, and reservations) and performing AI-powered analysis.

## 🚀 Features

- **Excel file upload**: Supports sales (VBAP), production (AFKO), and reservations (RESB) files
- **AI chat**: General queries about loaded data
- **Material analysis**: Specific analysis of individual materials
- **Complete REST API**: Endpoints for all operations
- **Automatic documentation**: Integrated Swagger UI
- **Demo client**: Web interface to test functionality

## 📋 Prerequisites

- Python 3.7+
- GenAI Hub access (configured in `.env`)
- Excel files with SAP data

## 🛠️ Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure environment variables in `.env`:
```env
# Your GenAI Hub configuration here
```

## 🚀 Quick Start

### Method 1: Startup script (Recommended)
```bash
python start_api.py
```

### Method 2: Direct start
```bash
python fastapi_app.py
```

### Method 3: With uvicorn
```bash
uvicorn fastapi_app:app --host 0.0.0.0 --port 8000 --reload
```

## 📡 API Endpoints

### Information and Status
- `GET /` - Basic API information
- `GET /health` - API status and GenAI Hub connection
- `GET /data-summary` - Summary of loaded data

### File Upload
- `POST /upload/sales` - Upload sales Excel file (VBAP)
- `POST /upload/production` - Upload production Excel file (AFKO)
- `POST /upload/reservations` - Upload reservations Excel file (RESB)

### AI Analysis
- `POST /chat` - General chat with AI about the data
- `POST /analyze/material` - Specific analysis of a material

### Data Management
- `GET /data/sales` - Get loaded sales data
- `GET /data/production` - Get loaded production data
- `GET /data/reservations` - Get loaded reservations data
- `DELETE /data/clear` - Clear all loaded data

## 🌐 User Interfaces

### 1. Automatic Documentation (Swagger)
- URL: `http://localhost:8000/docs`
- Allows testing all endpoints directly
- Automatic interactive documentation

### 2. HTML Demo Client
- File: `api_client_demo.html`
- Complete web interface to test all functionalities
- Includes file upload, chat, and material analysis

## 📝 Usage Examples

### File Upload with cURL
```bash
curl -X POST "http://localhost:8000/upload/sales" \
     -H "accept: application/json" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@VBAP.xlsx"
```

### AI Chat
```bash
curl -X POST "http://localhost:8000/chat" \
     -H "Content-Type: application/json" \
     -d '{"message": "What are the materials with the highest sales volume?"}'
```

### Material Analysis
```bash
curl -X POST "http://localhost:8000/analyze/material" \
     -H "Content-Type: application/json" \
     -d '{"material_code": "MAT001"}'
```

## 🗂️ Data Structure

### Sales Files (VBAP)
- **VBELN**: Sales Document Number
- **POSNR**: Sales Document Item
- **MATNR**: Material Number
- **KWMENG**: Sales Quantity
- **VRKME**: Sales Unit of Measure
- **NETWR**: Net value of the item

### Production Files (AFKO)
- **AUFNR**: Production Order Number
- **PLNBEZ**: Material to be Produced
- **GAMNG**: Total order quantity
- **GMEIN**: Unit of Measure for the order
- **GSTRP**: Basic start date
- **GLTRP**: Basic finish date

### Reservations Files (RESB)
- **RSPOS**: Reservation Item
- **AUFNR**: Production Order Number
- **MATNR**: Component Material
- **BDMNG**: Reserved Quantity
- **MEINS**: Unit of Measure for the component

## 🔧 Advanced Configuration

### Environment Variables
```env
# Server port (optional, default 8000)
PORT=8000

# Server host (optional, default 0.0.0.0)
HOST=0.0.0.0

# GenAI Hub configuration
# (Variables specific to your GenAI Hub installation)
```

### Prompt Customization
AI prompts can be customized by modifying functions in `fastapi_app.py`:
- `create_analysis_prompt()` - For material analysis
- Prompt in `/chat` endpoint - For general queries

## 🚨 Troubleshooting

### Error: "GenAI Hub is not available"
- Check configuration in `.env`
- Verify GenAI Hub connection
- Review credentials and permissions

### Error: "No data loaded"
- Upload at least one Excel file before using chat or analysis
- Verify file format (.xlsx, .xls)
- Check that files are not corrupted

### Connection error in demo client
- Verify that API is running on `http://localhost:8000`
- Check CORS configuration if using another domain
- Review browser console for specific errors

## 📚 Comparison with Streamlit

| Feature | Streamlit (app.py) | FastAPI (fastapi_app.py) |
|---------|-------------------|--------------------------|
| Interface | Interactive web | REST API + Demo client |
| Usage | Monolithic app | Microservice/API |
| Integration | Standalone | Easy external integration |
| Scalability | Limited | High (horizontal) |
| Documentation | Manual | Automatic (Swagger) |
| Testing | Complex | Easy (REST endpoints) |

## 🔒 Security

- **CORS**: Configured for development (`allow_origins=["*"]`)
- **Validation**: Pydantic for data validation
- **Files**: Only accepts Excel files (.xlsx, .xls)
- **Size**: No specific limit (configurable with FastAPI)

## 🚀 Production Deployment

### Docker
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "fastapi_app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### With Gunicorn
```bash
gunicorn fastapi_app:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
```

## 🔄 API Response Examples

### Health Check Response
```json
{
  "status": "healthy",
  "genai_hub_connected": true,
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

### File Upload Response
```json
{
  "message": "Sales file uploaded successfully",
  "filename": "VBAP.xlsx",
  "rows": 1500,
  "columns": 15,
  "file_type": "sales"
}
```

### Material Analysis Response
```json
{
  "material_code": "MAT001",
  "analysis_summary": {
    "sales_records": 25,
    "production_records": 12,
    "reservations_records": 8
  },
  "ai_analysis": "Comprehensive analysis text...",
  "detailed_data": {...},
  "timestamp": "2024-01-15T10:35:00.000Z"
}
```

## 📊 Data Flow

1. **Upload**: Excel files → Pandas DataFrames → Memory storage
2. **Analysis**: User query → AI prompt generation → GenAI Hub → Response
3. **Material Analysis**: Filter data by material → Contextual prompt → AI analysis
4. **Chat**: General query → Full dataset context → AI response

## 🧪 Testing

### Manual Testing
- Use Swagger UI at `/docs`
- Use demo client `api_client_demo.html`
- Use cURL commands from examples above

### Automated Testing
```bash
# Install testing dependencies
pip install pytest httpx

# Run tests (if test files exist)
pytest tests/
```

## 📞 Support

For reporting issues or requesting new features, contact the development team.

## 📄 License

This project is proprietary to Eaton Corporation.
