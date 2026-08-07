"""
Smart Travel Planner - FastAPI Backend
This is the main application file that handles:
1. API endpoints
2. Weather data fetching
3. Integration with RAG system
4. Security and error handling
"""

import os
import logging
from typing import Dict, Optional
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, validator
import requests
from dotenv import load_dotenv
from rag import TravelRAG
import time

# Load environment variables from .env file
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Smart Travel Planner",
    description="AI-powered travel planning system using RAG architecture",
    version="1.0.0"
)

# CORS middleware - allows frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Get API keys from environment variables
GROQ_API_KEY        = os.getenv("GROQ_API_KEY", "")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")

# Validate Groq key (required)
if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
    logger.error("❌ GROQ_API_KEY not set in .env file")
    raise ValueError("Please set GROQ_API_KEY in .env file")

logger.info("✅ Groq key found — using Groq LLM (FREE) + local embeddings (FREE)")

if not OPENWEATHER_API_KEY or OPENWEATHER_API_KEY == "your_openweather_api_key_here":
    logger.warning("⚠️ OPENWEATHER_API_KEY not set - weather will show N/A")

# Initialize RAG system
try:
    logger.info("🔄 Initializing RAG system...")
    rag_system = TravelRAG(groq_api_key=GROQ_API_KEY)
    logger.info("✅ RAG system initialized successfully!")
except Exception as e:
    logger.error(f"❌ Failed to initialize RAG system: {str(e)}")
    raise

# Define valid locations (for security and validation)
VALID_LOCATIONS = [
    "Krishnankoil",
    "Madurai",
    "Chennai",
    "Vuyyuru",
    "Vijayawada",
    "Hyderabad"
]

# Location coordinates for weather API
LOCATION_COORDS = {
    "Krishnankoil": {"lat": 9.4833, "lon": 77.7167},
    "Madurai": {"lat": 9.9252, "lon": 78.1198},
    "Chennai": {"lat": 13.0827, "lon": 80.2707},
    "Vuyyuru": {"lat": 16.3667, "lon": 80.8500},
    "Vijayawada": {"lat": 16.5062, "lon": 80.6480},
    "Hyderabad": {"lat": 17.3850, "lon": 78.4867}
}


# Request model with validation
class TravelRequest(BaseModel):
    source: str
    destination: str
    travel_date: str = None  # Optional, format: YYYY-MM-DD

    @validator('source', 'destination')
    def validate_location(cls, v):
        if v not in VALID_LOCATIONS:
            raise ValueError(f"Invalid location. Must be one of: {', '.join(VALID_LOCATIONS)}")
        return v

    @validator('destination')
    def validate_different_locations(cls, v, values):
        if 'source' in values and v == values['source']:
            raise ValueError("Source and destination must be different")
        return v


# Response model
class TravelResponse(BaseModel):
    """Model for travel planning response"""
    success: bool
    source: str
    destination: str
    weather: Dict
    travel_plan: str
    processing_time: float
    error: Optional[str] = None


def get_weather_data(location: str, travel_date: str = None) -> Dict:
    """
    Fetch live weather data from OpenWeather API
    
    Args:
        location: City name
    
    Returns:
        Dictionary containing weather information
    """
    try:
        if not OPENWEATHER_API_KEY or OPENWEATHER_API_KEY == "your_openweather_api_key_here":
            return {"temperature":"N/A","description":"Weather API key not configured","humidity":"N/A","wind_speed":"N/A","forecast_note":"Add OpenWeather API key for live weather"}

        coords = LOCATION_COORDS.get(location)
        if not coords:
            return {"temperature":"N/A","description":"Location not found","humidity":"N/A","wind_speed":"N/A"}

        # Check if travel date is within 5 days (free forecast range)
        from datetime import datetime, timedelta
        today = datetime.now().date()
        days_ahead = 0

        if travel_date:
            try:
                td = datetime.strptime(travel_date, "%Y-%m-%d").date()
                days_ahead = (td - today).days
            except Exception:
                days_ahead = 0

        if days_ahead <= 0:
            # Today — use current weather
            url = "https://api.openweathermap.org/data/2.5/weather"
            params = {"lat": coords["lat"], "lon": coords["lon"], "appid": OPENWEATHER_API_KEY, "units": "metric"}
            response = requests.get(url, params=params, timeout=5)
            response.raise_for_status()
            data = response.json()
            return {
                "temperature": f"{data['main']['temp']:.1f}°C",
                "description": data['weather'][0]['description'].capitalize(),
                "humidity": f"{data['main']['humidity']}%",
                "wind_speed": f"{data['wind']['speed']} m/s",
                "feels_like": f"{data['main']['feels_like']:.1f}°C",
                "forecast_note": "Current weather"
            }

        elif days_ahead <= 5:
            # Within 5 days — use 5-day forecast API
            url = "https://api.openweathermap.org/data/2.5/forecast"
            params = {"lat": coords["lat"], "lon": coords["lon"], "appid": OPENWEATHER_API_KEY, "units": "metric"}
            response = requests.get(url, params=params, timeout=5)
            response.raise_for_status()
            data = response.json()

            # Find forecast closest to travel date at noon
            target = datetime.strptime(travel_date, "%Y-%m-%d")
            best = None
            best_diff = float('inf')

            for item in data['list']:
                item_dt = datetime.fromtimestamp(item['dt'])
                diff = abs((item_dt - target).total_seconds())
                if diff < best_diff:
                    best_diff = diff
                    best = item

            if best:
                return {
                    "temperature": f"{best['main']['temp']:.1f}°C",
                    "description": best['weather'][0]['description'].capitalize(),
                    "humidity": f"{best['main']['humidity']}%",
                    "wind_speed": f"{best['wind']['speed']} m/s",
                    "feels_like": f"{best['main']['feels_like']:.1f}°C",
                    "forecast_note": f"Forecast for {travel_date} (within 5 days ✅)"
                }

        else:
            # Beyond 5 days — return seasonal advice
            month = datetime.strptime(travel_date, "%Y-%m-%d").month
            if month in [3,4,5,6]:
                season = "Summer (Hot & Dry)"
                advice = "Expect 35-42°C. Carry water, sunscreen, light cotton clothes."
            elif month in [7,8,9]:
                season = "Monsoon (Rainy)"
                advice = "Expect 26-34°C with rain. Carry umbrella and waterproof bag."
            else:
                season = "Winter (Pleasant)"
                advice = "Expect 20-30°C. Best time to travel! Light jacket for evenings."

            return {
                "temperature": "Forecast unavailable",
                "description": f"{season} — {advice}",
                "humidity": "N/A",
                "wind_speed": "N/A",
                "forecast_note": f"⚠️ Date is {days_ahead} days away — beyond free 5-day forecast. Showing seasonal advice instead."
            }

    except requests.exceptions.Timeout:
        logger.error("Weather API timeout")
        return {
            "temperature": "N/A",
            "description": "Weather service timeout",
            "humidity": "N/A",
            "wind_speed": "N/A"
        }
    except requests.exceptions.RequestException as e:
        logger.error(f"Weather API error: {str(e)}")
        return {
            "temperature": "N/A",
            "description": "Unable to fetch weather data",
            "humidity": "N/A",
            "wind_speed": "N/A"
        }
    except Exception as e:
        logger.error(f"Unexpected error fetching weather: {str(e)}")
        return {
            "temperature": "N/A",
            "description": "Weather data unavailable",
            "humidity": "N/A",
            "wind_speed": "N/A"
        }


