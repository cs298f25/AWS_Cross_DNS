#!/bin/bash
#
# Register EC2 instance public IP with DNS subdomain service
#
# Usage:
#   ./register_ip.sh
#   or set variables at the top of this script
#

# Configuration - set these values or leave blank to be prompted
USERNAME=""
TOKEN=""
LABEL=""
API_URL="http://localhost:8000"  # Change this to your API server URL

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to get public IP from EC2 metadata service
get_public_ip() {
    # Try EC2 instance metadata service first (most reliable)
    if curl -s --max-time 2 http://169.254.169.254/latest/meta-data/public-ipv4 > /dev/null 2>&1; then
        curl -s --max-time 2 http://169.254.169.254/latest/meta-data/public-ipv4
        return
    fi
    
    # Fallback to external service if not on EC2
    curl -s --max-time 5 https://api.ipify.org || curl -s --max-time 5 https://ifconfig.me
}

# Prompt for values if not set
if [ -z "$USERNAME" ]; then
    read -p "Enter your username: " USERNAME
fi

if [ -z "$TOKEN" ]; then
    read -p "Enter your bearer token: " TOKEN
fi

if [ -z "$LABEL" ]; then
    read -p "Enter subdomain label (e.g., 'web', 'app', 'db'): " LABEL
fi

# Validate inputs
if [ -z "$USERNAME" ] || [ -z "$TOKEN" ] || [ -z "$LABEL" ]; then
    echo -e "${RED}ERROR: Username, token, and label are all required${NC}" >&2
    exit 1
fi

# Get public IP
echo "Retrieving public IP address..."
PUBLIC_IP=$(get_public_ip)

if [ -z "$PUBLIC_IP" ]; then
    echo -e "${RED}ERROR: Could not determine public IP address${NC}" >&2
    exit 1
fi

echo "Public IP: $PUBLIC_IP"
echo "Registering subdomain: ${USERNAME}${LABEL}..."

# Make API call
RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "$API_URL/setip" \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"name\":\"$USERNAME\",\"label\":\"$LABEL\",\"ipAddress\":\"$PUBLIC_IP\"}")

# Extract HTTP status code (last line)
HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
# Extract response body (all but last line)
BODY=$(echo "$RESPONSE" | sed '$d')

# Check result
if [ "$HTTP_CODE" -eq 200 ]; then
    echo -e "${GREEN}SUCCESS: Subdomain ${USERNAME}${LABEL} registered with IP $PUBLIC_IP${NC}"
    exit 0
else
    echo -e "${RED}ERROR: Registration failed (HTTP $HTTP_CODE)${NC}" >&2
    if [ -n "$BODY" ]; then
        echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
    fi
    exit 1
fi

