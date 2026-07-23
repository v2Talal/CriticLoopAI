"""
CriticLoopAI - Base Agent Class
"""

import json
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
import httpx

from config import AgentConfig, LLMConfig


class BaseAgent(ABC):
    """Base class for all AI agents in the system."""

    def __init__(self, config: AgentConfig, llm_config: LLMConfig):
        self.config = config
        self.llm_config = llm_config
        self.conversation_history: List[Dict[str, str]] = []

    @abstractmethod
    def get_system_prompt(self) -> str:
        """Return the system prompt for this agent."""
        pass

    async def call_llm(self, messages: List[Dict[str, str]], 
                       temperature: Optional[float] = None) -> str:
        """Call the LLM with the given messages."""
        temp = temperature or self.config.temperature

        # OpenAI-compatible providers (Ollama, LM Studio, vLLM, etc.)
        if self.llm_config.provider in ["openai", "openai_compatible"]:
            return await self._call_openai_compatible(messages, temp)
        elif self.llm_config.provider == "anthropic":
            return await self._call_anthropic(messages, temp)
        elif self.llm_config.provider == "groq":
            return await self._call_groq(messages, temp)
        else:
            raise ValueError(f"Unsupported provider: {self.llm_config.provider}")

    async def _call_openai_compatible(self, messages: List[Dict[str, str]], 
                                      temperature: float) -> str:
        """Call any OpenAI-compatible API (OpenAI, Ollama, LM Studio, vLLM, etc.)."""
        headers = {
            "Authorization": f"Bearer {self.llm_config.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.llm_config.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": self.llm_config.max_tokens
        }

        # Determine base URL
        base_url = self.llm_config.base_url
        if not base_url:
            if self.llm_config.provider == "openai":
                base_url = "https://api.openai.com/v1"
            else:
                base_url = "http://localhost:11434/v1"  # Default to Ollama

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=self.config.timeout_seconds
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    async def _call_anthropic(self, messages: List[Dict[str, str]], 
                              temperature: float) -> str:
        """Call Anthropic API."""
        headers = {
            "x-api-key": self.llm_config.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }

        system_msg = messages[0]["content"] if messages[0]["role"] == "system" else ""
        user_messages = [m for m in messages if m["role"] != "system"]

        payload = {
            "model": self.llm_config.model,
            "messages": user_messages,
            "temperature": temperature,
            "max_tokens": self.llm_config.max_tokens,
            "system": system_msg
        }

        # Determine base URL
        base_url = self.llm_config.base_url or "https://api.anthropic.com/v1"
        # Anthropic uses /messages endpoint, not /chat/completions
        # Remove trailing /v1 if present, then add /v1/messages
        if base_url.endswith("/v1"):
            messages_url = base_url + "/messages"
        else:
            messages_url = base_url.rstrip("/") + "/v1/messages"

        async with httpx.AsyncClient() as client:
            response = await client.post(
                messages_url,
                headers=headers,
                json=payload,
                timeout=self.config.timeout_seconds
            )
            response.raise_for_status()
            data = response.json()
            return data["content"][0]["text"]

    async def _call_groq(self, messages: List[Dict[str, str]], 
                         temperature: float) -> str:
        """Call Groq API."""
        headers = {
            "Authorization": f"Bearer {self.llm_config.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.llm_config.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": self.llm_config.max_tokens
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.llm_config.base_url or 'https://api.groq.com/openai/v1'}/chat/completions",
                headers=headers,
                json=payload,
                timeout=self.config.timeout_seconds
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    async def generate(self, user_input: str, 
                       context: Optional[Dict[str, Any]] = None) -> str:
        """Generate a response based on user input and context."""
        system_prompt = self.get_system_prompt()

        messages = [{"role": "system", "content": system_prompt}]

        # Add conversation history
        messages.extend(self.conversation_history[-5:])  # Keep last 5 exchanges

        # Add current input with context
        full_input = user_input
        if context:
            context_str = json.dumps(context, indent=2, ensure_ascii=False)
            full_input = f"Context:\n{context_str}\n\nInput:\n{user_input}"

        messages.append({"role": "user", "content": full_input})

        # Call LLM with retries
        for attempt in range(self.config.retry_attempts):
            try:
                response = await self.call_llm(messages)

                # Update conversation history
                self.conversation_history.append({"role": "user", "content": full_input})
                self.conversation_history.append({"role": "assistant", "content": response})

                return response

            except Exception as e:
                if attempt == self.config.retry_attempts - 1:
                    raise
                # Wait before retry
                import asyncio
                await asyncio.sleep(2 ** attempt)

    def reset_history(self):
        """Reset conversation history."""
        self.conversation_history = []
