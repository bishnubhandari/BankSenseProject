from typing import List, Dict, Optional, Tuple
from app.config import settings
import openai
import google.generativeai as genai
from anthropic import Anthropic
import requests
import json
import time


class BankLLMService:
    """Service for interacting with LLM providers using bank-specific configuration"""
    
    def __init__(self, bank_config: Dict):
        """
        Initialize LLM service with bank-specific configuration
        
        Args:
            bank_config: Dict containing:
                - primary_llm_provider
                - primary_llm_model
                - primary_llm_api_key
                - fallback_llm_provider (optional)
                - fallback_llm_model (optional)
                - fallback_llm_api_key (optional)
        """
        self.primary_provider = bank_config.get('primary_llm_provider', 'gemini')
        self.primary_model = bank_config.get('primary_llm_model', 'gemini-2.5-flash')
        self.primary_api_key = bank_config.get('primary_llm_api_key')
        
        self.fallback_provider = bank_config.get('fallback_llm_provider')
        self.fallback_model = bank_config.get('fallback_llm_model')
        self.fallback_api_key = bank_config.get('fallback_llm_api_key')
    
    def generate_response(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> Tuple[str, Dict]:
        """
        Generate a response from the LLM with fallback support
        
        Returns:
            Tuple of (response_text, metadata)
            metadata contains: provider, model, tokens_used, input_tokens, output_tokens, response_time_ms
        """
        start_time = time.time()
        
        # Try primary LLM first
        try:
            response, metadata = self._generate_with_provider(
                self.primary_provider,
                self.primary_model,
                self.primary_api_key,
                messages,
                temperature,
                max_tokens
            )
            
            # Add timing
            metadata['response_time_ms'] = int((time.time() - start_time) * 1000)
            return response, metadata
            
        except Exception as e:
            print(f"Primary LLM ({self.primary_provider}) failed: {e}")
            
            # Try fallback if configured
            if self.fallback_provider and self.fallback_api_key:
                try:
                    print(f"Attempting fallback LLM: {self.fallback_provider}")
                    response, metadata = self._generate_with_provider(
                        self.fallback_provider,
                        self.fallback_model,
                        self.fallback_api_key,
                        messages,
                        temperature,
                        max_tokens
                    )
                    
                    metadata['response_time_ms'] = int((time.time() - start_time) * 1000)
                    metadata['used_fallback'] = True
                    return response, metadata
                    
                except Exception as fallback_error:
                    print(f"Fallback LLM also failed: {fallback_error}")
                    raise Exception(f"Both primary and fallback LLMs failed. Primary: {e}, Fallback: {fallback_error}")
            else:
                raise Exception(f"Primary LLM failed and no fallback configured: {e}")
    
    def _generate_with_provider(
        self,
        provider: str,
        model: str,
        api_key: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> Tuple[str, Dict]:
        """Generate response with specific provider"""
        
        if provider == "openai":
            return self._generate_openai(model, api_key, messages, temperature, max_tokens)
        elif provider == "gemini":
            return self._generate_gemini(model, api_key, messages, temperature, max_tokens)
        elif provider == "anthropic":
            return self._generate_anthropic(model, api_key, messages, temperature, max_tokens)
        elif provider == "ollama":
            return self._generate_ollama(model, messages, temperature, max_tokens)
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")
    
    def _generate_openai(
        self,
        model: str,
        api_key: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> Tuple[str, Dict]:
        """Generate response using OpenAI"""
        try:
            client = openai.OpenAI(api_key=api_key)
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            metadata = {
                'provider': 'openai',
                'model': model,
                'tokens_used': response.usage.total_tokens,
                'input_tokens': response.usage.prompt_tokens,
                'output_tokens': response.usage.completion_tokens
            }
            
            return response.choices[0].message.content, metadata
            
        except Exception as e:
            raise Exception(f"OpenAI error: {e}")
    
    def _generate_gemini(
        self,
        model: str,
        api_key: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> Tuple[str, Dict]:
        """Generate response using Google Gemini"""
        try:
            genai.configure(api_key=api_key)
            
            # Use model name directly without 'models/' prefix
            model_name = model.replace('models/', '')
            gemini_model = genai.GenerativeModel(model_name)
            
            # Convert messages to Gemini format
            prompt = self._messages_to_prompt(messages)
            
            response = gemini_model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens
                )
            )
            
            # Gemini doesn't provide token counts in the same way
            # Rough estimate: 1 token ≈ 4 characters
            input_tokens = len(prompt) // 4
            output_tokens = len(response.text) // 4
            
            metadata = {
                'provider': 'gemini',
                'model': model,
                'tokens_used': input_tokens + output_tokens,
                'input_tokens': input_tokens,
                'output_tokens': output_tokens
            }
            
            return response.text, metadata
            
        except Exception as e:
            raise Exception(f"Gemini error: {e}")
    
    def _generate_anthropic(
        self,
        model: str,
        api_key: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> Tuple[str, Dict]:
        """Generate response using Anthropic Claude"""
        try:
            client = Anthropic(api_key=api_key)
            
            # Separate system message from other messages
            system_message = ""
            chat_messages = []
            
            for msg in messages:
                if msg["role"] == "system":
                    system_message = msg["content"]
                else:
                    chat_messages.append(msg)
            
            response = client.messages.create(
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_message,
                messages=chat_messages
            )
            
            metadata = {
                'provider': 'anthropic',
                'model': model,
                'tokens_used': response.usage.input_tokens + response.usage.output_tokens,
                'input_tokens': response.usage.input_tokens,
                'output_tokens': response.usage.output_tokens
            }
            
            return response.content[0].text, metadata
            
        except Exception as e:
            raise Exception(f"Anthropic error: {e}")
    
    def _generate_ollama(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> Tuple[str, Dict]:
        """Generate response using Ollama (local LLM)"""
        try:
            response = requests.post(
                "http://localhost:11434/api/chat",
                json={
                    "model": model,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens
                    }
                },
                timeout=120
            )
            response.raise_for_status()
            result = response.json()
            
            # Ollama provides token counts
            metadata = {
                'provider': 'ollama',
                'model': model,
                'tokens_used': result.get('prompt_eval_count', 0) + result.get('eval_count', 0),
                'input_tokens': result.get('prompt_eval_count', 0),
                'output_tokens': result.get('eval_count', 0)
            }
            
            return result["message"]["content"], metadata
            
        except Exception as e:
            raise Exception(f"Ollama error: {e}")
    
    def _messages_to_prompt(self, messages: List[Dict[str, str]]) -> str:
        """Convert messages list to a single prompt string"""
        prompt_parts = []
        for msg in messages:
            role = msg["role"].capitalize()
            content = msg["content"]
            prompt_parts.append(f"{role}: {content}")
        return "\n\n".join(prompt_parts)


# Legacy global service for backward compatibility
class LLMService:
    """Legacy LLM service using global configuration"""
    
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.model = settings.LLM_MODEL
        
        if self.provider == "openai":
            if not settings.OPENAI_API_KEY:
                raise ValueError("OPENAI_API_KEY is required for OpenAI")
            openai.api_key = settings.OPENAI_API_KEY
        
        elif self.provider == "gemini":
            if not settings.GOOGLE_API_KEY:
                raise ValueError("GOOGLE_API_KEY is required for Gemini")
            genai.configure(api_key=settings.GOOGLE_API_KEY)
        
        elif self.provider == "anthropic":
            if not settings.ANTHROPIC_API_KEY:
                raise ValueError("ANTHROPIC_API_KEY is required for Anthropic")
            self.anthropic_client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    
    def generate_response(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> str:
        """Generate a response from the LLM (legacy method)"""
        
        # Use BankLLMService with global config
        bank_config = {
            'primary_llm_provider': self.provider,
            'primary_llm_model': self.model,
            'primary_llm_api_key': settings.GOOGLE_API_KEY or settings.OPENAI_API_KEY or settings.ANTHROPIC_API_KEY
        }
        
        service = BankLLMService(bank_config)
        response, _ = service.generate_response(messages, temperature, max_tokens)
        return response


# Global LLM service instance (for backward compatibility)
llm_service = LLMService()
