import requests
import json

# Add NIC Asia Bank
bank_data = {
    "name": "NIC Asia Bank",
    "slug": "nic-asia",
    "website_url": "https://www.nicasiabank.com",
    "theme_color": "#1E40AF",
    "is_active": True
}

print("🏦 Adding NIC Asia Bank to database...")
response = requests.post(
    "http://localhost:8000/api/admin/banks",
    json=bank_data
)

if response.status_code == 200:
    bank = response.json()
    print(f"✅ Successfully added: {bank['name']} (ID: {bank['id']})")
    print(f"   Slug: {bank['slug']}")
    print(f"   Website: {bank['website_url']}")
    print(f"   Theme: {bank['theme_color']}")
    
    # Trigger scraping
    bank_id = bank['id']
    print(f"\n🕷️  Triggering scraping for {bank['name']}...")
    scrape_response = requests.post(
        f"http://localhost:8000/api/scraping/admin/scrape/{bank_id}"
    )
    
    if scrape_response.status_code == 200:
        job = scrape_response.json()
        print(f"✅ Scraping job started: {job['id']}")
        print(f"   Status: {job['status']}")
        print("\n📊 Monitor progress in the backend logs...")
    else:
        print(f"❌ Failed to start scraping: {scrape_response.text}")
else:
    print(f"❌ Failed to add bank: {response.text}")
