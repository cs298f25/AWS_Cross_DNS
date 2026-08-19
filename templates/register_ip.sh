#!/bin/bash
#
# Register this machine's public IP as a hostname under moraviancs.click.
#
# Usage (on the instance):
#   curl -fsSL {{ api_url }}/register_ip.sh -o register_ip.sh
#   chmod +x register_ip.sh
#   ./register_ip.sh
#
# The script loads PREFIX and TOKEN from .env if present, and prompts
# for anything still missing. Leave PREFIX blank for your primary
# hostname (username.moraviancs.click).
#
# Do not put your token in this file. Keep it in .env or paste it
# when asked. Never commit .env.

API_URL="{{ api_url }}"

if [ -f .env ]; then
    # shellcheck disable=SC1091
    source .env
fi

if [ -z "${PREFIX+x}" ]; then
    read -r -p "Prefix (leave blank for your primary hostname): " PREFIX
fi

if [ -z "$TOKEN" ]; then
    read -r -p "Enter your bearer token: " TOKEN
fi

if [ -z "$TOKEN" ]; then
    echo "ERROR: TOKEN is required" >&2
    exit 1
fi

echo "Retrieving public IP address..."
PUBLIC_IP=$(curl -s --max-time 5 http://checkip.amazonaws.com | tr -d '[:space:]')

if [ -z "$PUBLIC_IP" ]; then
    echo "ERROR: Could not determine public IP address" >&2
    exit 1
fi

echo "Public IP: $PUBLIC_IP"

RESPONSE=$(curl -sS -w "\n%{http_code}" -X POST "$API_URL/api/ip" \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"prefix\":\"$PREFIX\",\"ip_address\":\"$PUBLIC_IP\"}")

HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | sed '$d')

if [ "$HTTP_CODE" -eq 200 ]; then
    echo "SUCCESS: $BODY"
    exit 0
fi

echo "ERROR: Registration failed (HTTP $HTTP_CODE)" >&2
if [ -n "$BODY" ]; then
    echo "$BODY"
fi
exit 1
