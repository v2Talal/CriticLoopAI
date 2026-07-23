"""
CriticLoopAI - Configuration
Advanced Multi-Agent AI Improvement System
"""

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class LLMConfig:
    """Configuration for LLM providers.
    
    Supported providers:
    - openai: OpenAI API (GPT-4, GPT-4o, etc.)
    - anthropic: Anthropic API (Claude)
    - groq: Groq API (Llama, Mixtral)
    - openai_compatible: Any OpenAI-compatible API (Ollama, LM Studio, vLLM, etc.)
    
    For OpenAI-compatible providers, set base_url to your endpoint.
    Examples:
    - Ollama: http://localhost:11434/v1
    - LM Studio: http://localhost:1234/v1
    - vLLM: http://localhost:8000/v1
    - Text Generation WebUI: http://localhost:5000/v1
    """
    provider: str = "openai_compatible"  # openai, anthropic, groq, openai_compatible
    model: str = "llama-4-maverick"  # Model name
    api_key: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 4096
    base_url: Optional[str] = "http://localhost:11434/v1"  # Default: Ollama

    def __post_init__(self):
        if self.api_key is None:
            env_map = {
                "openai": "OPENAI_API_KEY",
                "anthropic": "ANTHROPIC_API_KEY",
                "groq": "GROQ_API_KEY",
                "openai_compatible": "API_KEY",  # Can be anything for local
            }
            if self.provider in env_map:
                self.api_key = os.environ.get(env_map[self.provider], "not-needed")

        # Auto-detect base_url from environment
        if self.base_url is None:
            self.base_url = os.environ.get("AI_BASE_URL")


@dataclass
class AgentConfig:
    """Configuration for individual agents."""
    name: str = "Agent"
    system_prompt: str = ""
    temperature: float = 0.7
    max_tokens: int = 4096
    retry_attempts: int = 3
    timeout_seconds: int = 60


@dataclass
class LoopConfig:
    """Configuration for the improvement loop."""
    max_iterations: int = 5
    improvement_threshold: float = 0.1  # Minimum score improvement to continue
    convergence_score: float = 0.95  # Stop when score reaches this
    min_score_improvement: float = 0.05  # Minimum improvement per iteration
    early_stop_patience: int = 2  # Stop if no improvement for N iterations


@dataclass
class StorageConfig:
    """Configuration for result storage."""
    storage_dir: str = "storage"
    save_all_iterations: bool = True
    export_format: str = "json"  # json, md, both


@dataclass
class SystemConfig:
    """Main system configuration."""
    llm: LLMConfig = field(default_factory=LLMConfig)
    loop: LoopConfig = field(default_factory=LoopConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    verbose: bool = True
    use_rich: bool = True

    @classmethod
    def from_env(cls) -> "SystemConfig":
        """Create config from environment variables."""
        return cls(
            llm=LLMConfig(
                provider=os.environ.get("AI_PROVIDER", "openai_compatible"),
                model=os.environ.get("AI_MODEL", "llama3.2"),
                api_key=os.environ.get("API_KEY", "not-needed"),
                base_url=os.environ.get("AI_BASE_URL", "http://localhost:11434/v1"),
                temperature=float(os.environ.get("AI_TEMPERATURE", "0.7")),
            ),
            loop=LoopConfig(
                max_iterations=int(os.environ.get("MAX_ITERATIONS", "5")),
            ),
            verbose=os.environ.get("VERBOSE", "true").lower() == "true",
        )
