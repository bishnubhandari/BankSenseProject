#!/usr/bin/env python3
"""
Script to add NIC Asia Bank and trigger scraping
Run this when the full backend is running
"""

import requests
import json
import time

BASE_URL = "http://localhost:8000"

def add_nic_asia_bank():
    """Add NIC Asia Bank to the database"""
    print("🏦 Adding NIC Asia Bank...")
    
    bank_data = {
        "name": "NIC Asia Bank",
        "slug": "nic-asia",
        "website_url": "https://www.nicasiabank.com",
        "theme_color": "#1E40AF",
        "is_active": True
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/admin/banks",
            json=bank_data,
            timeout=10
        )
        
        if response.status_code in [200, 201]:
            bank = response.json()
            print(f"✅ Successfully added/found: {bank['name']}")
            print(f"   ID: {bank['id']}")
            print(f"   Slug: {bank['slug']}")
            print(f"   Website: {bank['website_url']}")
            return bank['id']
        elif response.status_code == 400 and "already exists" in response.text:
            print(f"ℹ️  Bank already exists. Fetching details...")
            # Fetch existing bank
            get_response = requests.get(f"{BASE_URL}/api/banks/nic-asia")
            if get_response.status_code == 200:
                bank = get_response.json()
                print(f"✅ Found existing bank: {bank['name']}")
                print(f"   ID: {bank['id']}")
                return bank['id']
            else:
                print(f"❌ Failed to fetch existing bank: {get_response.status_code}")
                return None
        else:
            print(f"❌ Failed to add bank: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except requests.exceptions.ConnectionError:
        print("❌ Error: Cannot connect to backend at http://localhost:8000")
        print("   Make sure the full backend is running!")
        return None
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return None

def trigger_scraping(bank_id):
    """Trigger web scraping for the bank"""
    print(f"\n🕷️  Triggering scraping for bank ID {bank_id}...")
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/scraping/admin/scrape/{bank_id}",
            timeout=10
        )
        
        if response.status_code == 200:
            job = response.json()
            print(f"✅ Scraping job started!")
            print(f"   Job ID: {job['id']}")
            print(f"   Status: {job['status']}")
            return job['id']
        else:
            print(f"❌ Failed to start scraping: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return None

def monitor_scraping(job_id):
    """Monitor scraping progress"""
    print(f"\n📊 Monitoring scraping progress...")
    print("   (Press Ctrl+C to stop monitoring)\n")
    
    try:
        while True:
            response = requests.get(
                f"{BASE_URL}/api/scraping/admin/jobs/{job_id}",
                timeout=10
            )
            
            if response.status_code == 200:
                job = response.json()
                status = job['status']
                
                if status == 'running':
                    print(f"⏳ Status: Running... (checking again in 5s)")
                elif status == 'completed':
                    print(f"\n✅ Scraping completed successfully!")
                    print(f"   Pages scraped: {job.get('pages_scraped', 'N/A')}")
                    print(f"   PDFs processed: {job.get('pdfs_processed', 'N/A')}")
                    print(f"   Completed at: {job.get('completed_at', 'N/A')}")
                    break
                elif status == 'failed':
                    print(f"\n❌ Scraping failed!")
                    print(f"   Error: {job.get('error', 'Unknown error')}")
                    break
                else:
                    print(f"⚠️  Unknown status: {status}")
                    break
            else:
                print(f"❌ Failed to get job status: {response.status_code}")
                break
            
            time.sleep(5)
            
    except KeyboardInterrupt:
        print("\n\n⏸️  Monitoring stopped (scraping continues in background)")
    except Exception as e:
        print(f"\n❌ Error monitoring: {str(e)}")

def main():
    print("=" * 60)
    print("  NIC Asia Bank - Web Scraping Script")
    print("=" * 60)
    print()
    
    # Step 1: Add bank
    bank_id = add_nic_asia_bank()
    
    if not bank_id:
        print("\n⚠️  Could not add bank. Exiting.")
        return
    
    # Step 2: Trigger scraping
    job_id = trigger_scraping(bank_id)
    
    if not job_id:
        print("\n⚠️  Could not start scraping. Exiting.")
        return
    
    # Step 3: Monitor progress
    monitor_scraping(job_id)
    
    print("\n" + "=" * 60)
    print("  Next Steps:")
    print("=" * 60)
    print("  1. Test the chatbot at: http://localhost:3000/bank/nic-asia")
    print("  2. Ask questions about NIC Asia Bank products")
    print("  3. Check scraped content via API:")
    print(f"     curl http://localhost:8000/api/scraping/admin/content/{bank_id}")
    print()

if __name__ == "__main__":
    main()
