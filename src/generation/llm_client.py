"""
LLM Client abstraction with support for multiple providers.
Supports Google Gemini and OpenAI with fallback capabilities.
"""

import logging
from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any
from dataclasses import dataclass

import google.generativeai as genai
import ollama
from src.utils.config import settings

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    """Standardized LLM response."""
    text: str
    model: str
    provider: str
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    finish_reason: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class BaseLLMClient(ABC):
    """Abstract base class for LLM clients."""
    
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        **kwargs
    ) -> LLMResponse:
        """Generate a response from the LLM."""
        pass
    
    @abstractmethod
    def validate_connection(self) -> bool:
        """Validate API credentials and connection."""
        pass


class GeminiClient(BaseLLMClient):
    """Google Gemini API client."""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gemini-2.5-pro"
    ):
        """
        Initialize Gemini client.
        
        Args:
            api_key: Gemini API key (defaults to settings)
            model: Model name (gemini-2.5-pro, gemini-3-pro, etc.)
        """
        self.api_key = api_key or settings.gemini_api_key
        self.model_name = model
        self.provider = "gemini"
        
        if not self.api_key:
            raise ValueError("Gemini API key not provided")
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(self.model_name)
        
        logger.info(f"Initialized Gemini client with model: {self.model_name}")
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        **kwargs
    ) -> LLMResponse:
        """
        Generate response using Gemini.
        
        Args:
            prompt: User prompt
            system_prompt: System instructions (combined with prompt for Gemini)
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional generation parameters
            
        Returns:
            LLMResponse with generated text
        """
        try:
            # Combine system prompt and user prompt
            full_prompt = prompt
            if system_prompt:
                full_prompt = f"{system_prompt}\n\n{prompt}"
            
            # Configure generation
            generation_config = genai.types.GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_tokens,
                **kwargs
            )
            
            # Generate response
            response = self.model.generate_content(
                full_prompt,
                generation_config=generation_config
            )
            
            # Extract usage metadata if available
            prompt_tokens = None
            completion_tokens = None
            if hasattr(response, 'usage_metadata'):
                prompt_tokens = response.usage_metadata.prompt_token_count
                completion_tokens = response.usage_metadata.candidates_token_count
            
            return LLMResponse(
                text=response.text,
                model=self.model_name,
                provider="gemini",
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                finish_reason=response.candidates[0].finish_reason.name if response.candidates else None,
                metadata={
                    "safety_ratings": [
                        {
                            "category": rating.category.name,
                            "probability": rating.probability.name
                        }
                        for rating in response.candidates[0].safety_ratings
                    ] if response.candidates else []
                }
            )
            
        except Exception as e:
            logger.error(f"Gemini generation failed: {e}")
            raise
    
    def validate_connection(self) -> bool:
        """Validate Gemini API key and connection."""
        try:
            # Try a simple generation to validate
            response = self.model.generate_content(
                "Say 'OK' if you can read this.",
                generation_config=genai.types.GenerationConfig(
                    max_output_tokens=10,
                    temperature=0
                )
            )
            return bool(response.text)
        except Exception as e:
            logger.error(f"Gemini validation failed: {e}")
            return False


