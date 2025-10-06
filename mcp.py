#!/usr/bin/env python
"""
MCP - Model Tool Calling Platform
Professional CLI interface for managing MCP services and client
"""
import os
import sys
import argparse
import subprocess
import time
import socket
from datetime import datetime
import signal
import json
from pathlib import Path

# Try to import colorama for colored output
try:
    from colorama import init, Fore, Back, Style
    init(autoreset=True)
except ImportError:
    # Create dummy color constants if colorama isn't available
    class DummyStyle:
        def __getattr__(self, _):
            return ""
    Fore = Style = Back = DummyStyle()

# Constants
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
SERVERS = {
    "currency": {
        "port": 8001,
        "dir": os.path.join(PROJECT_ROOT, "servers", "currency_server"),
        "start_cmd": ["uvicorn", "main:app", "--port", "8001"],
        "description": "Currency conversion service"
    },
    "flight": {
        "port": 8002, 
        "dir": os.path.join(PROJECT_ROOT, "servers", "flight_server"),
        "start_cmd": ["uvicorn", "main:app", "--port", "8002"],
        "description": "Flight information service"
    }
}

# Helper functions
def print_header(text):
    """Print a colorful header."""
    width = min(80, max(50, len(text) + 10))
    print(f"\n{Fore.CYAN}{Style.BRIGHT}{'-' * width}")
    print(f"{Fore.CYAN}{Style.BRIGHT}| {Fore.WHITE}{text}")
    print(f"{Fore.CYAN}{Style.BRIGHT}{'-' * width}{Style.RESET_ALL}")
    
def print_success(text):
    """Print a success message."""
    print(f"{Fore.GREEN}{Style.BRIGHT}✓ {text}{Style.RESET_ALL}")
    
def print_error(text):
    """Print an error message."""
    print(f"{Fore.RED}{Style.BRIGHT}✗ {text}{Style.RESET_ALL}")
    
def print_info(text):
    """Print an informational message."""
    print(f"{Fore.YELLOW}ℹ {text}{Style.RESET_ALL}")

