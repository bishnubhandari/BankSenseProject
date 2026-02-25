import chromadb
from chromadb.config import Settings as ChromaSettings
from app.config import settings
from typing import Optional

# Global ChromaDB client
_chroma_client: Optional[chromadb.Client] = None


def get_chroma_client() -> chromadb.Client:
    """Get or create ChromaDB client"""
    global _chroma_client
    
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIRECTORY,
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
    
    return _chroma_client


def get_or_create_collection(collection_name: str):
    """Get or create a ChromaDB collection"""
    client = get_chroma_client()
    
    try:
        collection = client.get_collection(name=collection_name)
    except Exception:
        collection = client.create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )
    
    return collection


def delete_collection(collection_name: str):
    """Delete a ChromaDB collection"""
    client = get_chroma_client()
    try:
        client.delete_collection(name=collection_name)
        return True
    except Exception as e:
        print(f"Error deleting collection {collection_name}: {e}")
        return False