class OllamaClient(BaseLLMClient):
    """Ollama local LLM client."""
    
    def __init__(
        self,
        host: Optional[str] = None,
        model: str = "llama3.2"
    ):
        """
        Initialize Ollama client.
        
        Args:
            host: Ollama server URL (defaults to http://localhost:11434)
            model: Model name (llama3.2, mistral, phi3, etc.)
        """
        self.host = host or settings.ollama_host
        self.model_name = model
        self.provider = "ollama"
        self.client = ollama.Client(host=self.host)
        
        logger.info(f"Initialized Ollama client with model: {self.model_name} at {self.host}")
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        **kwargs
    ) -> LLMResponse:
        """
        Generate response using Ollama.
        
        Args:
            prompt: User prompt
            system_prompt: System instructions
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional generation parameters
            
        Returns:
            LLMResponse with generated text
            
        Raises:
            ConnectionError: If Ollama server is unreachable
            TimeoutError: If generation takes too long
            ValueError: If model response is invalid
        """
        try:
            # Build messages
            messages = []
            if system_prompt:
                messages.append({
                    "role": "system",
                    "content": system_prompt
                })
            messages.append({
                "role": "user",
                "content": prompt
            })
            
            # Generate response with timeout
            import asyncio
            timeout = kwargs.pop('timeout', settings.llm_timeout_seconds)
            
            try:
                response = await asyncio.wait_for(
                    asyncio.to_thread(
                        self.client.chat,
                        model=self.model_name,
                        messages=messages,
                        options={
                            "temperature": temperature,
                            "num_predict": max_tokens,
                            **kwargs
                        }
                    ),
                    timeout=timeout
                )
            except asyncio.TimeoutError:
                logger.error(f"Ollama generation timed out after {timeout}s")
                raise TimeoutError(f"LLM generation exceeded {timeout}s timeout")
            
            # Extract response
            text = response['message']['content']
            
            if not text or text.strip() == "":
                raise ValueError("Ollama returned empty response")
            
            # Extract token counts if available
            prompt_tokens = response.get('prompt_eval_count')
            completion_tokens = response.get('eval_count')
            
            return LLMResponse(
                text=text,
                model=self.model_name,
                provider="ollama",
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                finish_reason=response.get('done_reason'),
                metadata={
                    "total_duration": response.get('total_duration'),
                    "load_duration": response.get('load_duration'),
                    "eval_duration": response.get('eval_duration')
                }
            )
            
        except (ConnectionError, ConnectionRefusedError) as e:
            logger.error(f"Cannot connect to Ollama server at {self.host}: {e}")
            raise ConnectionError(
                f"Ollama server unreachable at {self.host}. "
                "Ensure Ollama is running: `ollama serve`"
            )
        except TimeoutError:
            raise  # Re-raise timeout errors
        except ValueError:
            raise  # Re-raise validation errors
        except Exception as e:
            logger.error(f"Ollama generation failed: {e}")
            raise RuntimeError(f"LLM generation error: {str(e)}")
    
    def validate_connection(self) -> bool:
        """
        Validate Ollama connection and model availability.
        
        Returns:
            True if connection successful and model available
            
        Raises:
            ConnectionError: If Ollama server is unreachable
        """
        try:
            # Test connection by listing models
            try:
                models = self.client.list()
            except (ConnectionError, ConnectionRefusedError) as e:
                logger.error(f"Cannot connect to Ollama server at {self.host}: {e}")
                raise ConnectionError(
                    f"Ollama server unreachable at {self.host}. "
                    "Start Ollama with: `ollama serve`"
                )
            
            # Handle both dict and object response formats
            if hasattr(models, 'models'):
                model_list = models.models
            elif isinstance(models, dict):
                model_list = models.get('models', [])
            else:
                model_list = []
            
            # Extract model names safely
            model_names = []
            for m in model_list:
                if hasattr(m, 'model'):
                    model_names.append(m.model)
                elif isinstance(m, dict) and 'name' in m:
                    model_names.append(m['name'])
                elif isinstance(m, dict) and 'model' in m:
                    model_names.append(m['model'])
            
            # Check if our model is available
            if not any(self.model_name in name for name in model_names):
                logger.warning(f"Model {self.model_name} not found. Available: {model_names}")
                logger.info(f"Pulling model {self.model_name}...")
                try:
                    self.client.pull(self.model_name)
                    logger.info(f"Successfully pulled {self.model_name}")
                except Exception as e:
                    logger.error(f"Failed to pull model {self.model_name}: {e}")
                    raise RuntimeError(
                        f"Model {self.model_name} not available and pull failed. "
                        f"Try: `ollama pull {self.model_name}`"
                    )
            
            return True
        except ConnectionError:
            raise  # Re-raise connection errors
        except Exception as e:
            logger.error(f"Ollama validation failed: {e}")
            return False