def is_port_in_use(port):
    """Check if a port is already in use."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

def ensure_venv_activated():
    """Ensure we're running in a venv with all dependencies."""
    if not hasattr(sys, 'real_prefix') and not (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print_error("Virtual environment not activated!")
        print_info("Please activate the virtual environment first:")
        print(f"  {Fore.WHITE}.venv\\Scripts\\Activate.ps1{Style.RESET_ALL} (Windows PowerShell)")
        print(f"  {Fore.WHITE}source .venv/bin/activate{Style.RESET_ALL} (Linux/Mac)")
        sys.exit(1)
        
    # Check if essential packages are installed
    try:
        import requests
        import fastapi
    except ImportError as e:
        print_error(f"Missing dependencies: {e}")
        print_info("Please install required packages:")
        print(f"  {Fore.WHITE}pip install -r servers/currency_server/requirements.txt")
        print(f"  {Fore.WHITE}pip install -r servers/flight_server/requirements.txt")
        print(f"  {Fore.WHITE}pip install -r mcp_client/requirements.txt")
        sys.exit(1)

def start_server(server_name):
    """Start a server process."""
    if server_name not in SERVERS:
        print_error(f"Unknown server: {server_name}")
        return False
        
    server_info = SERVERS[server_name]
    port = server_info["port"]
    
    # Check if server is already running
    if is_port_in_use(port):
        print_info(f"Server {server_name} is already running on port {port}")
        return True
        
    try:
        print_info(f"Starting {server_name} server on port {port}...")
        
        # Create a log directory if it doesn't exist
        log_dir = os.path.join(PROJECT_ROOT, "logs")
        os.makedirs(log_dir, exist_ok=True)
        
        # Open log file
        log_file = os.path.join(log_dir, f"{server_name}_server_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
        log_fh = open(log_file, "w")
        
        # Start the server process
        process = subprocess.Popen(
            server_info["start_cmd"],
            cwd=server_info["dir"],
            stdout=log_fh,
            stderr=subprocess.STDOUT,
            text=True
        )
        
        # Wait a bit for the server to start
        time.sleep(2)
        
        # Check if process is still running
        if process.poll() is None:
            print_success(f"{server_name} server started successfully (logs: {log_file})")
            return True
        else:
            print_error(f"{server_name} server failed to start. Check logs: {log_file}")
            return False
    except Exception as e:
        print_error(f"Error starting {server_name} server: {e}")
        return False

def run_smoke_test():
    """Run the smoke test script."""
    try:
        print_info("Running smoke tests...")
        test_script = os.path.join(PROJECT_ROOT, "scripts", "test_mcp.py")
        subprocess.run([sys.executable, test_script], check=True)
        return True
    except subprocess.CalledProcessError:
        print_error("Smoke tests failed")
        return False
    except Exception as e:
        print_error(f"Error running smoke tests: {e}")
        return False

def run_client(client_args=None):
    """Run the client with the given arguments."""
    try:
        print_info("Starting MCP client...")
        client_script = os.path.join(PROJECT_ROOT, "mcp_client", "client.py")
        
        cmd = [sys.executable, client_script]
        if client_args:
            cmd.extend(client_args)
            
        subprocess.run(cmd, check=True)
        return True
    except subprocess.CalledProcessError:
        print_error("Client execution failed")
        return False
    except Exception as e:
        print_error(f"Error running client: {e}")
        return False

def check_server_status(server_name):
    """Check if a server is running and responding."""
    if server_name not in SERVERS:
        print_error(f"Unknown server: {server_name}")
        return False
        
    server_info = SERVERS[server_name]
    port = server_info["port"]
    
    # Check if port is in use
    if not is_port_in_use(port):
        print_error(f"{server_name} server is not running on port {port}")
        return False
    
    # Try to connect to the server's health endpoint
    try:
        import requests
        url = f"http://localhost:{port}/"
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            print_success(f"{server_name} server is running and responding on port {port}")
            return True
        else:
            print_error(f"{server_name} server returned status code {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Error checking {server_name} server status: {e}")
        return False

def main():
    """Main function."""
    # Create argument parser
    parser = argparse.ArgumentParser(
        description="MCP - Professional Model Tool Calling Platform",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python mcp.py start-all
  python mcp.py start-server currency
  python mcp.py client --query "Convert 100 USD to EUR"
  python mcp.py client --interactive
  python mcp.py status
  python mcp.py test
        """
    )
    
    # Add subcommands
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # start-all command
    start_all_parser = subparsers.add_parser("start-all", help="Start all servers and run smoke test")
    
    # start-server command
    start_server_parser = subparsers.add_parser("start-server", help="Start a specific server")
    start_server_parser.add_argument("server", choices=SERVERS.keys(), help="Server to start")
    
    # status command
    status_parser = subparsers.add_parser("status", help="Check status of all servers")
    
    # test command
    test_parser = subparsers.add_parser("test", help="Run smoke tests")
    
    # client command (pass through to client.py)
    client_parser = subparsers.add_parser("client", help="Run the MCP client")
    client_parser.add_argument("client_args", nargs=argparse.REMAINDER, help="Arguments to pass to client.py")
    
    # Parse arguments
    args = parser.parse_args()
    
    # Print welcome message
    print_header("MCP - Model Tool Calling Platform")
    
    # Ensure virtual environment is activated
    ensure_venv_activated()
    
    # Process commands
    if args.command == "start-all":
        # Start all servers
        servers_started = []
        for server_name in SERVERS:
            if start_server(server_name):
                servers_started.append(server_name)
                
        if len(servers_started) == len(SERVERS):
            print_success("All servers started successfully")
            
            # Run smoke test
            run_smoke_test()
        else:
            print_error("Some servers failed to start")
            
    elif args.command == "start-server":
        # Start specific server
        start_server(args.server)
        
    elif args.command == "status":
        # Check status of all servers
        all_running = True
        for server_name in SERVERS:
            if not check_server_status(server_name):
                all_running = False
                
        if all_running:
            print_success("All servers are running")
        else:
            print_error("Some servers are not running")
            
    elif args.command == "test":
        # Run smoke test
        run_smoke_test()
        
    elif args.command == "client":
        # Make sure servers are running
        servers_ok = True
        for server_name in SERVERS:
            if not is_port_in_use(SERVERS[server_name]["port"]):
                print_error(f"{server_name} server is not running. Start it first with 'python mcp.py start-server {server_name}'")
                servers_ok = False
                
        if servers_ok:
            # Run client
            run_client(args.client_args)
    else:
        # No command specified
        parser.print_help()

if __name__ == "__main__":
    # Handle keyboard interrupt
    try:
        main()
    except KeyboardInterrupt:
        print_info("\nOperation canceled by user")
        sys.exit(0)