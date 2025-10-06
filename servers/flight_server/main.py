from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests
from datetime import datetime, timedelta
import random
import uuid
from typing import Dict, Any

app = FastAPI(title="Flight Tool Server")

FLIGHT_API_KEY = "74bac27c9470c40e9b2f8afeaf48b5e9"  # replace with real key

class FlightRequest(BaseModel):
    origin: str
    destination: str
    date: str
    passengers: int = 1
    class_type: str = "Economy"
    
    class Config:
        schema_extra = {
            "example": {
                "origin": "DEL",
                "destination": "BOM",
                "date": "2025-10-05",
                "passengers": 2,
                "class_type": "Business"
            }
        }

# Airport code to name mapping
AIRPORT_CODES = {
    "DEL": "Delhi",
    "BOM": "Mumbai",
    "BLR": "Bangalore",
    "MAA": "Chennai",
    "CCU": "Kolkata",
    "HYD": "Hyderabad",
    "JFK": "New York JFK",
    "LHR": "London Heathrow",
    "DXB": "Dubai",
    "SIN": "Singapore"
}

# Airlines available
AIRLINES = [
    "Air India", 
    "IndiGo", 
    "SpiceJet", 
    "Vistara", 
    "Emirates", 
    "Lufthansa", 
    "British Airways"
]

def generate_flight_details(req: FlightRequest) -> Dict[str, Any]:
    """Generate realistic flight details based on the request parameters."""
    try:
        # Parse the date
        flight_date = datetime.strptime(req.date, "%Y-%m-%d")
        
        # Get airport names or use codes if not found
        origin_name = AIRPORT_CODES.get(req.origin.upper(), req.origin)
        destination_name = AIRPORT_CODES.get(req.destination.upper(), req.destination)
        
        # Generate departure time (between 5 AM and 10 PM)
        hour = random.randint(5, 22)
        minute = random.choice([0, 15, 30, 45])
        departure_time = f"{hour:02d}:{minute:02d}"
        
        # Generate flight duration (1-12 hours)
        duration_hours = random.randint(1, 12)
        duration_minutes = random.randint(0, 59)
        
        # Calculate arrival time and date
        dep_dt = flight_date.replace(hour=hour, minute=minute)
        arr_dt = dep_dt + timedelta(hours=duration_hours, minutes=duration_minutes)
        arrival_date = arr_dt.strftime("%Y-%m-%d")
        arrival_time = arr_dt.strftime("%H:%M")
        
        # Generate flight number
        airline = random.choice(AIRLINES)
        airline_code = ''.join([word[0] for word in airline.split()])
        flight_number = f"{airline_code}{random.randint(100, 9999)}"
        
        # Calculate price based on distance, class and passengers
        base_price = random.randint(2000, 15000)
        if req.class_type.lower() == "business":
            base_price *= 2.5
        elif req.class_type.lower() == "first":
            base_price *= 4
            
        total_price = base_price * req.passengers
        
        return {
            "flight_id": str(uuid.uuid4()),
            "airline": airline,
            "flight_number": flight_number,
            "origin": {
                "code": req.origin.upper(),
                "name": origin_name,
                "terminal": f"T{random.randint(1,4)}"
            },
            "destination": {
                "code": req.destination.upper(),
                "name": destination_name,
                "terminal": f"T{random.randint(1,4)}"
            },
            "schedule": {
                "departure_date": req.date,
                "departure_time": departure_time,
                "arrival_date": arrival_date,
                "arrival_time": arrival_time,
                "duration": f"{duration_hours}h {duration_minutes}m"
            },
            "booking": {
                "class": req.class_type,
                "passengers": req.passengers,
                "price_per_passenger": round(base_price, 2),
                "total_price": round(total_price, 2),
                "currency": "INR"
            },
            "status": "On Schedule"
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid input format: {str(e)}")

@app.post("/get_flight")
async def get_flight(req: FlightRequest):
    # Generate dynamic flight details
    flight_details = generate_flight_details(req)
    
    # Create a rich response
    origin = flight_details["origin"]
    destination = flight_details["destination"]
    schedule = flight_details["schedule"]
    booking = flight_details["booking"]
    
    # Human-friendly summary
    flight_info = f"Flight {flight_details['flight_number']} ({flight_details['airline']}) from {origin['name']} ({origin['code']}) to {destination['name']} ({destination['code']}) departs at {schedule['departure_time']} on {schedule['departure_date']} and arrives at {schedule['arrival_time']} on {schedule['arrival_date']}. {booking['passengers']} passenger(s) in {booking['class']} class will cost {booking['total_price']} {booking['currency']}."
    
    return {
        "flight_info": flight_info,
        "timestamp": datetime.now().isoformat(),
        "request_id": str(uuid.uuid4()),
        "flight_details": flight_details
    }