class OpenAIClient(BaseLLMClient):
    """OpenAI API client (placeholder for future implementation)."""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4-turbo-preview"
    ):
        self.api_key = api_key or settings.openai_api_key
        self.model_name = model
        self.provider = "openai"
        
        if not self.api_key:
            raise ValueError("OpenAI API key not provided")
        
        logger.info(f"OpenAI client initialized with model: {self.model_name}")
        # TODO: Initialize OpenAI client when needed
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        **kwargs
    ) -> LLMResponse:
        """Generate response using OpenAI."""
        raise NotImplementedError("OpenAI integration not yet implemented")
    
    def validate_connection(self) -> bool:
        """Validate OpenAI API key."""
        raise NotImplementedError("OpenAI integration not yet implemented")


class LLMClientFactory:
    """Factory for creating LLM clients with fallback support."""
    
    @staticmethod
    def create_client(
        provider: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        enable_fallback: bool = True
    ) -> BaseLLMClient:
        """
        Create an LLM client based on provider with fallback support.
        
        Args:
            provider: Provider name ('gemini', 'openai', 'ollama') or None for default
            model: Model name or None for default
            api_key: API key or None to use from settings
            enable_fallback: Whether to try fallback providers on failure
            
        Returns:
            Configured LLM client
            
        Raises:
            ValueError: If provider is unknown or all providers failed
        """
        provider = provider or settings.default_llm_provider
        providers_to_try = [provider]
        
        # Add fallback providers if enabled
        if enable_fallback and settings.enable_provider_fallback:
            providers_to_try.extend([
                p for p in settings.fallback_providers 
                if p.lower() != provider.lower()
            ])
        
        last_error = None
        for current_provider in providers_to_try:
            try:
                client = LLMClientFactory._create_single_client(
                    current_provider, model, api_key
                )
                
                # Validate connection
                if client.validate_connection():
                    if current_provider != provider:
                        logger.warning(
                            f"Using fallback provider '{current_provider}' "
                            f"(primary '{provider}' unavailable)"
                        )
                    return client
                else:
                    logger.warning(f"Provider '{current_provider}' validation failed")
                    
            except Exception as e:
                logger.warning(f"Provider '{current_provider}' failed: {e}")
                last_error = e
                continue
        
        # All providers failed
        raise ValueError(
            f"All LLM providers failed. Tried: {providers_to_try}. "
            f"Last error: {last_error}"
        )
    
    @staticmethod
    def _create_single_client(
        provider: str,
        model: Optional[str] = None,
        api_key: Optional[str] = None
    ) -> BaseLLMClient:
        """Create a single LLM client without fallback logic."""
        if provider.lower() == "gemini":
            model = model or settings.gemini_model
            api_key = api_key or settings.gemini_api_key
            if not api_key:
                raise ValueError("Gemini API key not configured")
            return GeminiClient(api_key=api_key, model=model)
        
        elif provider.lower() == "ollama":
            model = model or settings.ollama_model
            return OllamaClient(model=model)
        
        elif provider.lower() == "openai":
            model = model or settings.openai_model
            api_key = api_key or settings.openai_api_key
            if not api_key:
                raise ValueError("OpenAI API key not configured")
            return OpenAIClient(api_key=api_key, model=model)
        
        else:
            raise ValueError(f"Unknown LLM provider: {provider}")


# Convenience function
def get_llm_client(
    provider: Optional[str] = None,
    model: Optional[str] = None
) -> BaseLLMClient:
    """
    Get LLM client with default configuration.
    
    Args:
        provider: Override default provider
        model: Override default model
        
    Returns:
        Configured LLM client
    """
    return LLMClientFactory.create_client(provider=provider, model=model)
