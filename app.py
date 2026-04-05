
import os
import json
import csv
from flask import Flask, request, jsonify, render_template, send_from_directory, render_template_string
import boto3
from datetime import datetime
from flask_cors import CORS
from ftplib import FTP
import ssl

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Health check endpoint
@app.route('/health')
def health():
    return 'OK', 200

# Load S3 credentials from environment variables
S3_KEY = os.environ.get('FILEBASE_KEY')
S3_SECRET = os.environ.get('FILEBASE_SECRET')
S3_BUCKET = os.environ.get('FILEBASE_BUCKET', 'harford-accidents')
S3_ENDPOINT = 'https://s3.filebase.com'
LOG_FILE = 'accident_log.json'
REPORTS_FILE = 'accident_reports.txt'

# Helper to save a new report to txt file
def save_report_to_txt(lat, lng, date, time, desc):
    with open(REPORTS_FILE, 'a') as f:
        f.write(f"{lat}|{lng}|{date}|{time}|{desc}\n")
    # After saving, upload to FTP
    upload_to_ftp(REPORTS_FILE)

# FTP upload function
def upload_to_ftp(filename):
    try:
        ftp = FTP('ftp.geocities.ws')
        ftp.login(user='peakecoin', passwd='Peake410')
        with open(filename, 'rb') as f:
            # Store in the home directory, overwrite if exists
            ftp.storbinary(f'STOR {os.path.basename(filename)}', f)
        ftp.quit()
        print(f"Successfully uploaded {filename} to FTP")
    except Exception as e:
        print(f"FTP upload failed: {e}")

# Helper: load official crash data from CSV files AND txt file
def load_crash_data():
    crashes = []
    
    # Load from accident_reports.txt (pipe-delimited format)
    try:
        with open('accident_reports.txt', 'r') as f:
            for line in f:
                try:
                    lat, lng, date, time, desc = line.strip().split('|', 4)
                    crashes.append({
                        'lat': float(lat),
                        'lng': float(lng),
                        'type': 'official',
                        'report_number': desc.replace('Official Report ', ''),
                        'description': desc,
                        'date': date
                    })
                except Exception as e:
                    continue  # Skip malformed lines
    except FileNotFoundError:
        print("accident_reports.txt not found")
    
    # Also load directly from CSV files as backup
    try:
        with open('CrashMap_data.csv', 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row['Latitude (generated)'] and row['Longitude (generated)']:
                    crashes.append({
                        'lat': float(row['Latitude (generated)']),
                        'lng': float(row['Longitude (generated)']),
                        'type': 'official',
                        'report_number': row['Reportnumber'],
                        'description': f"Official Crash Report {row['Reportnumber']}",
                        'date': '2014-01-01'  # Default date since not in CSV
                    })
    except Exception as e:
        print(f"Error loading CrashMap_data.csv: {e}")
    
    # Load County_Reports_data.csv
    try:
        with open('County_Reports_data.csv', 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get('Crashdate'):
                    # These don't have coordinates, so we'll skip for now
                    # or you could geocode the road names
                    pass
    except Exception as e:
        print(f"Error loading County_Reports_data.csv: {e}")
    
    print(f"Loaded {len(crashes)} total crash records")
    return crashes

# Helper: upload file to Filebase and return IPFS CID
def upload_to_filebase(filename):
    s3 = boto3.client('s3',
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_KEY,
        aws_secret_access_key=S3_SECRET
    )
    s3.upload_file(filename, S3_BUCKET, filename)
    # Get the CID from the file's metadata
    obj = s3.head_object(Bucket=S3_BUCKET, Key=filename)
    return obj['Metadata'].get('ipfs-hash', 'Unknown')

@app.route('/')
def index():
    return jsonify({"message": "Harford County Accident API", "endpoints": ["/crashes", "/report", "/log", "/health"]})

# Remove the /map route since frontend will be on GeoCities
# @app.route('/map') - REMOVED

# Remove the /report_form route since frontend will handle this
# @app.route('/report_form') - REMOVED

@app.route('/report', methods=['POST'])
def report():
    data = request.json
    # Add timestamp
    data['timestamp'] = datetime.utcnow().isoformat()
    
    # Save to JSON log file
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'r') as f:
            log = json.load(f)
    else:
        log = []
    log.append(data)
    with open(LOG_FILE, 'w') as f:
        json.dump(log, f, indent=2)
    
    # Also save to txt file in pipe-delimited format
    lat = data.get('lat')
    lng = data.get('lng')
    date = data.get('date', '')
    time = data.get('time', '')
    desc = data.get('description', 'User-submitted report')
    
    if lat and lng:
        save_report_to_txt(lat, lng, date, time, desc)
    
    # Upload JSON to Filebase
    try:
        cid = upload_to_filebase(LOG_FILE)
    except Exception as e:
        print(f"Filebase upload failed: {e}")
        cid = "Upload failed"
    
    return jsonify({'status': 'ok', 'cid': cid, 'log_length': len(log)})

@app.route('/log')
def get_log():
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE) as f:
            return jsonify(json.load(f))
    return jsonify([])

@app.route('/crashes')
def get_all_crashes():
    """Return both user reports and official crash data"""
    all_crashes = []
    
    # Add user reports
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE) as f:
            user_reports = json.load(f)
            for report in user_reports:
                report['type'] = 'user_report'
                all_crashes.append(report)
    
    # Add official crash data
    official_crashes = load_crash_data()
    all_crashes.extend(official_crashes)
    
    return jsonify(all_crashes)

if __name__ == '__main__':
    # For development, run HTTP to avoid certificate issues
    # For production, use proper SSL certificates
    print("Starting HTTP server on port 5000...")
    app.run(host='0.0.0.0', port=5000, debug=True)
