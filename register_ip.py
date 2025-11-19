#!/usr/bin/env python3
"""
Register EC2 instance public IP with DNS subdomain service.

Usage:
    python register_ip.py
    or set variables at the top of this script
"""

import json
import os
import sys
import urllib.request
import urllib.error
import urllib.parse

# Configuration - set these values or leave as None to be prompted
USERNAME = os.environ.get("DNS_USERNAME", "")
TOKEN = os.environ.get("DNS_TOKEN", "")
LABEL = os.environ.get("DNS_LABEL", "")
API_URL = os.environ.get("DNS_API_URL", "http://localhost:8000")

# Colors for terminal output
class Colors:
    RED = "\033[0;31m"
    GREEN = "\033[0;32m"
    YELLOW = "\033[1;33m"
    NC = "\033[0m"  # No Color


def get_public_ip():
    """Get the public IP address of the EC2 instance."""
    # Try EC2 instance metadata service first (most reliable)
    try:
        req = urllib.request.Request(
            "http://169.254.169.254/latest/meta-data/public-ipv4",
            headers={"User-Agent": "EC2-Metadata-Script"}
        )
        with urllib.request.urlopen(req, timeout=2) as response:
            ip = response.read().decode("utf-8").strip()
            if ip:
                return ip
    except (urllib.error.URLError, TimeoutError):
        pass
    
    # Fallback to external services if not on EC2
    services = [
        "https://api.ipify.org",
        "https://ifconfig.me",
        "https://icanhazip.com",
    ]
    
    for service in services:
        try:
            with urllib.request.urlopen(service, timeout=5) as response:
                ip = response.read().decode("utf-8").strip()
                if ip:
                    return ip
        except (urllib.error.URLError, TimeoutError):
            continue
    
    return None


def register_ip(username, token, label, ip_address, api_url):
    """Register the IP address with the DNS service."""
    url = f"{api_url}/setip"
    data = json.dumps({
        "name": username,
        "label": label,
        "ipAddress": ip_address,
    }).encode("utf-8")
    
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            status_code = response.getcode()
            if status_code == 200:
                return True, None, status_code
            else:
                body = response.read().decode("utf-8")
                return False, body, status_code
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        return False, body, e.code
    except urllib.error.URLError as e:
        return False, str(e), None


def main():
    global USERNAME, TOKEN, LABEL
    
    # Prompt for values if not set
    if not USERNAME:
        USERNAME = input("Enter your username: ").strip()
    
    if not TOKEN:
        TOKEN = input("Enter your bearer token: ").strip()
    
    if not LABEL:
        LABEL = input("Enter subdomain label (e.g., 'web', 'app', 'db'): ").strip()
    
    # Validate inputs
    if not all([USERNAME, TOKEN, LABEL]):
        print(f"{Colors.RED}ERROR: Username, token, and label are all required{Colors.NC}", file=sys.stderr)
        sys.exit(1)
    
    # Get public IP
    print("Retrieving public IP address...")
    public_ip = get_public_ip()
    
    if not public_ip:
        print(f"{Colors.RED}ERROR: Could not determine public IP address{Colors.NC}", file=sys.stderr)
        sys.exit(1)
    
    print(f"Public IP: {public_ip}")
    print(f"Registering subdomain: {USERNAME}{LABEL}...")
    
    # Register IP
    success, error_msg, status_code = register_ip(USERNAME, TOKEN, LABEL, public_ip, API_URL)
    
    if success:
        print(f"{Colors.GREEN}SUCCESS: Subdomain {USERNAME}{LABEL} registered with IP {public_ip}{Colors.NC}")
        sys.exit(0)
    else:
        print(f"{Colors.RED}ERROR: Registration failed", end="", file=sys.stderr)
        if status_code:
            print(f" (HTTP {status_code})", end="", file=sys.stderr)
        print(f"{Colors.NC}", file=sys.stderr)
        
        if error_msg:
            try:
                error_json = json.loads(error_msg)
                if "message" in error_json:
                    print(f"  {error_json['message']}", file=sys.stderr)
                else:
                    print(f"  {error_msg}", file=sys.stderr)
            except json.JSONDecodeError:
                print(f"  {error_msg}", file=sys.stderr)
        
        sys.exit(1)


if __name__ == "__main__":
    main()

