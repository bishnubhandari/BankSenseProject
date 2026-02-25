# BankSense 🏦

**AI-Powered Banking Information Portal for Nepalese Commercial Banks**

BankSense is an intelligent web portal that aggregates information from 20 Nepalese commercial banks through web scraping and provides AI-powered chatbots for querying bank-specific information and comparing products across banks using LLM and RAG (Retrieval-Augmented Generation).

![BankSense](https://img.shields.io/badge/Status-Production%20Ready-green)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![Next.js](https://img.shields.io/badge/Next.js-14-black)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109-teal)

## ✨ Features

### User Portal
- 🏦 **20 Bank Logos Grid** - Browse all Nepalese commercial banks
- 💬 **Individual Bank Chatbots** - Ask questions specific to each bank
- 🔄 **Master Comparison Bot** - Compare products across multiple banks
- 🎨 **Themed Interfaces** - Each bank has its own color theme
- 📱 **Responsive Design** - Works on desktop, tablet, and mobile

### Admin Portal
- ➕ **Bank Management** - Add, edit, delete banks
- 🎨 **Logo Upload** - Upload bank logos
- 🌈 **Theme Customization** - Set custom theme colors
- 🔄 **Scraping Control** - Trigger web scraping jobs
- 📊 **Job Monitoring** - Track scraping progress

### Backend Features
- 🕷️ **Web Scraping** - BeautifulSoup + Playwright for static and dynamic content
- 📄 **PDF Processing** - Extract text from bank PDFs
- 🧠 **RAG Pipeline** - ChromaDB vector store with semantic search
- 🤖 **Multi-LLM Support** - OpenAI, Google Gemini, Anthropic Claude, Ollama
- 📊 **PostgreSQL Database** - Store bank metadata and scraped content
- ⚡ **Redis Caching** - Fast response times

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- (Optional) Docker & Docker Compose

### Option 1: Docker Setup (Recommended)

1. **Clone the repository**
   ```bash
   cd /Users/bishnubhandari/Documents/Code/Bankify
   ```

2. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

3. **Start all services**
   ```bash
   docker-compose up -d
   ```

4. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/api/docs

### Option 2: Manual Setup

#### Backend Setup

1. **Create virtual environment**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

3. **Configure environment**
   ```bash
   cp ../.env.example .env
   # Edit .env with your database and LLM settings
   ```

4. **Start PostgreSQL and Redis**
   ```bash
   # Using Homebrew on macOS
   brew services start postgresql@15
   brew services start redis
   ```

5. **Run the backend**
   ```bash
   uvicorn app.main:app --reload
   ```

#### Frontend Setup

1. **Install dependencies**
   ```bash
   cd frontend
   npm install
   ```

2. **Configure environment**
   ```bash
   cp .env.local.example .env.local
   ```

3. **Run the frontend**
   ```bash
   npm run dev
   ```

## 📖 Usage Guide

### Adding a Bank

1. Navigate to **Admin Portal** (http://localhost:3000/admin)
2. Click **"Add Bank"**
3. Fill in:
   - Bank Name (e.g., "NIC Asia Bank")
   - Slug (e.g., "nic-asia")
   - Website URL
   - Theme Color (color picker)
4. Click **"Create Bank"**
5. Upload logo (optional)
6. Click **"Trigger Scraping"** to start data collection

### Using Bank Chatbots

1. Go to home page (http://localhost:3000)
2. Click on any bank card
3. Ask questions like:
   - "What are your savings account interest rates?"
   - "Tell me about your home loan products"
   - "What are the credit card fees?"

### Comparing Banks

1. Click **"Compare Banks"** in the header
2. Ask comparative questions:
   - "Compare savings account interest rates across all banks"
   - "Which bank offers the best home loan rates?"
   - "Compare credit card benefits"

## 🛠️ Technology Stack

### Backend
- **FastAPI** - Modern Python web framework
- **SQLAlchemy** - ORM for PostgreSQL
- **ChromaDB** - Vector database for embeddings
- **LangChain** - LLM application framework
- **BeautifulSoup4** - HTML parsing
- **Playwright** - Browser automation
- **PyPDF2/pdfplumber** - PDF text extraction

### Frontend
- **Next.js 14** - React framework with App Router
- **TypeScript** - Type-safe JavaScript
- **Tailwind CSS** - Utility-first CSS
- **React Query** - Data fetching and caching
- **Axios** - HTTP client
- **React Markdown** - Markdown rendering

### Infrastructure
- **PostgreSQL** - Relational database
- **Redis** - Caching and session storage
- **Docker** - Containerization
- **Nginx** - Reverse proxy (production)

## 🔧 Configuration

### LLM Provider Setup

Edit `.env` file:

**For OpenAI:**
```env
LLM_PROVIDER=openai
LLM_MODEL=gpt-4
OPENAI_API_KEY=your_api_key_here
EMBEDDING_PROVIDER=openai
EMBEDDING_MODEL=text-embedding-3-small
```

**For Ollama (Local):**
```env
LLM_PROVIDER=ollama
LLM_MODEL=llama3
EMBEDDING_PROVIDER=local
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

**For Google Gemini:**
```env
LLM_PROVIDER=gemini
LLM_MODEL=gemini-pro
GOOGLE_API_KEY=your_api_key_here
```

### Scraping Configuration

```env
SCRAPING_DELAY=2  # Seconds between requests
MAX_CONCURRENT_SCRAPES=3
USER_AGENT=Mozilla/5.0...
```

## 📁 Project Structure

```
Bankify/
├── backend/
│   ├── app/
│   │   ├── api/           # API endpoints
│   │   ├── services/      # Business logic
│   │   ├── models.py      # Database models
│   │   ├── schemas.py     # Pydantic schemas
│   │   └── main.py        # FastAPI app
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/           # Next.js pages
│   │   ├── components/    # React components
│   │   └── utils/         # Utilities
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## 🧪 API Endpoints

### Banks
- `GET /api/banks` - List active banks
- `POST /api/admin/banks` - Create bank
- `PUT /api/admin/banks/{id}` - Update bank
- `DELETE /api/admin/banks/{id}` - Delete bank

### Chat
- `POST /api/chat/bank/{slug}` - Chat with bank bot
- `POST /api/chat/compare` - Chat with comparison bot

### Scraping
- `POST /api/scraping/admin/scrape/{bank_id}` - Trigger scraping
- `GET /api/scraping/admin/jobs` - List scraping jobs
- `GET /api/scraping/admin/jobs/{id}` - Get job status

Full API documentation: http://localhost:8000/api/docs

## 🎨 Screenshots

*(Add screenshots of your application here)*

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📝 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- Built with ❤️ for the Nepalese banking community
- Powered by state-of-the-art AI and RAG technology

## 📧 Contact

For questions or support, please open an issue on GitHub.

---

**Made with 🚀 by BankSense Team**
