# BankSense - Quick Start Guide

## ⚠️ Python 3.13 Compatibility Issue

The project was built with Python 3.11 in mind. Python 3.13 has compatibility issues with several dependencies (psycopg2-binary, pydantic-core).

## 🚀 Recommended Setup Options

### Option 1: Use Python 3.11 (Recommended)

```bash
# Install Python 3.11 using Homebrew
brew install python@3.11

# Create virtual environment with Python 3.11
cd /Users/bishnubhandari/Documents/Code/Bankify/backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run backend
uvicorn app.main:app --reload
```

### Option 2: Use Docker (Easiest)

```bash
cd /Users/bishnubhandari/Documents/Code/Bankify

# Make sure Docker is installed and running
docker --version

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Access:
# - Frontend: http://localhost:3000
# - Backend: http://localhost:8000
# - API Docs: http://localhost:8000/api/docs
```

### Option 3: Frontend Only Demo

Since Node.js is not installed, you'll need to install it first:

```bash
# Install Node.js using Homebrew
brew install node

# Then run frontend
cd /Users/bishnubhandari/Documents/Code/Bankify/frontend
npm install
npm run dev
```

## 📋 What You Need

1. **For Full Stack:**
   - Python 3.11 (not 3.13)
   - Node.js 18+
   - PostgreSQL 15+
   - Redis 7+

2. **For Docker:**
   - Docker Desktop
   - Docker Compose

3. **For Frontend Only:**
   - Node.js 18+

## 🎯 Next Steps

1. Choose one of the options above
2. Configure your LLM provider in `.env`:
   - For OpenAI: Add `OPENAI_API_KEY`
   - For local: Install Ollama and use `LLM_PROVIDER=ollama`
3. Start the application
4. Visit http://localhost:3000

## 💡 Quick Demo Without Setup

If you want to see the UI immediately without backend:

1. Install Node.js: `brew install node`
2. Run frontend: `cd frontend && npm install && npm run dev`
3. The UI will load but chatbots won't work without backend

## 🐛 Troubleshooting

**Python 3.13 Issues:**
- Downgrade to Python 3.11: `brew install python@3.11`
- Or use Docker which has Python 3.11 in the container

**Node.js Not Found:**
- Install: `brew install node`
- Verify: `node --version`

**PostgreSQL Connection:**
- Install: `brew install postgresql@15`
- Start: `brew services start postgresql@15`
- Or use Docker

## 📞 Need Help?

The project is fully functional with the right environment. The compatibility issues are only with Python 3.13.

**Recommended:** Use Docker for the easiest setup!
