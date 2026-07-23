"""
CriticLoopAI - Model Discovery
Automatically discovers and lists available models from OpenAI-compatible providers.
"""

import httpx
from typing import List, Dict, Optional, Tuple


class ModelDiscovery:
    """Discovers available models from OpenAI-compatible APIs."""

    def __init__(self, base_url: str, api_key: str = "not-needed"):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key

    async def fetch_models(self) -> List[Dict[str, str]]:
        """Fetch list of available models from the API."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/models",
                    headers=headers,
                    timeout=10
                )
                response.raise_for_status()
                data = response.json()

                models = []
                for model in data.get("data", []):
                    model_id = model.get("id", "unknown")
                    # Try to get additional info
                    owned_by = model.get("owned_by", "")
                    models.append({
                        "id": model_id,
                        "name": model_id.split("/")[-1] if "/" in model_id else model_id,
                        "owned_by": owned_by
                    })

                # Sort models alphabetically
                models.sort(key=lambda x: x["id"].lower())
                return models

        except httpx.ConnectError:
            return []
        except Exception as e:
            print(f"Error fetching models: {e}")
            return []

    def display_models(self, models: List[Dict[str, str]]) -> None:
        """Display models in a formatted table."""
        if not models:
            print("\n  No models found or unable to connect to the server.")
            print("  Make sure the server is running and accessible.")
            return

        print(f"\n  Found {len(models)} model(s):")
        print("  " + "─" * 50)

        # Group by provider/owner
        grouped = {}
        for model in models:
            owner = model.get("owned_by", "unknown") or "unknown"
            if owner not in grouped:
                grouped[owner] = []
            grouped[owner].append(model)

        index = 1
        for owner, owner_models in grouped.items():
            if len(grouped) > 1:  # Only show group header if multiple groups
                print(f"\n  [{owner}]")
            for model in owner_models:
                print(f"    {index:2d}. {model['id']}")
                index += 1

        print("  " + "─" * 50)

    def select_model(self, models: List[Dict[str, str]], 
                    preferred_model: Optional[str] = None) -> Optional[str]:
        """Interactive model selection."""
        if not models:
            return None

        # If preferred model is specified and exists, use it
        if preferred_model:
            for model in models:
                if model["id"] == preferred_model or model["name"] == preferred_model:
                    return model["id"]

        # If only one model, use it
        if len(models) == 1:
            print(f"\n  Using model: {models[0]['id']}")
            return models[0]["id"]

        # Interactive selection
        print("\n  Select a model:")
        print("  " + "─" * 50)

        for i, model in enumerate(models, 1):
            owner_info = f" ({model['owned_by']})" if model.get("owned_by") and model["owned_by"] != "unknown" else ""
            print(f"    {i:2d}. {model['id']}{owner_info}")

        print("  " + "─" * 50)

        while True:
            try:
                choice = input("\n  Enter model number (or 'q' to quit): ").strip()

                if choice.lower() == 'q':
                    return None

                if choice.isdigit():
                    index = int(choice) - 1
                    if 0 <= index < len(models):
                        selected = models[index]
                        print(f"\n  Selected: {selected['id']}")
                        return selected["id"]

                print("  Invalid choice. Please enter a number.")

            except (KeyboardInterrupt, EOFError):
                print("\n  Selection cancelled.")
                return None

    async def auto_select_model(self, base_url: str, 
                               api_key: str = "not-needed",
                               preferred_model: Optional[str] = None) -> Optional[str]:
        """Auto-discover and select a model."""
        discovery = ModelDiscovery(base_url, api_key)

        print(f"\n  Discovering models from: {base_url}")

        models = await discovery.fetch_models()

        if not models:
            print("  No models found. Please check if the server is running.")
            return None

        discovery.display_models(models)
        return discovery.select_model(models, preferred_model)


async def quick_model_select(base_url: str = "http://localhost:11434/v1",
                            api_key: str = "not-needed",
                            preferred_model: Optional[str] = None) -> Optional[str]:
    """Quick helper to discover and select a model."""
    return await ModelDiscovery.auto_select_model(base_url, api_key, preferred_model)


# ═══════════════════════════════════════════════════════════════════════════════
# PROVIDER PRESETS
# ═══════════════════════════════════════════════════════════════════════════════
# These are shortcuts - you can use ANY OpenAI-compatible provider with --base-url
# Check each provider's website for current pricing and available models
# ═══════════════════════════════════════════════════════════════════════════════

PROVIDER_PRESETS = {
    # ═══════════════════════════════════════════════════════════════════
    # Local Providers (100% Free - You host them)
    # ═══════════════════════════════════════════════════════════════════
    "ollama": {
        "name": "Ollama (Local - FREE)",
        "base_url": "http://localhost:11434/v1",
        "default_model": "llama-4-maverick",
        "api_key": "not-needed",
        "install": "https://ollama.com",
        "note": "Run models locally on your machine"
    },
    "lmstudio": {
        "name": "LM Studio (Local - FREE)",
        "base_url": "http://localhost:1234/v1",
        "default_model": "local-model",
        "api_key": "not-needed",
        "install": "https://lmstudio.ai",
        "note": "GUI for running local models"
    },
    "vllm": {
        "name": "vLLM (Local - FREE)",
        "base_url": "http://localhost:8000/v1",
        "default_model": "meta-llama/Llama-3-8B",
        "api_key": "not-needed",
        "install": "https://github.com/vllm-project/vllm",
        "note": "High-performance local inference"
    },
    "textgen": {
        "name": "Text Generation WebUI (Local - FREE)",
        "base_url": "http://localhost:5000/v1",
        "default_model": "default",
        "api_key": "not-needed",
        "install": "https://github.com/oobabooga/text-generation-webui",
        "note": "Popular local inference UI"
    },
    "kobold": {
        "name": "KoboldCpp (Local - FREE)",
        "base_url": "http://localhost:5001/v1",
        "default_model": "default",
        "api_key": "not-needed",
        "install": "https://github.com/LostRuins/koboldcpp",
        "note": "Lightweight local inference"
    },

    # ═══════════════════════════════════════════════════════════════════
    # Cloud - Free Tier / Free Credits (Limited usage)
    # ═══════════════════════════════════════════════════════════════════
    "groq": {
        "name": "Groq (Cloud - Free Tier)",
        "base_url": "https://api.groq.com/openai/v1",
        "default_model": "llama-3.3-70b-versatile",
        "api_key": None,
        "signup": "https://console.groq.com",
        "note": "Free tier with rate limits. Very fast inference."
    },
    "cerebras": {
        "name": "Cerebras (Cloud - $5 Free Credits)",
        "base_url": "https://api.cerebras.ai/v1",
        "default_model": "llama-3.3-70b",
        "api_key": None,
        "signup": "https://cloud.cerebras.ai",
        "note": "$5 free credits on signup. Then pay-per-token."
    },
    "sambanova": {
        "name": "SambaNova (Cloud - Free Tier)",
        "base_url": "https://api.sambanova.ai/v1",
        "default_model": "Meta-Llama-3.3-70B-Instruct",
        "api_key": None,
        "signup": "https://cloud.sambanova.ai",
        "note": "Free tier available. May change in future."
    },
    "openrouter": {
        "name": "OpenRouter (Cloud - 25+ Free Models)",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "meta-llama/llama-3.3-70b-instruct:free",
        "api_key": None,
        "signup": "https://openrouter.ai",
        "note": "25+ free models. 5.5% fee on paid models."
    },

    # ═══════════════════════════════════════════════════════════════════
    # Cloud - Paid (Pay-per-token, no free tier)
    # ═══════════════════════════════════════════════════════════════════
    "deepseek": {
        "name": "DeepSeek (Cloud - Paid, Very Cheap)",
        "base_url": "https://api.deepseek.com/v1",
        "default_model": "deepseek-v4",
        "api_key": None,
        "signup": "https://platform.deepseek.com",
        "note": "Cost-effective models. Check website for current pricing."
    },
    "fireworks": {
        "name": "Fireworks AI (Cloud - Paid)",
        "base_url": "https://api.fireworks.ai/inference/v1",
        "default_model": "accounts/fireworks/models/llama-v3p3-70b-instruct",
        "api_key": None,
        "signup": "https://fireworks.ai",
        "note": "Pay-per-token. Check website for current pricing."
    },
    "together": {
        "name": "Together AI (Cloud - Paid)",
        "base_url": "https://api.together.ai/v1",
        "default_model": "meta-llama/Llama-3.3-70B-Instruct-Turbo",
        "api_key": None,
        "signup": "https://together.ai",
        "note": "Pay-per-token. Some free models available."
    },
    "opencode": {
        "name": "OpenCode (Cloud - Paid)",
        "base_url": "https://api.opencode.ai/v1",
        "default_model": "zen-pro",
        "api_key": None,
        "signup": "https://opencode.ai",
        "note": "Check opencode.ai for current pricing."
    },

    # ═══════════════════════════════════════════════════════════════════
    # Cloud - Major Providers (Paid)
    # ═══════════════════════════════════════════════════════════════════
    "openai": {
        "name": "OpenAI (Cloud - Paid)",
        "base_url": "https://api.openai.com/v1",
        "default_model": "gpt-5.6",
        "api_key": None,
        "signup": "https://platform.openai.com",
        "note": "Check website for available models and pricing."
    },
    "anthropic": {
        "name": "Anthropic (Cloud - Paid)",
        "base_url": "https://api.anthropic.com/v1",
        "default_model": "claude-sonnet-5-20260701",
        "api_key": None,
        "signup": "https://console.anthropic.com",
        "note": "Claude models."
    },
    "mistral": {
        "name": "Mistral AI (Cloud - Paid)",
        "base_url": "https://api.mistral.ai/v1",
        "default_model": "mistral-medium-latest",
        "api_key": None,
        "signup": "https://console.mistral.ai",
        "note": "Mistral models."
    },
    "cohere": {
        "name": "Cohere (Cloud - Paid)",
        "base_url": "https://api.cohere.ai/compatibility/v1",
        "default_model": "command-a-plus-05-2026",
        "api_key": None,
        "signup": "https://cohere.com",
        "note": "Command models."
    },
    "google": {
        "name": "Google AI (Cloud - Paid)",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "default_model": "gemini-3.6-flash",
        "api_key": None,
        "signup": "https://aistudio.google.com",
        "note": "Gemini models via OpenAI-compatible endpoint."
    },
}


def get_preset(preset_name: str) -> Optional[Dict]:
    """Get a preset configuration by name."""
    return PROVIDER_PRESETS.get(preset_name.lower())


def list_presets() -> None:
    """List all available presets with provider details."""
    print("\n" + "="*70)
    print("  AVAILABLE PROVIDER PRESETS")
    print("="*70)

    # Local providers
    print("\n  LOCAL PROVIDERS (100% FREE - You host them)")
    print("  " + "─"*65)
    for name, preset in PROVIDER_PRESETS.items():
        if "Local" in preset.get("name", ""):
            print(f"    {name:12} - {preset['name']}")
            print(f"               URL: {preset['base_url']}")
            print(f"               Note: {preset.get('note', '')}")
            print()

    # Cloud - Free tier
    print("\n  CLOUD - FREE TIER / FREE CREDITS (Limited usage)")
    print("  " + "─"*65)
    for name, preset in PROVIDER_PRESETS.items():
        if "Free" in preset.get("name", "") and "Local" not in preset.get("name", ""):
            print(f"    {name:12} - {preset['name']}")
            print(f"               URL: {preset['base_url']}")
            print(f"               Note: {preset.get('note', '')}")
            print()

    # Cloud - Paid
    print("\n  CLOUD - PAID (Pay-per-token)")
    print("  " + "─"*65)
    for name, preset in PROVIDER_PRESETS.items():
        if "Paid" in preset.get("name", ""):
            print(f"    {name:12} - {preset['name']}")
            print(f"               URL: {preset['base_url']}")
            print(f"               Note: {preset.get('note', '')}")
            print()

    print("="*70)
    print("  OR use ANY OpenAI-compatible provider with --base-url:")
    print("  python main.py \"your task\" --base-url https://your-provider.com/v1")
    print("="*70)
