#!/usr/bin/env python3
"""
Startup script for the Eaton FastAPI Data Analysis API
"""

import os
import sys
import subprocess
import webbrowser
from pathlib import Path

def check_dependencies():
    """Check if dependencies are installed"""
    try:
        import fastapi
        import uvicorn
        import pandas
        print("✅ All basic dependencies are installed")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please run: pip install -r requirements.txt")
        return False

def start_api_server():
    """Start the FastAPI server"""
    print("🚀 Starting FastAPI server...")
    print("📡 API will be available at: http://localhost:8000")
    print("📚 Automatic documentation at: http://localhost:8000/docs")
    print("🔧 Demo client at: api_client_demo.html")
    print("\n" + "="*50)
    
    # Start the server
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "fastapi_app:app", 
            "--host", "0.0.0.0", 
            "--port", "8000", 
            "--reload"
        ], check=True)
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"❌ Error starting server: {e}")

def open_demo_client():
    """Open the demo client in browser"""
    demo_path = Path("api_client_demo.html")
    if demo_path.exists():
        demo_url = f"file://{demo_path.absolute()}"
        webbrowser.open(demo_url)
        print(f"🌐 Demo client opened at: {demo_url}")
    else:
        print("❌ api_client_demo.html file not found")

def main():
    print("🏭 Eaton Data Analysis API")
    print("=" * 40)
    
    # Check working directory
    if not Path("fastapi_app.py").exists():
        print("❌ fastapi_app.py not found in current directory")
        print("Please run this script from the project directory")
        sys.exit(1)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Show options
    print("\nAvailable options:")
    print("1. Start API server")
    print("2. Open demo client")
    print("3. Start server and open demo client")
    print("4. Show endpoint information")
    print("5. Exit")
    
    while True:
        try:
            choice = input("\nSelect an option (1-5): ").strip()
            
            if choice == "1":
                start_api_server()
                break
            elif choice == "2":
                open_demo_client()
                break
            elif choice == "3":
                # Open demo client first
                open_demo_client()
                input("Press Enter when ready to start the server...")
                start_api_server()
                break
            elif choice == "4":
                show_endpoint_info()
            elif choice == "5":
                print("👋 Goodbye!")
                break
            else:
                print("❌ Invalid option. Please select 1-5.")
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break

def show_endpoint_info():
    """Show information about available endpoints"""
    print("\n📋 AVAILABLE ENDPOINTS:")
    print("=" * 50)
    
    endpoints = [
        ("GET", "/", "Basic API information"),
        ("GET", "/health", "Check API and GenAI Hub status"),
        ("GET", "/data-summary", "Summary of loaded data"),
        ("POST", "/upload/sales", "Upload sales Excel file"),
        ("POST", "/upload/production", "Upload production Excel file"),
        ("POST", "/upload/reservations", "Upload reservations Excel file"),
        ("POST", "/chat", "General chat with AI"),
        ("POST", "/analyze/material", "Specific material analysis"),
        ("GET", "/data/sales", "Get sales data"),
        ("GET", "/data/production", "Get production data"),
        ("GET", "/data/reservations", "Get reservations data"),
        ("DELETE", "/data/clear", "Clear all loaded data"),
    ]
    
    for method, endpoint, description in endpoints:
        print(f"{method:6} {endpoint:25} - {description}")
    
    print("\n📚 Interactive documentation: http://localhost:8000/docs")
    print("🔧 Demo client: api_client_demo.html")

if __name__ == "__main__":
    main()
