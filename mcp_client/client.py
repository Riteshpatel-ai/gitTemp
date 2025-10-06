from typing import Any, cast, List, Dict, Optional
import json
import requests
import os
import sys
import argparse
import time
import re
from datetime import datetime

# Import colorama for cross-platform terminal colors
# Define DummyColors class outside the try/except to ensure it's always available
class DummyColors:
    def __getattr__(self, name):
        return ""

try:
    from colorama import init, Fore, Back, Style
    init(autoreset=True)  # Initialize colorama
    HAS_COLORS = True
except ImportError:
    # Create dummy color constants if colorama isn't available
    Fore = DummyColors()
    Back = DummyColors()
    Style = DummyColors()
    HAS_COLORS = False

# CLI: enhanced argument parsing for professional usage
parser = argparse.ArgumentParser(
    description="MCP Client - Professional Model Tool Calling",
    formatter_class=argparse.RawDescriptionHelpFormatter,
    epilog="""Examples:
  python client.py --interactive
  python client.py --query "Convert 50 EUR to USD and check flights from LHR to JFK on 2025-12-25"
  python client.py --currency-convert 200 USD INR
  python client.py --flight-info LHR JFK 2025-12-25 --passengers 2 --class Business"""
)

# Operation modes
mode_group = parser.add_argument_group("Operation Mode")
mode_group.add_argument("--offline", action="store_true", 
                      help="Run without contacting Groq (calls local tools directly)")
mode_group.add_argument("--interactive", "-i", action="store_true",
                      help="Start interactive mode to enter multiple queries")
mode_group.add_argument("--query", "-q", type=str,
                      help="Natural language query to process")

# Direct tool calling arguments
tool_group = parser.add_argument_group("Direct Tool Operations")
tool_group.add_argument("--currency-convert", nargs=3, metavar=("AMOUNT", "FROM", "TO"),
                      help="Directly convert currency: AMOUNT FROM_CURR TO_CURR")
tool_group.add_argument("--flight-info", nargs=3, metavar=("ORIGIN", "DEST", "DATE"),
                      help="Directly get flight info: ORIGIN DEST DATE")
tool_group.add_argument("--passengers", type=int, default=1,
                      help="Number of passengers for flight (with --flight-info)")
tool_group.add_argument("--class", dest="class_type", choices=["Economy", "Business", "First"], default="Economy",
                      help="Class type for flight (with --flight-info)")

# Formatting options
format_group = parser.add_argument_group("Output Format")
format_group.add_argument("--no-color", action="store_true",
                         help="Disable colored output")
format_group.add_argument("--raw-json", action="store_true",
                         help="Output raw JSON responses from tools")
format_group.add_argument("--verbose", "-v", action="store_true",
                         help="Show detailed information about operations")

args = parser.parse_args()

# Disable colors if requested
if args.no_color or not HAS_COLORS:
    Fore = DummyColors()
    Back = DummyColors()
    Style = DummyColors()

# Check GROQ API key unless offline mode explicitly requested or env var allows offline
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
MCP_ALLOW_OFFLINE = os.environ.get("MCP_ALLOW_OFFLINE") == "1"
if not GROQ_API_KEY and not (args.offline or MCP_ALLOW_OFFLINE):
    raise RuntimeError("GROQ_API_KEY environment variable is required. Set it before running the client, or run with --offline/MCP_ALLOW_OFFLINE=1 to use local tools.")

client = None
if GROQ_API_KEY:
    try:
        from groq import Groq
        client = Groq()
    except Exception:
        # If the SDK isn't available, allow falling back to offline when requested
        if not (args.offline or MCP_ALLOW_OFFLINE):
            raise

# Helper functions for professional UI
def print_header(text: str) -> None:
    """Print a colorful header."""
    width = min(80, max(50, len(text) + 10))
    print(f"\n{Fore.CYAN}{Style.BRIGHT}{'═' * width}")
    print(f"{Fore.CYAN}{Style.BRIGHT}║ {Fore.WHITE}{text}")
    print(f"{Fore.CYAN}{Style.BRIGHT}{'═' * width}{Style.RESET_ALL}")
    
def print_subheader(text: str) -> None:
    """Print a section subheader."""
    print(f"\n{Fore.BLUE}{Style.BRIGHT}▶ {text}{Style.RESET_ALL}")
    
def print_success(text: str) -> None:
    """Print a success message."""
    print(f"{Fore.GREEN}{Style.BRIGHT}✓ {text}{Style.RESET_ALL}")
    
