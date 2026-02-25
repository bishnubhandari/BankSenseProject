# Adding Banks and Triggering Scraping in BankSense

## 🎯 Quick Guide

### Current Demo Version

The demo version you're running uses mock data. To add banks and enable scraping, you'll need the full version with:
- Python 3.11 (not 3.13)
- PostgreSQL database
- All dependencies installed

### How to Add a Bank (Demo Version)

**Step 1: Access Admin Portal**
- Navigate to: http://localhost:3000/admin
- You'll see a list of existing banks

**Step 2: Click "Add Bank" Button**
- Fill in the form:
  - **Bank Name**: e.g., "Sanima Bank"
  - **Slug**: e.g., "sanima" (lowercase, no spaces)
  - **Website URL**: e.g., "https://www.sanimabank.com"
  - **Theme Color**: Pick a color using the color picker
  - **Status**: Active/Inactive

**Step 3: Upload Logo (Optional)**
- After creating the bank, click the upload button
- Select a PNG/JPG/SVG file

**Step 4: Trigger Scraping**
- Click the refresh icon (🔄) next to the bank
- This starts a background scraping job

---

## 🔧 For Full Version (With Real Scraping)

### Prerequisites

```bash
# 1. Install Python 3.11
brew install python@3.11

# 2. Set up PostgreSQL
brew install postgresql@15
brew services start postgresql@15

# 3. Create database
createdb banksense
```

### Setup Backend

```bash
cd /Users/bishnubhandari/Documents/Code/Bankify/backend

# Create virtual environment with Python 3.11
python3.11 -m venv venv
source venv/bin/activate

# Install all dependencies
pip install -r requirements.txt

# Install Playwright browsers for dynamic scraping
playwright install chromium

# Configure environment
cp ../.env.example .env
# Edit .env and set:
# - DATABASE_URL
# - LLM_PROVIDER (openai, gemini, or ollama)
# - API keys if using cloud LLM

# Run migrations (create tables)
python -c "from app.database import init_db; init_db()"

# Start backend
uvicorn app.main:app --reload
```

### Add Bank via Admin Portal

1. **Go to Admin**: http://localhost:3000/admin

2. **Click "Add Bank"**

3. **Fill in Details**:
   ```
   Name: Sanima Bank
   Slug: sanima
   Website: https://www.sanimabank.com
   Theme Color: #2563EB
   Status: Active
   ```

4. **Click "Create Bank"**

5. **Upload Logo** (optional):
   - Click upload icon
   - Select bank logo image

6. **Trigger Scraping**:
   - Click the refresh icon (🔄)
   - Backend will:
     - Scrape the bank's website
     - Extract text from pages
     - Download and process PDFs
     - Generate embeddings
     - Store in ChromaDB vector database

### Monitor Scraping Progress

```bash
# View backend logs
# You'll see output like:
# Scraping Sanima Bank website: https://www.sanimabank.com
# Looking for PDFs on Sanima Bank website...
# ✅ Scraping completed for Sanima Bank: 5 pages, 3 PDFs
```

Or check via API:
- **Job Status**: http://localhost:8000/api/scraping/admin/jobs
- **Scraped Content**: http://localhost:8000/api/scraping/admin/content/{bank_id}

---

## 📝 Adding Banks Programmatically

### Using cURL

```bash
# Add a new bank
curl -X POST http://localhost:8000/api/admin/banks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Sanima Bank",
    "slug": "sanima",
    "website_url": "https://www.sanimabank.com",
    "theme_color": "#2563EB",
    "is_active": true
  }'

# Trigger scraping (replace {bank_id} with actual ID)
curl -X POST http://localhost:8000/api/scraping/admin/scrape/{bank_id}
```

### Using Python

```python
import requests

# Add bank
response = requests.post(
    "http://localhost:8000/api/admin/banks",
    json={
        "name": "Sanima Bank",
        "slug": "sanima",
        "website_url": "https://www.sanimabank.com",
        "theme_color": "#2563EB",
        "is_active": True
    }
)
bank = response.json()
print(f"Created bank: {bank['name']} (ID: {bank['id']})")

# Trigger scraping
scrape_response = requests.post(
    f"http://localhost:8000/api/scraping/admin/scrape/{bank['id']}"
)
job = scrape_response.json()
print(f"Scraping job started: {job['id']}")
```

---

## 🕷️ How Scraping Works

### 1. **Web Scraping**
- Uses **BeautifulSoup** for static HTML
- Uses **Playwright** for JavaScript-heavy sites
- Extracts main content, removes navigation/footer
- Finds all internal links

