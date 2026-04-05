#!/bin/bash
# Generate self-signed SSL certificate for HTTPS server

echo "Generating self-signed SSL certificate..."

openssl req -x509 -newkey rsa:4096 -nodes -out cert.pem -keyout key.pem -days 365 \
    -subj "/C=US/ST=MD/L=Harford/O=PeakeCoin/OU=IT/CN=74.208.146.37"

echo "SSL certificate generated:"
echo "- cert.pem (certificate)"
echo "- key.pem (private key)"
echo ""
echo "Note: This is a self-signed certificate for development."
echo "For production, use a proper SSL certificate from a CA."
