# Generate self-signed SSL certificate for HTTPS server (Windows PowerShell)

Write-Host "Generating self-signed SSL certificate..." -ForegroundColor Green

# Check if OpenSSL is available
try {
    openssl version
    Write-Host "OpenSSL found, generating certificate..." -ForegroundColor Green
    
    openssl req -x509 -newkey rsa:4096 -nodes -out cert.pem -keyout key.pem -days 365 -subj "/C=US/ST=MD/L=Harford/O=PeakeCoin/OU=IT/CN=74.208.146.37"
    
    Write-Host "SSL certificate generated:" -ForegroundColor Green
    Write-Host "- cert.pem (certificate)" -ForegroundColor Yellow
    Write-Host "- key.pem (private key)" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Note: This is a self-signed certificate for development." -ForegroundColor Cyan
    Write-Host "For production, use a proper SSL certificate from a CA." -ForegroundColor Cyan
}
catch {
    Write-Host "OpenSSL not found. Please install OpenSSL or use the automatic generation in the Flask app." -ForegroundColor Red
    Write-Host "The Flask app will attempt to generate certificates automatically." -ForegroundColor Yellow
}