### 2. **PDF Processing**
- Detects PDF links on pages
- Downloads PDFs
- Extracts text using **PyPDF2** and **pdfplumber**
- Handles multi-page documents

### 3. **Text Processing**
- Cleans extracted text
- Chunks into 1000-character segments with 200-char overlap
- Generates embeddings using OpenAI or local model

### 4. **Vector Storage**
- Stores in **ChromaDB** vector database
- Creates two collections:
  - `bank_{slug}` - Individual bank data
  - `all_banks` - Combined for comparison

### 5. **RAG Integration**
- When user asks a question:
  - Query is embedded
  - Semantic search finds relevant chunks
  - Context is sent to LLM
  - LLM generates response with sources

---

## 🎨 Customization Options

### Scraping Configuration

Edit `.env`:
```bash
SCRAPING_DELAY=2          # Seconds between requests
MAX_CONCURRENT_SCRAPES=3  # Parallel scraping jobs
USER_AGENT=Mozilla/5.0... # Browser user agent
```

### LLM Configuration

```bash
# For OpenAI
LLM_PROVIDER=openai
LLM_MODEL=gpt-4
OPENAI_API_KEY=sk-...

# For local (free)
LLM_PROVIDER=ollama
LLM_MODEL=llama3
# Install Ollama: brew install ollama
# Run: ollama run llama3
```

---

## 📊 Example: Adding 20 Nepalese Banks

```python
banks = [
    {"name": "NIC Asia Bank", "slug": "nic-asia", "url": "https://www.nicasiabank.com", "color": "#1E40AF"},
    {"name": "Himalayan Bank", "slug": "himalayan", "url": "https://www.himalayanbank.com", "color": "#DC2626"},
    {"name": "Standard Chartered", "slug": "scb", "url": "https://www.sc.com/np", "color": "#059669"},
    {"name": "Nepal Investment Bank", "slug": "nib", "url": "https://www.nibl.com.np", "color": "#7C3AED"},
    {"name": "Global IME Bank", "slug": "global-ime", "url": "https://www.globalimebank.com", "color": "#EA580C"},
    {"name": "Nabil Bank", "slug": "nabil", "url": "https://www.nabilbank.com", "color": "#0891B2"},
    {"name": "Everest Bank", "slug": "everest", "url": "https://www.everestbankltd.com", "color": "#DB2777"},
    {"name": "Kumari Bank", "slug": "kumari", "url": "https://www.kumaribank.com", "color": "#65A30D"},
    {"name": "Sanima Bank", "slug": "sanima", "url": "https://www.sanimabank.com", "color": "#2563EB"},
    {"name": "Machhapuchchhre Bank", "slug": "mbl", "url": "https://www.machhapuchchhrebank.com", "color": "#9333EA"},
    # Add 10 more...
]

for bank in banks:
    response = requests.post("http://localhost:8000/api/admin/banks", json={
        "name": bank["name"],
        "slug": bank["slug"],
        "website_url": bank["url"],
        "theme_color": bank["color"],
        "is_active": True
    })
    bank_id = response.json()["id"]
    
    # Trigger scraping
    requests.post(f"http://localhost:8000/api/scraping/admin/scrape/{bank_id}")
    print(f"✅ Added and started scraping: {bank['name']}")
```

---

## 🚀 Quick Start (Full Version)

```bash
# 1. Install Python 3.11 and PostgreSQL
brew install python@3.11 postgresql@15

# 2. Set up backend
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium

# 3. Configure .env
cp ../.env.example .env
# Edit .env with your settings

# 4. Start backend
uvicorn app.main:app --reload

# 5. Access admin portal
# http://localhost:3000/admin

# 6. Add banks and start scraping!
```

---

## 💡 Tips

- **Start Small**: Test with 1-2 banks first
- **Monitor Logs**: Watch backend console for scraping progress
- **Check API Docs**: http://localhost:8000/api/docs
- **Rate Limiting**: Respect bank websites, use delays
- **PDF Limits**: Limit PDFs per bank to avoid long scraping times

---

## ❓ Troubleshooting

**Scraping fails?**
- Check if website is accessible
- Try increasing `SCRAPING_DELAY`
- Check backend logs for errors

**No data in chatbot?**
- Verify scraping job completed
- Check ChromaDB has data
- Ensure LLM is configured

**Slow scraping?**
- Reduce `MAX_CONCURRENT_SCRAPES`
- Increase `SCRAPING_DELAY`
- Limit PDF processing

---

For the **demo version** you're currently running, banks are hardcoded in `demo_server.py`. To add more, edit that file and add to the `MOCK_BANKS` list!