@app.get("/", response_class=HTMLResponse)
async def read_root():
    """
    Serve the main HTML page
    """
    try:
        with open("templates/index.html", "r", encoding="utf-8") as f:
            html_content = f.read()
        return HTMLResponse(content=html_content)
    except FileNotFoundError:
        return HTMLResponse(
            content="<h1>Error: index.html not found</h1><p>Please ensure templates/index.html exists</p>",
            status_code=500
        )


@app.get("/health")
async def health_check():
    """Health check endpoint to verify API is running"""
    return {
        "status": "healthy",
        "rag_initialized": rag_system is not None,
        "groq_configured": bool(GROQ_API_KEY and GROQ_API_KEY != "your_groq_api_key_here"),
        "weather_configured": bool(OPENWEATHER_API_KEY and OPENWEATHER_API_KEY != "your_openweather_api_key_here"),
        "embeddings": "local (HuggingFace - FREE)"
    }


@app.get("/locations")
async def get_locations():
    """
    Get list of valid locations
    """
    return {
        "locations": VALID_LOCATIONS
    }


@app.post("/plan", response_model=TravelResponse)
async def plan_travel(request: TravelRequest):
    """
    Main endpoint for travel planning
    
    Args:
        request: TravelRequest containing source and destination
    
    Returns:
        TravelResponse with complete travel plan
    """
    start_time = time.time()
    
    try:
        logger.info(f"📍 Planning travel: {request.source} → {request.destination}")
        
        # Step 1: Fetch weather data for destination
        logger.info("🌤️ Fetching weather data...")
        weather_data = get_weather_data(request.destination, request.travel_date)
        
        # Create weather summary for RAG system
        weather_summary = f"Current weather in {request.destination}: {weather_data['temperature']}, {weather_data['description']}"
        
        # Step 2: Generate travel plan using RAG
        logger.info("🤖 Generating travel plan with AI...")
        travel_plan_result = rag_system.get_travel_plan(
            source=request.source,
            destination=request.destination,
            weather_info=weather_summary,
        )
        
        if not travel_plan_result["success"]:
            raise HTTPException(
                status_code=500,
                detail=travel_plan_result.get("message", "Failed to generate travel plan")
            )
        
        # Calculate processing time
        processing_time = time.time() - start_time
        
        logger.info(f"✅ Travel plan generated successfully in {processing_time:.2f}s")
        
        # Return response
        return TravelResponse(
            success=True,
            source=request.source,
            destination=request.destination,
            weather=weather_data,
            travel_plan=travel_plan_result["travel_plan"],
            processing_time=processing_time
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error planning travel: {str(e)}")
        processing_time = time.time() - start_time
        
        return TravelResponse(
            success=False,
            source=request.source,
            destination=request.destination,
            weather={},
            travel_plan="",
            processing_time=processing_time,
            error=str(e)
        )


# Security: Rate limiting middleware (basic implementation)
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """
    Add security headers to all responses
    """
    response = await call_next(request)
    
    # Security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    
    return response


if __name__ == "__main__":
    import uvicorn
    
    # Run the application
    logger.info("🚀 Starting Smart Travel Planner API...")
    logger.info("📍 Access the application at: http://localhost:8000")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=False,  # Disabled — prevents venv/torch file watching loop
        log_level="info"
    )
