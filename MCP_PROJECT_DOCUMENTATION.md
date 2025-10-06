# MCP PROJECT DOCUMENTATION

## Table of Contents
1. [Project Overview](#project-overview)
2. [System Architecture](#system-architecture)
3. [Component Details](#component-details)
4. [Tools and Properties](#tools-and-properties)
5. [Setup and Installation](#setup-and-installation)
6. [Usage Guide](#usage-guide)
7. [Extending the Project](#extending-the-project)
8. [Troubleshooting](#troubleshooting)

## Project Overview

The Model Context Protocol (MCP) project is a comprehensive tool-calling platform that demonstrates how language models can interact with specialized services. It consists of multiple components working together:

- Backend tool servers providing specialized functionality
- An orchestration client that connects user requests to the appropriate tools
- A unified management interface for controlling all components

The project showcases professional-grade design patterns, error handling, and user experience considerations in building a tool-calling ecosystem.

## System Architecture

```
MCP Project Architecture
┌──────────────────┐           ┌──────────────────┐
│                  │           │                  │
│  Unified CLI     │◄─────────►│  Tool Servers    │
│  (mcp.py)        │           │                  │
│                  │           │  ┌────────────┐  │
└───────┬──────────┘           │  │ Currency   │  │
        │                      │  │ Server     │  │
        │                      │  │ (Port 8001)│  │
┌───────▼──────────┐           │  └────────────┘  │
│                  │           │                  │
│  MCP Client      │◄─────────►│  ┌────────────┐  │
│  (client.py)     │           │  │ Flight     │  │
│                  │           │  │ Server     │  │
└───────┬──────────┘           │  │ (Port 8002)│  │
        │                      │  └────────────┘  │
        │                      └──────────────────┘
┌───────▼──────────┐
│                  │
│  External LLM    │
│  (Groq API)      │
│                  │
└──────────────────┘
```

### Communication Flow

1. User interacts with the Unified CLI or MCP Client
2. MCP Client may communicate with an external LLM (Groq) for natural language understanding
3. Client sends structured requests to the appropriate tool server
4. Tool servers process the request and return formatted results
5. Client formats and presents results to the user

## Component Details

### 1. Unified CLI (`mcp.py`)

**Purpose**: Provides a centralized management interface for all MCP components

**Features**:
- Start/stop individual tool servers
- Check system status
- Run smoke tests
- Launch the client with arguments

**Implementation**:
- Python command-line interface using argparse
- Server process management
- Health checking
- Log management

### 2. MCP Client (`mcp_client/client.py`)

**Purpose**: Orchestrates interactions between users, tools, and external LLMs

**Features**:
- Multiple operation modes (normal, offline, interactive)
- Direct tool access
- Natural language query processing
- Professional output formatting

**Implementation**:
- Python with requests for API communication
- Groq SDK for LLM integration
- Colorama for terminal formatting
- Flexible argument parsing

### 3. Tool Servers

#### Currency Server (`servers/currency_server/main.py`)

**Purpose**: Provides currency conversion functionality

**Features**:
- Currency conversion with dynamic rates
- Historical rate comparison
- Detailed metadata in responses

**Implementation**:
- FastAPI web server
- Pydantic models for validation
- Professional response formatting
- Error handling and validation

#### Flight Server (`servers/flight_server/main.py`)

**Purpose**: Provides flight information and booking details

**Features**:
- Dynamic flight generation
- Support for multiple parameters (class, passengers)
- Detailed flight metadata

**Implementation**:
- FastAPI web server
- Pydantic models for validation
- Flight data simulation
- Error handling and validation

### 4. Testing and Monitoring

**Smoke Test** (`scripts/test_mcp.py`):
- Verifies all components are functioning
- Tests key endpoints
- Generates test reports

**Logging**:
- Server logs in the logs/ directory
- Test results stored as JSON
- Timestamped file names

## Tools and Properties

### Tool: Currency Conversion

**Endpoint**: `POST /convert_currency`

**Parameters**:
- `amount`: float (The amount to convert)
- `from_currency`: string (Source currency code)
- `to_currency`: string (Target currency code)
- `include_historical`: boolean (Whether to include historical data)

**Sample Request**:
```json
{
  "amount": 100.0,
  "from_currency": "USD",
  "to_currency": "EUR",
  "include_historical": true
}
```

**Sample Response**:
```json
{
  "timestamp": "2025-10-06T10:22:45.428095",
  "request_id": "01b3819b-3e17-424c-a8c1-521264dbee5c",
  "conversion": "100.0 USD = 85.00 EUR",
  "details": {
    "from": {
      "currency": "USD",
      "amount": 100.0
    },
    "to": {
      "currency": "EUR",
      "amount": 85.0
    },
    "rate": 0.85,
    "timestamp": "2025-10-06T10:22:45.431862"
  },
  "historical_rates": {
    "30d": 0.83,
    "90d": 0.87,
    "1y": 0.84
  }
}
```

### Tool: Flight Information

**Endpoint**: `POST /get_flight`

**Parameters**:
- `origin`: string (Origin airport code)
- `destination`: string (Destination airport code)
- `date`: string (Flight date in YYYY-MM-DD format)
- `passengers`: integer (Number of passengers)
- `class_type`: string (Economy, Business, or First)

**Sample Request**:
```json
{
  "origin": "LHR",
  "destination": "JFK",
  "date": "2025-12-25",
  "passengers": 2,
  "class_type": "Business"
}
```

**Sample Response**:
```json
{
  "flight_info": "Flight E2880 (Emirates) from London Heathrow (LHR) to New York JFK (JFK) departs at 13:15 on 2025-12-25 and arrives at 21:50 on 2025-12-25. 2 passenger(s) in Business class will cost 46700.0 INR.",
  "timestamp": "2025-10-06T10:32:51.538113",
  "request_id": "4c1e6ca0-8c06-4c1c-b32b-5c9fac1335ff",
  "flight_details": {
    "flight_id": "9c5ceb3b-ad5b-4e62-ada6-6d969c3143dc",
    "airline": "Emirates",
    "flight_number": "E2880",
    "origin": {
      "code": "LHR",
      "name": "London Heathrow",
      "terminal": "T2"
    },
    "destination": {
      "code": "JFK",
      "name": "New York JFK",
      "terminal": "T4"
    },
    "schedule": {
      "departure_date": "2025-12-25",
      "departure_time": "13:15",
      "arrival_date": "2025-12-25",
      "arrival_time": "21:50",
      "duration": "8h 35m"
    },
    "booking": {
      "class": "Business",
      "passengers": 2,
      "price_per_passenger": 23350,
      "total_price": 46700,
      "currency": "INR"
    },
    "status": "On Schedule"
  }
}
```

### Client Properties

**Operation Modes**:
1. **Normal Mode**: Uses Groq LLM for natural language understanding
   - Requires a Groq API key
   - Provides sophisticated parsing of complex requests
   - Can chain multiple tool calls together

2. **Offline Mode**: Direct tool calling without LLM
   - Works without an API key
   - Less flexible but more deterministic
   - Activated with `--offline` flag or `MCP_ALLOW_OFFLINE=1` environment variable

3. **Interactive Mode**: Continuous conversation interface
   - Allows multiple queries in sequence
   - Maintains context between queries
   - Activated with `--interactive` flag

4. **Direct Tool Access**: Explicit parameter-based tool calling
   - `--currency-convert AMOUNT FROM TO`
   - `--flight-info ORIGIN DEST DATE [--passengers N] [--class TYPE]`

**Output Formatting Options**:
- `--no-color`: Disable colored output
- `--raw-json`: Output raw JSON responses
- `--verbose`: Show detailed request/response information

## Setup and Installation

### Prerequisites
- Python 3.9+
- PowerShell (for Windows)
- Internet connection (for Groq API in online mode)

### Installation Steps

1. Clone the repository or unzip the project files

2. Create and activate a virtual environment:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:
```powershell
pip install -r mcp_client/requirements.txt
pip install -r servers/currency_server/requirements.txt
pip install -r servers/flight_server/requirements.txt
```

4. Optional: Set up Groq API key (for online mode):
```powershell
$env:GROQ_API_KEY = "your_groq_api_key_here"
```

### Configuration Options

**Environment Variables**:
- `GROQ_API_KEY`: Your Groq API key for LLM functionality
- `MCP_ALLOW_OFFLINE`: Set to "1" to allow offline mode without an API key

**Server Ports**:
- Currency Server: 8001
- Flight Server: 8002

## Usage Guide

### Starting the System

**Option 1: Using the helper script**
```powershell
powershell -ExecutionPolicy Bypass -File run_all.ps1
```

**Option 2: Using the unified CLI**
```powershell
python mcp.py start-all
```

**Option 3: Manual startup**
```powershell
# Terminal 1
.\.venv\Scripts\Activate.ps1
cd servers/currency_server
python -m uvicorn main:app --port 8001

# Terminal 2
.\.venv\Scripts\Activate.ps1
cd servers/flight_server
python -m uvicorn main:app --port 8002
```

### Running the Client

**Natural Language Query**:
```powershell
python mcp_client/client.py --query "Convert 100 USD to EUR and check flights from LHR to JFK"
```

**Direct Currency Conversion**:
```powershell
python mcp_client/client.py --currency-convert 100 USD EUR
```

**Direct Flight Information**:
```powershell
python mcp_client/client.py --flight-info LHR JFK 2025-12-25 --passengers 2 --class Business
```

**Interactive Mode**:
```powershell
python mcp_client/client.py --interactive
```

### System Management

**Check Status**:
```powershell
python mcp.py status
```

**Run Smoke Test**:
```powershell
python mcp.py test
```

**Restart a Server**:
```powershell
python mcp.py start-server currency
python mcp.py start-server flight
```

## Extending the Project

### Adding a New Tool Server

1. Create a new directory in `servers/`
2. Implement a FastAPI server with appropriate endpoints
3. Add the server configuration to the `SERVERS` dictionary in `mcp.py`
4. Update the client to handle the new tool type

### Enhancing the Client

1. Add new command-line arguments in `client.py`
2. Implement new tool calling functions
3. Update result formatting for new tool types

### Improving the System

1. Add authentication to tool servers
2. Implement Docker containerization
3. Create a web-based frontend
4. Add database persistence for logging and history

## Troubleshooting

### Common Issues

**Server Connection Errors**:
- Ensure servers are running on the correct ports
- Check the logs in the `logs/` directory
- Verify network connectivity

**LLM API Errors**:
- Confirm the GROQ_API_KEY is set correctly
- Try running in offline mode to bypass LLM requirements
- Check for rate limiting or API issues

**Client Errors**:
- Ensure virtual environment is activated
- Verify all dependencies are installed
- Check command-line arguments for correct syntax

### Log Locations

- Server logs: `logs/[server_name]_server_[timestamp].log`
- Test results: `logs/mcp_smoke_test_[timestamp].json`

---

This documentation provides a comprehensive reference for the MCP project, including technical details, usage instructions, and extension possibilities.