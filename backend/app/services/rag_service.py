from typing import List, Dict, Optional
from app.services.vector_store import get_or_create_collection
from app.services.embeddings import embedding_service, chunk_text
from app.services.llm_service import llm_service
import uuid


class RAGService:
    """Retrieval-Augmented Generation service"""
    
    def __init__(self):
        self.embedding_service = embedding_service
        self.llm_service = llm_service
    
    def add_documents(
        self,
        collection_name: str,
        documents: List[Dict[str, str]]
    ) -> int:
        """
        Add documents to a collection
        
        Args:
            collection_name: Name of the ChromaDB collection
            documents: List of dicts with 'content', 'metadata', and optional 'id'
        
        Returns:
            Number of chunks added
        """
        collection = get_or_create_collection(collection_name)
        
        all_chunks = []
        all_embeddings = []
        all_metadatas = []
        all_ids = []
        
        for doc in documents:
            content = doc.get('content', '')
            metadata = doc.get('metadata', {})
            doc_id = doc.get('id', str(uuid.uuid4()))
            
            # Chunk the document
            chunks = chunk_text(content)
            
            # Generate embeddings for all chunks
            embeddings = self.embedding_service.generate_embeddings(chunks)
            
            # Prepare data for ChromaDB
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                chunk_id = f"{doc_id}_chunk_{i}"
                chunk_metadata = {
                    **metadata,
                    'chunk_index': i,
                    'total_chunks': len(chunks),
                    'doc_id': doc_id
                }
                
                all_chunks.append(chunk)
                all_embeddings.append(embedding)
                all_metadatas.append(chunk_metadata)
                all_ids.append(chunk_id)
        
        # Add to ChromaDB
        if all_chunks:
            collection.add(
                documents=all_chunks,
                embeddings=all_embeddings,
                metadatas=all_metadatas,
                ids=all_ids
            )
        
        return len(all_chunks)
    
    def search(
        self,
        collection_name: str,
        query: str,
        n_results: int = 5
    ) -> List[Dict]:
        """
        Search for relevant documents
        
        Args:
            collection_name: Name of the ChromaDB collection
            query: Search query
            n_results: Number of results to return
        
        Returns:
            List of relevant documents with metadata
        """
        collection = get_or_create_collection(collection_name)
        
        # Generate query embedding
        query_embedding = self.embedding_service.generate_embedding(query)
        
        # Search in ChromaDB
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )
        
        # Format results
        documents = []
        if results['documents'] and len(results['documents']) > 0:
            for i in range(len(results['documents'][0])):
                documents.append({
                    'content': results['documents'][0][i],
                    'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                    'distance': results['distances'][0][i] if results['distances'] else None
                })
        
        return documents
    
    def generate_response(
        self,
        collection_name: str,
        query: str,
        chat_history: Optional[List[Dict[str, str]]] = None,
        system_prompt: Optional[str] = None
    ) -> Dict[str, any]:
        """
        Generate a response using RAG
        
        Args:
            collection_name: Name of the ChromaDB collection
            query: User query
            chat_history: Previous chat messages
            system_prompt: Custom system prompt
        
        Returns:
            Dict with 'response' and 'sources'
        """
        # Search for relevant documents
        relevant_docs = self.search(collection_name, query, n_results=5)
        
        # Build context from relevant documents
        context = self._build_context(relevant_docs)
        
        # Build system prompt
        if not system_prompt:
            system_prompt = self._get_default_system_prompt()
        
        # Build messages
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add chat history if provided
        if chat_history:
            messages.extend(chat_history)
        
        # Add current query with context
        user_message = f"Context:\n{context}\n\nQuestion: {query}"
        messages.append({"role": "user", "content": user_message})
        
        # Generate response
        response = self.llm_service.generate_response(messages, temperature=0.7)
        
        # Extract sources
        sources = [
            {
                'content': doc['content'][:200] + '...',
                'metadata': doc['metadata']
            }
            for doc in relevant_docs[:3]  # Top 3 sources
        ]
        
        return {
            'response': response,
            'sources': sources
        }
    
    def generate_response_with_bank_config(
        self,
        collection_name: str,
        query: str,
        bank_config: Dict,
        chat_history: Optional[List[Dict[str, str]]] = None,
        system_prompt: Optional[str] = None
    ) -> Dict[str, any]:
        """
        Generate a response using RAG with bank-specific LLM configuration
        
        Args:
            collection_name: Name of the ChromaDB collection
            query: User query
            bank_config: Bank-specific LLM configuration
            chat_history: Previous chat messages
            system_prompt: Custom system prompt
        
        Returns:
            Dict with 'response', 'sources', and 'metadata'
        """
        # Search for relevant documents
        relevant_docs = self.search(collection_name, query, n_results=5)
        
        # Build context from relevant documents
        context = self._build_context(relevant_docs)
        
        # Build system prompt
        if not system_prompt:
            system_prompt = self._get_default_system_prompt()
        
        # Build messages
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add chat history if provided
        if chat_history:
            messages.extend(chat_history)
        
        # Add current query with context
        user_message = f"Context:\n{context}\n\nQuestion: {query}"
        messages.append({"role": "user", "content": user_message})
        
        # Generate response using bank-specific LLM
        from app.services.llm_service import BankLLMService
        bank_llm = BankLLMService(bank_config)
        response, metadata = bank_llm.generate_response(messages, temperature=0.7)
        
        # Extract sources
        sources = [
            {
                'content': doc['content'][:200] + '...',
                'metadata': doc['metadata']
            }
            for doc in relevant_docs[:3]  # Top 3 sources
        ]
        
        return {
            'response': response,
            'sources': sources,
            'metadata': metadata
        }
    
    
    def _build_context(self, documents: List[Dict]) -> str:
        """Build context string from relevant documents"""
        if not documents:
            return "No relevant information found."
        
        context_parts = []
        for i, doc in enumerate(documents, 1):
            content = doc['content']
            metadata = doc.get('metadata', {})
            
            # Handle None metadata
            if metadata is None:
                metadata = {}
            
            source_info = ""
            if 'url' in metadata:
                source_info = f" (Source: {metadata['url']})"
            elif 'title' in metadata:
                source_info = f" (Source: {metadata['title']})"
            elif 'source' in metadata:
                source_info = f" (Source: {metadata['source']})"
            
            context_parts.append(f"[{i}] {content}{source_info}")
        
        return "\n\n".join(context_parts)
    
    def _get_default_system_prompt(self) -> str:
        """Get default system prompt for RAG"""
        return """You are a helpful banking assistant for BankSense. Your role is to provide accurate information about Nepalese banks based on the context provided.

Guidelines:
1. Answer questions based ONLY on the provided context
2. If the context doesn't contain enough information, say so clearly
3. Be concise and professional
4. Cite sources when possible
5. If asked to compare, provide objective comparisons based on available data
6. Never make up information or provide data not in the context

Always maintain a helpful and professional tone."""


    
    def classify_intent(
        self,
        query: str,
        workflows: List[Dict],
        bank_config: Optional[Dict] = None
    ) -> Optional[str]:
        """
        Classify user intent into one of the available workflows.
        Returns the Workflow ID if matched, else None.
        """
        if not workflows:
            return None
            
        workflow_list_str = "\n".join([f"- ID: {wf['id']}, Name: {wf['name']}, Description: {wf['description']}" for wf in workflows])
        
        system_prompt = f"""You are an Intent Classifier for a Banking Bot.
Your task is to analyze the user's query and decide if it matches any of the available workflows.

Available Workflows:
{workflow_list_str}

Instructions:
1. If the user's query clearly indicates an intent to perform one of the workflows (e.g., "file a complaint", "account issue", "open account"), return ONLY the **ID** of that workflow.
2. If the user implies an issue but doesn't explicitly ask to start a process (e.g. "I have a problem", "issue with transaction", "money gone"), return "CONFIRM:" followed by the ID (e.g., "CONFIRM:1").
3. If unrelated, return "NONE".

Return ONLY the ID, "CONFIRM:ID", or "NONE".
"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": query}
        ]
        
        try:
            # Use Bank Config if available, else default LLM
            if bank_config:
                from app.services.llm_service import BankLLMService
                bank_llm = BankLLMService(bank_config)
                response, _ = bank_llm.generate_response(messages, temperature=0.0)
            else:
                response = self.llm_service.generate_response(messages, temperature=0.0)
                
            response = response.strip()
            
            if response == "NONE":
                return None
            
            if response.startswith("CONFIRM:"):
                wf_id = response.split(":")[1]
                for wf in workflows:
                    if str(wf['id']) == wf_id:
                        return response
                return None

            # Verify if response is a valid ID from the list
            # We assume IDs are numeric or string keys, let's treat as string matching
            for wf in workflows:
                if str(wf['id']) == response:
                    return response
            
            return None
            
        except Exception as e:
            print(f"Intent classification failed: {e}")
            return None

    def generate_simple_response(self, prompt: str) -> str:
        """
        Generate a simple response from LLM without RAG context.
        Used for summarization and internal tasks.
        """
        messages = [{"role": "user", "content": prompt}]
        return self.llm_service.generate_response(messages, temperature=0.5)


# Global RAG service instance
rag_service = RAGService()
