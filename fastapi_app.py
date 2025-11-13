from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List
import pandas as pd
import io
import json
from datetime import datetime

# GenAI Hub Setup
from dotenv import load_dotenv
import os

load_dotenv()
from gen_ai_hub.proxy.core.proxy_clients import get_proxy_client
from gen_ai_hub.proxy.langchain.openai import ChatOpenAI

# FastAPI app initialization
app = FastAPI(
    title="Eaton Data Analysis API",
    description="API for Excel file upload and AI-powered data analysis",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global storage for dataframes (in production, use a database)
data_storage = {
    "sales_df": None,
    "production_df": None,
    "reservations_df": None
}

# Initialize proxy client
try:
    proxy_client = get_proxy_client("gen-ai-hub")
except Exception as e:
    proxy_client = None
    print(f"GenAI Hub connection error: {str(e)}")

# Pydantic models
class ChatRequest(BaseModel):
    message: str
    context: Optional[str] = None

class MaterialAnalysisRequest(BaseModel):
    material_code: str

class ChatResponse(BaseModel):
    response: str
    timestamp: str

class FileUploadResponse(BaseModel):
    message: str
    filename: str
    rows: int
    columns: int
    file_type: str

class DataSummary(BaseModel):
    sales_loaded: bool
    production_loaded: bool
    reservations_loaded: bool
    total_records: int

# Utility functions
def ask_llm_simple(prompt: str) -> str:
    """Simple LLM function using GenAI Hub"""
    if proxy_client is None:
        return "GenAI Hub is not available. Please check your configuration."
    
    try:
        llm = ChatOpenAI(proxy_model_name="gpt-5", proxy_client=proxy_client)
        response = llm.invoke(prompt).content
        return response
    except Exception as e:
        return f"Error querying LLM: {str(e)}"

def analyze_material_data(material_code, sales_df, production_df, reservations_df):
    """Analyze data for a specific material across all three datasets"""
    analysis_data = {}
    
    # Sales analysis
    if sales_df is not None:
        sales_data = sales_df[sales_df.astype(str).apply(lambda x: x.str.contains(str(material_code), case=False, na=False)).any(axis=1)]
        analysis_data['sales'] = {
            'count': len(sales_data),
            'data': sales_data.to_dict('records') if len(sales_data) > 0 else []
        }
    
    # Production analysis
    if production_df is not None:
        production_data = production_df[production_df.astype(str).apply(lambda x: x.str.contains(str(material_code), case=False, na=False)).any(axis=1)]
        analysis_data['production'] = {
            'count': len(production_data),
            'data': production_data.to_dict('records') if len(production_data) > 0 else []
        }
    
    # Reservations analysis
    if reservations_df is not None:
        reservations_data = reservations_df[reservations_df.astype(str).apply(lambda x: x.str.contains(str(material_code), case=False, na=False)).any(axis=1)]
        analysis_data['reservations'] = {
            'count': len(reservations_data),
            'data': reservations_data.to_dict('records') if len(reservations_data) > 0 else []
        }
    
    return analysis_data

def create_analysis_prompt(material_code, analysis_data, sales_df, production_df, reservations_df):
    """Create a comprehensive prompt for LLM analysis with full context"""
    
    # Get sample data and column information
    sales_sample = sales_df.head(5).to_dict('records') if sales_df is not None else []
    production_sample = production_df.head(5).to_dict('records') if production_df is not None else []
    reservations_sample = reservations_df.head(5).to_dict('records') if reservations_df is not None else []
    
    prompt = f"""
You are an expert SAP data analyst specialized in supply chain and production analysis.

FIELD DEFINITIONS FOR CONTEXT:

RESERVATIONS DATA (RESB table):
- RSPOS: Reservation Item
- AUFNR: Production Order Number (The key link!)
- MATNR: Component Material (the one being consumed)
- BDMNG: Reserved Quantity
- MEINS: Unit of Measure for the component

PRODUCTION DATA (AFKO table):
- AUFNR: Production Order Number (links with reservations)
- PLNBEZ: Material to be Produced (the finished product)
- GAMNG: Total order quantity (of the finished product)
- GMEIN: Unit of Measure for the order (of the finished product)
- GSTRP: Basic start date
- GLTRP: Basic finish date

SALES DATA (VBAP table):
- VBELN: Sales Document Number (sales order)
- POSNR: Sales Document Item
- MATNR: Material Number
- KWMENG: Sales Quantity (of the finished product)
- VRKME: Sales Unit of Measure
- NETWR: Net value of the item

ANALYSIS REQUEST FOR MATERIAL: {material_code}

CURRENT DATASET INFORMATION:

SALES DATA ({analysis_data.get('sales', {}).get('count', 0)} records found for material {material_code}):
Available columns: {list(sales_df.columns) if sales_df is not None else []}
Sample of full dataset (first 5 rows): {sales_sample}
Filtered data for material {material_code}: {analysis_data.get('sales', {}).get('data', [])}

PRODUCTION DATA ({analysis_data.get('production', {}).get('count', 0)} records found for material {material_code}):
Available columns: {list(production_df.columns) if production_df is not None else []}
Sample of full dataset (first 5 rows): {production_sample}
Filtered data for material {material_code}: {analysis_data.get('production', {}).get('data', [])}

RESERVATIONS DATA ({analysis_data.get('reservations', {}).get('count', 0)} records found for material {material_code}):
Available columns: {list(reservations_df.columns) if reservations_df is not None else []}
Sample of full dataset (first 5 rows): {reservations_sample}
Filtered data for material {material_code}: {analysis_data.get('reservations', {}).get('data', [])}

Please provide a comprehensive analysis including:
1. Summary of sales performance and quantities for this material
2. Production orders status and quantities (linking via AUFNR when possible)
3. Reservation status and component consumption
4. Cross-reference analysis: How do sales orders relate to production orders and material reservations?
5. Risk analysis: Could sales orders be affected by reservation shortages or production delays?
6. Timeline analysis using start dates (GSTRP) and finish dates (GLTRP)
7. Recommendations for supply chain optimization

Focus on the relationships between AUFNR (production orders), MATNR (materials), quantities (BDMNG, GAMNG, KWMENG), and dates.
"""
    return prompt

# API Routes

@app.get("/")
async def root():
    return {"message": "Eaton Data Analysis API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "genai_hub_connected": proxy_client is not None,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/data-summary", response_model=DataSummary)
async def get_data_summary():
    """Get summary of loaded data"""
    sales_loaded = data_storage["sales_df"] is not None
    production_loaded = data_storage["production_df"] is not None
    reservations_loaded = data_storage["reservations_df"] is not None
    
    total_records = 0
    if sales_loaded:
        total_records += len(data_storage["sales_df"])
    if production_loaded:
        total_records += len(data_storage["production_df"])
    if reservations_loaded:
        total_records += len(data_storage["reservations_df"])
    
    return DataSummary(
        sales_loaded=sales_loaded,
        production_loaded=production_loaded,
        reservations_loaded=reservations_loaded,
        total_records=total_records
    )

@app.post("/upload/sales", response_model=FileUploadResponse)
async def upload_sales_file(file: UploadFile = File(...)):
    """Upload sales Excel file"""
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Only Excel files (.xlsx, .xls) are allowed")
    
    try:
        contents = await file.read()
        df = pd.read_excel(io.BytesIO(contents))
        data_storage["sales_df"] = df
        
        return FileUploadResponse(
            message="Sales file uploaded successfully",
            filename=file.filename,
            rows=df.shape[0],
            columns=df.shape[1],
            file_type="sales"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@app.post("/upload/production", response_model=FileUploadResponse)
async def upload_production_file(file: UploadFile = File(...)):
    """Upload production Excel file"""
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Only Excel files (.xlsx, .xls) are allowed")
    
    try:
        contents = await file.read()
        df = pd.read_excel(io.BytesIO(contents))
        data_storage["production_df"] = df
        
        return FileUploadResponse(
            message="Production file uploaded successfully",
            filename=file.filename,
            rows=df.shape[0],
            columns=df.shape[1],
            file_type="production"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@app.post("/upload/reservations", response_model=FileUploadResponse)
async def upload_reservations_file(file: UploadFile = File(...)):
    """Upload reservations Excel file"""
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Only Excel files (.xlsx, .xls) are allowed")
    
    try:
        contents = await file.read()
        df = pd.read_excel(io.BytesIO(contents))
        data_storage["reservations_df"] = df
        
        return FileUploadResponse(
            message="Reservations file uploaded successfully",
            filename=file.filename,
            rows=df.shape[0],
            columns=df.shape[1],
            file_type="reservations"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@app.post("/chat", response_model=ChatResponse)
async def chat_with_data(request: ChatRequest):
    """General chat endpoint for data analysis"""
    if not any(data_storage.values()):
        raise HTTPException(status_code=400, detail="No data loaded. Please upload at least one Excel file first.")
    
    try:
        # Create a general analysis prompt with SAP context
        general_prompt = f"""
You are an expert SAP data analyst specialized in supply chain and production analysis.

FIELD DEFINITIONS FOR CONTEXT:

RESERVATIONS DATA (RESB table):
- RSPOS: Reservation Item
- AUFNR: Production Order Number (The key link!)
- MATNR: Component Material (the one being consumed)
- BDMNG: Reserved Quantity
- MEINS: Unit of Measure for the component

PRODUCTION DATA (AFKO table):
- AUFNR: Production Order Number (links with reservations)
- PLNBEZ: Material to be Produced (the finished product)
- GAMNG: Total order quantity (of the finished product)
- GMEIN: Unit of Measure for the order (of the finished product)
- GSTRP: Basic start date
- GLTRP: Basic finish date

SALES DATA (VBAP table):
- VBELN: Sales Document Number (sales order)
- POSNR: Sales Document Item
- MATNR: Material Number
- KWMENG: Sales Quantity (of the finished product)
- VRKME: Sales Unit of Measure
- NETWR: Net value of the item

CURRENT DATASETS:

SALES DATA: {data_storage["sales_df"].shape[0] if data_storage["sales_df"] is not None else 0} rows, {data_storage["sales_df"].shape[1] if data_storage["sales_df"] is not None else 0} columns
Available columns: {list(data_storage["sales_df"].columns) if data_storage["sales_df"] is not None else []}
Sample data (first 5 rows): {data_storage["sales_df"].head(5).to_dict('records') if data_storage["sales_df"] is not None else []}

PRODUCTION DATA: {data_storage["production_df"].shape[0] if data_storage["production_df"] is not None else 0} rows, {data_storage["production_df"].shape[1] if data_storage["production_df"] is not None else 0} columns
Available columns: {list(data_storage["production_df"].columns) if data_storage["production_df"] is not None else []}
Sample data (first 5 rows): {data_storage["production_df"].head(5).to_dict('records') if data_storage["production_df"] is not None else []}

RESERVATIONS DATA: {data_storage["reservations_df"].shape[0] if data_storage["reservations_df"] is not None else 0} rows, {data_storage["reservations_df"].shape[1] if data_storage["reservations_df"] is not None else 0} columns
Available columns: {list(data_storage["reservations_df"].columns) if data_storage["reservations_df"] is not None else []}
Sample data (first 5 rows): {data_storage["reservations_df"].head(5).to_dict('records') if data_storage["reservations_df"] is not None else []}

USER QUESTION: {request.message}

Please provide a comprehensive analysis and answer based on:
1. The SAP field definitions above
2. The actual data structure and sample records
3. Relationships between tables (especially via AUFNR and MATNR)
4. Focus on quantities, dates, and business implications
5. Include specific recommendations and insights where appropriate

Analyze the data relationships and provide actionable insights for supply chain optimization.
"""
        
        ai_response = ask_llm_simple(general_prompt)
        
        return ChatResponse(
            response=ai_response,
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

@app.post("/analyze/material")
async def analyze_material(request: MaterialAnalysisRequest):
    """Analyze specific material across all datasets"""
    if not any(data_storage.values()):
        raise HTTPException(status_code=400, detail="No data loaded. Please upload at least one Excel file first.")
    
    try:
        # Get material data from all sources
        analysis_data = analyze_material_data(
            request.material_code,
            data_storage["sales_df"],
            data_storage["production_df"],
            data_storage["reservations_df"]
        )
        
        # Create prompt for LLM
        prompt = create_analysis_prompt(
            request.material_code,
            analysis_data,
            data_storage["sales_df"],
            data_storage["production_df"],
            data_storage["reservations_df"]
        )
        
        # Get AI analysis
        ai_response = ask_llm_simple(prompt)
        
        # Return comprehensive analysis
        return {
            "material_code": request.material_code,
            "analysis_summary": {
                "sales_records": analysis_data.get('sales', {}).get('count', 0),
                "production_records": analysis_data.get('production', {}).get('count', 0),
                "reservations_records": analysis_data.get('reservations', {}).get('count', 0)
            },
            "ai_analysis": ai_response,
            "detailed_data": analysis_data,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing material: {str(e)}")

@app.get("/data/sales")
async def get_sales_data():
    """Get sales data"""
    if data_storage["sales_df"] is None:
        raise HTTPException(status_code=404, detail="Sales data not loaded")
    
    return {
        "data": data_storage["sales_df"].to_dict('records'),
        "shape": data_storage["sales_df"].shape,
        "columns": list(data_storage["sales_df"].columns)
    }

@app.get("/data/production")
async def get_production_data():
    """Get production data"""
    if data_storage["production_df"] is None:
        raise HTTPException(status_code=404, detail="Production data not loaded")
    
    return {
        "data": data_storage["production_df"].to_dict('records'),
        "shape": data_storage["production_df"].shape,
        "columns": list(data_storage["production_df"].columns)
    }

@app.get("/data/reservations")
async def get_reservations_data():
    """Get reservations data"""
    if data_storage["reservations_df"] is None:
        raise HTTPException(status_code=404, detail="Reservations data not loaded")
    
    return {
        "data": data_storage["reservations_df"].to_dict('records'),
        "shape": data_storage["reservations_df"].shape,
        "columns": list(data_storage["reservations_df"].columns)
    }

@app.delete("/data/clear")
async def clear_all_data():
    """Clear all loaded data"""
    data_storage["sales_df"] = None
    data_storage["production_df"] = None
    data_storage["reservations_df"] = None
    
    return {"message": "All data has been successfully cleared"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