def print_error(text: str) -> None:
    """Print an error message."""
    print(f"{Fore.RED}{Style.BRIGHT}✗ {text}{Style.RESET_ALL}")
    
def print_info(text: str) -> None:
    """Print an informational message."""
    print(f"{Fore.YELLOW}ℹ {text}{Style.RESET_ALL}")
    
def print_tool_response(tool_name: str, result: Dict[str, Any]) -> None:
    """Print a formatted tool response."""
    if args.raw_json:
        print(json.dumps(result, indent=2))
        return
        
    if "error" in result:
        print_error(f"Tool {tool_name} error: {result['error']}")
        return
        
    if tool_name == "convert_currency" and "conversion" in result:
        # Format currency conversion result
        print(f"{Fore.GREEN}💱 {Style.BRIGHT}{result['conversion']}{Style.RESET_ALL}")
        
        if args.verbose and "details" in result:
            details = result["details"]
            print(f"   Rate: {Fore.YELLOW}{details.get('rate', 'N/A')}{Style.RESET_ALL}")
            print(f"   Timestamp: {details.get('timestamp', 'N/A')}")
            
    elif tool_name == "get_flight" and "flight_info" in result:
        # Format flight information result
        print(f"{Fore.BLUE}✈️ {Style.BRIGHT}{result['flight_info']}{Style.RESET_ALL}")
        
        if args.verbose and "flight_details" in result:
            details = result["flight_details"]
            print(f"\n   {Fore.CYAN}Flight: {Style.BRIGHT}{details.get('airline', '')} {details.get('flight_number', '')}{Style.RESET_ALL}")
            print(f"   {Fore.CYAN}Status: {Style.BRIGHT}{details.get('status', 'Unknown')}{Style.RESET_ALL}")
            
            if "booking" in details:
                booking = details["booking"]
                print(f"   {Fore.YELLOW}Price: {Style.BRIGHT}{booking.get('total_price', 'N/A')} {booking.get('currency', '')}{Style.RESET_ALL}")
    else:
        # Generic pretty printing
        print(f"{Fore.WHITE}{json.dumps(result, indent=2)}{Style.RESET_ALL}")

