# Knowledge Base Vector Search

## Overview
A new "Knowledge Base Explorer" feature has been added to the Scraping Status page. This allows administrators to verify the content of the vector database (ChromaDB) directly, bypassing the LLM layer.

## Features
1.  **Semantic Search**: Enter a natural language query (e.g., "interest rates", "mobile banking limits").
2.  **Direct Retrieval**: Queries the ChromaDB collection `bank_{slug}` using cosine similarity.
3.  **Detailed Metadata**:
    *   **Score**: Similarity score (lower distance = better match).
    *   **Source**: The URL where the chunk came from.
    *   **Scraped At**: Timestamp of ingestion.
    *   **Content**: The actual text chunk stored.

## Usage
1.  Navigate to `Bank Admin > Scraping`.
2.  Scroll to the bottom "Knowledge Base Explorer" section.
3.  Type a query and press Enter or click "Semantic Search".
4.  Review the top 5 matching chunks.

## Technical Implementation
- **Backend**: `POST /api/scraping/v2/vector-search`
- **Frontend**: integrated into `ScrapingStatusPage` using `lucide-react` icons and a responsive grid layout.
