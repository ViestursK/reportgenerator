#!/usr/bin/env python3
"""
Weekly Trustpilot Automation
Scrapes brands, generates reports, uploads to Google Drive
"""

import os
import sys
import json
from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime
import subprocess

# Import from existing scripts
sys.path.insert(0, str(Path(__file__).parent))

# Load environment variables
load_dotenv()

BRANDS = os.getenv('BRANDS', '').split(',')
MAX_PAGES = int(os.getenv('MAX_PAGES', 10))
GDRIVE_FOLDER_ID = os.getenv('GOOGLE_DRIVE_FOLDER_ID', '').split('?')[0].strip()  # Remove URL parameters

# Install dependencies if needed
def install_requirements():
    """Install required packages"""
    required = ['python-dotenv', 'requests', 'pillow', 'playwright', 'google-auth', 'google-auth-oauthlib', 'google-api-python-client']
    
    for package in required:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            print(f"Installing {package}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package, "--break-system-packages"])

install_requirements()

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
import pickle
import os.path

SCOPES = ['https://www.googleapis.com/auth/drive.file']

def get_gdrive_credentials():
    """Get Google Drive credentials using OAuth"""
    creds = None
    
    # Check for saved credentials
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
    
    # If no valid credentials, authenticate
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists('credentials.json'):
                print("\n[!] No credentials.json found!")
                print("    1. Go to: https://console.cloud.google.com/apis/credentials")
                print("    2. Create OAuth 2.0 Client ID (Desktop app)")
                print("    3. Download JSON and save as 'credentials.json'")
                print("    4. Run script again\n")
                return None
            
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save credentials for next run
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)
    
    return creds

def upload_to_gdrive(file_path, folder_id):
    """Upload file to Google Drive"""
    try:
        creds = get_gdrive_credentials()
        if not creds:
            return None
        
        service = build('drive', 'v3', credentials=creds)
        
        file_metadata = {
            'name': Path(file_path).name,
            'parents': [folder_id] if folder_id else []
        }
        
        media = MediaFileUpload(file_path, mimetype='application/pdf')
        file = service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id, webViewLink'
        ).execute()
        
        print(f"    ✓ Uploaded to Google Drive: {file.get('webViewLink')}")
        return file.get('id')
    
    except Exception as e:
        print(f"    [!] Google Drive upload failed: {e}")
        return None

def scrape_brand(brand_domain, max_pages):
    """Run scraper for a single brand"""
    import scraper
    
    print(f"\n{'='*70}")
    print(f"Processing: {brand_domain}")
    print(f"{'='*70}")
    
    # Run scraper
    data = scraper.scrape_brand(brand_domain, max_pages)
    
    if not data:
        print(f"[!] Failed to scrape {brand_domain}")
        return None
    
    # Save JSON
    safe_name = brand_domain.replace(".", "_")
    json_file = f"trustpilot_{safe_name}_data.json"
    
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    return json_file

def generate_report(json_file):
    """Generate HTML and PDF report"""
    import generate_report
    
    # Determine output filenames
    prefix = Path(json_file).stem.replace('trustpilot_', '').replace('_data', '')
    html_file = f"{prefix}_report.html"
    pdf_file = f"{prefix}_report.pdf"
    
    # Generate report
    data = generate_report.optimize_json_data(json_file)
    generate_report.generate_html(data, 'report_template.html', html_file)
    generate_report.convert_to_pdf(html_file, pdf_file)
    
    return pdf_file

def main():
    print("\n" + "="*70)
    print("WEEKLY TRUSTPILOT AUTOMATION")
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("="*70)
    
    if not BRANDS or BRANDS == ['']:
        print("[!] No brands found in .env file")
        return
    
    print(f"\nBrands to process: {len(BRANDS)}")
    for brand in BRANDS:
        print(f"  - {brand}")
    
    results = []
    
    for brand in BRANDS:
        brand = brand.strip()
        if not brand:
            continue
        
        try:
            # Scrape
            json_file = scrape_brand(brand, MAX_PAGES)
            if not json_file:
                continue
            
            # Generate report
            pdf_file = generate_report(json_file)
            
            # Upload to Google Drive
            if GDRIVE_FOLDER_ID and pdf_file:
                file_id = upload_to_gdrive(pdf_file, GDRIVE_FOLDER_ID)
                results.append({
                    'brand': brand,
                    'pdf': pdf_file,
                    'gdrive_id': file_id,
                    'success': bool(file_id)
                })
            else:
                results.append({
                    'brand': brand,
                    'pdf': pdf_file,
                    'success': True
                })
        
        except Exception as e:
            print(f"\n[!] Error processing {brand}: {e}")
            results.append({
                'brand': brand,
                'success': False,
                'error': str(e)
            })
    
    # Summary
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    
    successful = sum(1 for r in results if r['success'])
    print(f"\nProcessed: {len(results)} brands")
    print(f"Successful: {successful}")
    print(f"Failed: {len(results) - successful}")
    
    print("\nDetails:")
    for r in results:
        status = "✓" if r['success'] else "✗"
        print(f"  {status} {r['brand']}")
        if r.get('pdf'):
            print(f"    PDF: {r['pdf']}")
    
    print("\n" + "="*70 + "\n")

if __name__ == "__main__":
    main()