# Print welcome message
print_header("MCP Professional Client")
print_info(f"Started at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# 1️⃣ Define MCP tools for LLM
tools = [
    {
        "type": "function",
        "function": {
            "name": "convert_currency",
            "description": "Convert an amount from one currency to another using Currency Server",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {"type": "number"},
                    "from_currency": {"type": "string"},
                    "to_currency": {"type": "string"}
                },
                "required": ["amount", "from_currency", "to_currency"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_flight",
            "description": "Get flight info using Flight Server",
            "parameters": {
                "type": "object",
                "properties": {
                    "origin": {"type": "string"},
                    "destination": {"type": "string"},
                    "date": {"type": "string"}
                },
                "required": ["origin", "destination", "date"]
            }
        }
    }
]

# 2️⃣ Call the actual tool server
def call_tool(name, args, verbose=False):
    try:
        if verbose:
            print_info(f"Calling tool '{name}' with args: {json.dumps(args)}")
            
        start_time = time.time()
        
        if name == "convert_currency":
            response = requests.post("http://localhost:8001/convert_currency", json=args, timeout=8)
        elif name == "get_flight":
            response = requests.post("http://localhost:8002/get_flight", json=args, timeout=8)
        else:
            return {"error": f"Unknown tool: {name}"}
            
        elapsed = time.time() - start_time
        
        if verbose:
            print_info(f"Tool '{name}' responded in {elapsed:.2f}s with status {response.status_code}")
            
        if response.status_code != 200:
            return {"error": f"Server returned HTTP {response.status_code}: {response.text}"}
            
        return response.json()
    except json.JSONDecodeError:
        return {"error": f"Invalid JSON response from {name} server"}
    except requests.exceptions.RequestException as e:
        # Return a structured error so the rest of the flow can continue
        return {"error": f"Tool server '{name}' unreachable: {str(e)}"}
    except Exception as e:
        return {"error": f"Unexpected error: {str(e)}"}

# 3️⃣ Handle user input dynamically
def get_user_query() -> str:
    """Get user query either from CLI args or interactively."""
    if args.query:
        return args.query
    elif args.interactive:
        print(f"\n{Fore.CYAN}Enter your query ({Fore.WHITE}type 'exit' to quit{Fore.CYAN}):{Style.RESET_ALL}")
        query = input(f"{Fore.GREEN}> {Style.RESET_ALL}")
        return query
    else:
        # Default query if no specific input mode is selected
        return "Convert 100 USD to INR and also give me flight info from DEL to BOM on 2025-10-05"
        
def create_messages_from_query(query: str) -> List[Dict[str, str]]:
    """Create message list from user query."""
    return [{"role": "user", "content": query}]
    
# Get user input or handle direct tool calls
user_query = None
tool_call_override = None

# Check for direct tool calls
if args.currency_convert:
    try:
        amount = float(args.currency_convert[0])
        from_curr = args.currency_convert[1]
        to_curr = args.currency_convert[2]
        tool_call_override = {
            "name": "convert_currency",
            "args": {"amount": amount, "from_currency": from_curr, "to_currency": to_curr}
        }
        print_info(f"Direct currency conversion: {amount} {from_curr} to {to_curr}")
    except ValueError:
        print_error(f"Invalid amount: {args.currency_convert[0]}. Please provide a number.")
        sys.exit(1)
elif args.flight_info:
    origin = args.flight_info[0]
    destination = args.flight_info[1]
    date = args.flight_info[2]
    tool_call_override = {
        "name": "get_flight",
        "args": {
            "origin": origin,
            "destination": destination,
            "date": date,
            "passengers": args.passengers,
            "class_type": args.class_type
        }
    }
    print_info(f"Direct flight lookup: {origin} to {destination} on {date}")
else:
    # Get regular query
    user_query = get_user_query()
    if args.interactive and user_query.lower() == 'exit':
        print_info("Exiting...")
        sys.exit(0)
        
# Create message list from user query if not doing direct tool call
user_input = create_messages_from_query(user_query) if user_query else []


def build_and_print_from_tool_results(tool_results):
    """Process tool results and print them in a professional format."""
    if not tool_results:
        print_info("No tool results available.")
        return
        
    print_subheader("Tool Results")
    
    for tr in tool_results:
        try:
            tool_name = tr.get("name", "unknown")
            content = json.loads(tr.get("content", "null"))
            
            # Print with nice formatting based on the tool
            print_tool_response(tool_name, content)
            
        except json.JSONDecodeError:
            # Handle non-JSON content
            content = tr.get("content")
            name = tr.get("name", "unknown")
            print(f"{Fore.YELLOW}{name}: {content}{Style.RESET_ALL}")
        except Exception as e:
            print_error(f"Error processing result: {str(e)}")


# Process according to operation mode
tool_results = []

# Direct tool call mode
if tool_call_override:
    print_subheader(f"Executing {tool_call_override['name']}")
    
    result = call_tool(
        tool_call_override['name'], 
        tool_call_override['args'],
        verbose=args.verbose
    )
    
    tool_results.append({
        "role": "tool", 
        "name": tool_call_override['name'], 
        "content": json.dumps(result)
    })
    
    build_and_print_from_tool_results(tool_results)

# Offline mode or no Groq client
elif args.offline or MCP_ALLOW_OFFLINE or client is None:
    if user_query:
        print_subheader(f"Processing query (offline mode): {Fore.YELLOW}\"{user_query}\"{Style.RESET_ALL}")
    else:
        print_subheader("Running in offline mode")
    
    # Use regex to try to extract parameters from the query
    # This is a simple heuristic when running offline - LLM would do better parsing
    currency_args = None
    flight_args = None
    
    if user_query:
        # Try to extract currency conversion
        currency_match = re.search(r'\b(?:convert|change)\s+(\d+(?:\.\d+)?)\s+([A-Z]{3})\s+(?:to|into)\s+([A-Z]{3})', 
                                  user_query, re.IGNORECASE)
        if currency_match:
            amount = float(currency_match.group(1))
            from_curr = currency_match.group(2).upper()
            to_curr = currency_match.group(3).upper()
            currency_args = {"amount": amount, "from_currency": from_curr, "to_currency": to_curr}
        
        # Try to extract flight information
        flight_match = re.search(r'\b(?:flight|flights)\s+(?:from|between)\s+([A-Z]{3})\s+(?:to|and)\s+([A-Z]{3})\s+(?:on|for)\s+(\d{4}-\d{2}-\d{2})', 
                               user_query, re.IGNORECASE)
        if flight_match:
            origin = flight_match.group(1).upper()
            destination = flight_match.group(2).upper()
            date = flight_match.group(3)
            flight_args = {"origin": origin, "destination": destination, "date": date, "passengers": 1}
    
    # Fallback to defaults if regex didn't extract anything
    if not currency_args:
        currency_args = {"amount": 100, "from_currency": "USD", "to_currency": "INR"}
        
    if not flight_args:
        flight_args = {"origin": "DEL", "destination": "BOM", "date": "2025-10-05"}

    # Call tools
    if args.verbose:
        print_info("Calling tools directly in offline mode...")
    
    res1 = call_tool("convert_currency", currency_args, verbose=args.verbose)
    tool_results.append({"role": "tool", "name": "convert_currency", "content": json.dumps(res1)})

    res2 = call_tool("get_flight", flight_args, verbose=args.verbose)
    tool_results.append({"role": "tool", "name": "get_flight", "content": json.dumps(res2)})

    build_and_print_from_tool_results(tool_results)
    
# Online mode with Groq
elif user_query:
    print_subheader(f"Sending to Groq LLM: {Fore.YELLOW}\"{user_query}\"{Style.RESET_ALL}")
    
    # 4️⃣ Ask LLM
    try:
        if args.verbose:
            print_info("Sending request to Groq API...")
            
        start_time = time.time()
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            tools=cast(Any, tools),
            messages=cast(Any, user_input)
        )
        elapsed = time.time() - start_time
        
        if args.verbose:
            print_info(f"Groq API responded in {elapsed:.2f}s")

        # 5️⃣ Check if LLM requested tool call
        assistant_message = response.choices[0].message
        tool_calls = assistant_message.tool_calls or []

        if tool_calls:
            print_subheader(f"LLM requested {len(tool_calls)} tool call(s)")
            
            for i, call in enumerate(tool_calls):
                tool_name = call.function.name
                args_dict = json.loads(call.function.arguments)
                
                print_info(f"Tool call {i+1}: {Fore.CYAN}{tool_name}{Style.RESET_ALL}")
                result = call_tool(tool_name, args_dict, verbose=args.verbose)
                
                tool_results.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "name": tool_name,
                    "content": json.dumps(result)
                })

            # 6️⃣ Send tool results back to LLM
            build_and_print_from_tool_results(tool_results)
        else:
            print_subheader("LLM Response (no tool calls)")
            print(f"{Fore.WHITE}{assistant_message.content}{Style.RESET_ALL}")
            
    except Exception as e:
        print_error(f"Error calling Groq API: {str(e)}")
        sys.exit(1)
else:
    print_error("No query provided and not in direct tool call mode.")
    print_info("Use --query 'your question' or --interactive mode")
    sys.exit(1)
    
# Print footer
print(f"\n{Fore.CYAN}{'─' * 80}{Style.RESET_ALL}")
print_info(f"Completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Handle interactive mode loop
if args.interactive and user_query and user_query.lower() != 'exit':
    while True:
        print("\n" + "─" * 40)
        query = input(f"{Fore.GREEN}> {Style.RESET_ALL}")
        
        if query.lower() == 'exit':
            print_info("Exiting...")
            break
            
        # Process the new query (recursive call would be cleaner in a real app)
        # Here we'll just set up a new user_input and re-run the main logic
        user_input = create_messages_from_query(query)
        print_subheader(f"Processing: {Fore.YELLOW}\"{query}\"{Style.RESET_ALL}")
        
        # Call appropriate mode handler (simplified for this example)
        if args.offline or MCP_ALLOW_OFFLINE or client is None:
            # Just directly call both tools with defaults (simplified)
            tool_results = []
            res1 = call_tool("convert_currency", {"amount": 100, "from_currency": "USD", "to_currency": "INR"}, verbose=args.verbose)
            tool_results.append({"role": "tool", "name": "convert_currency", "content": json.dumps(res1)})

            res2 = call_tool("get_flight", {"origin": "DEL", "destination": "BOM", "date": "2025-10-05"}, verbose=args.verbose)
            tool_results.append({"role": "tool", "name": "get_flight", "content": json.dumps(res2)})

            build_and_print_from_tool_results(tool_results)
        else:
            try:
                response = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    tools=cast(Any, tools),
                    messages=cast(Any, user_input)
                )
                
                assistant_message = response.choices[0].message
                tool_calls = assistant_message.tool_calls or []
                tool_results = []

                for call in tool_calls:
                    args_dict = json.loads(call.function.arguments)
                    result = call_tool(call.function.name, args_dict, verbose=args.verbose)
                    tool_results.append({
                        "role": "tool",
                        "tool_call_id": call.id,
                        "name": call.function.name,
                        "content": json.dumps(result)
                    })

                if tool_results:
                    build_and_print_from_tool_results(tool_results)
                else:
                    print(f"{Fore.WHITE}{assistant_message.content}{Style.RESET_ALL}")
            except Exception as e:
                print_error(f"Error: {str(e)}")

