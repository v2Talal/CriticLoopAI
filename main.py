"""
CriticLoopAI - Main Entry Point
Advanced Multi-Agent AI Improvement System
"""

import asyncio
import argparse
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from config import SystemConfig
from core.orchestrator import LoopOrchestrator
from utils.model_discovery import ModelDiscovery, PROVIDER_PRESETS, list_presets


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="CriticLoopAI - Advanced Multi-Agent AI Improvement System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # ═══════════════════════════════════════════════════════════
  # DISCOVER MODELS (see what's available)
  # ═══════════════════════════════════════════════════════════

  # List models from Ollama
  python main.py --list-models --provider ollama

  # List models from any URL
  python main.py --list-models --base-url http://localhost:11434/v1

  # List models from Groq
  python main.py --list-models --provider groq --api-key gsk_xxx

  # List models from any cloud provider
  python main.py --list-models --base-url https://api.deepseek.com/v1 --api-key sk-xxx

  # ═══════════════════════════════════════════════════════════
  # RUN with discovered model
  # ═══════════════════════════════════════════════════════════

  # Interactive model selection
  python main.py "Write a guide" --discover --provider ollama

  # Or specify model directly
  python main.py "Write a guide" --provider ollama --model llama3.2

  # ═══════════════════════════════════════════════════════════
  # LIST ALL PROVIDERS
  # ═══════════════════════════════════════════════════════════

  python main.py --list-presets
        """
    )

    parser.add_argument("task", nargs="?", help="The task/prompt to improve upon")
    parser.add_argument("--requirements", "-r", nargs="+", help="Specific requirements for the output")
    parser.add_argument("--initial-output", "-i", help="Initial output to improve (skip generation)")
    parser.add_argument("--target-score", "-t", type=float, default=0.95, help="Target score (default: 0.95)")
    parser.add_argument("--max-iterations", "-m", type=int, default=5, help="Maximum iterations (default: 5)")
    parser.add_argument("--provider", "-p", 
                       choices=["ollama", "lmstudio", "vllm", "textgen", "groq", "openai", "cerebras", "sambanova", "deepseek", "fireworks", "together", "openrouter", "opencode", "anthropic", "mistral", "cohere", "google", "custom"], 
                       default="custom", 
                       help="Provider preset (default: custom - use --base-url)")
    parser.add_argument("--model", default=None, help="Model name (auto-detected if not specified)")
    parser.add_argument("--api-key", "-k", help="API key (default: not-needed for local)")
    parser.add_argument("--base-url", "-b", help="Base URL for any OpenAI-compatible API")
    parser.add_argument("--output-dir", "-o", default="storage", help="Output directory")
    parser.add_argument("--quiet", "-q", action="store_true", help="Quiet mode (minimal output)")
    parser.add_argument("--discover", "-d", action="store_true", help="Auto-discover and select model interactively")
    parser.add_argument("--list-models", "-M", action="store_true", help="List available models from provider")
    parser.add_argument("--list-presets", "-l", action="store_true", help="List available provider presets")

    return parser.parse_args()


async def main():
    """Main entry point."""
    args = parse_args()

    # Handle list presets
    if args.list_presets:
        list_presets()
        return

    # Handle list models
    if args.list_models:
        # Determine base_url for the provider
        list_base_url = args.base_url
        list_api_key = args.api_key or "not-needed"

        if args.provider != "custom":
            preset = PROVIDER_PRESETS.get(args.provider)
            if preset:
                list_base_url = list_base_url or preset["base_url"]
                list_api_key = list_api_key if args.api_key else (preset.get("api_key") or "not-needed")

        if not list_base_url:
            print("\n  Error: --base-url is required for custom provider")
            print("  Or use a preset: --list-models --provider ollama")
            return

        print(f"\n  Fetching models from: {list_base_url}")
        discovery = ModelDiscovery(list_base_url, list_api_key)
        models = await discovery.fetch_models()

        if models:
            discovery.display_models(models)
            print(f"\n  Use any model name above with:")
            print(f"  python main.py \"your task\" --provider {args.provider} --model <model-name>")
        else:
            print("\n  Could not fetch models from this provider.")
            print("  Make sure the provider is running and the URL is correct.")

        return

    # Require task unless listing
    if not args.task:
        parser = argparse.ArgumentParser()
        parser.print_help()
        print("\n  Tip: Use --list-models to discover available models")
        print("  Or  --list-presets to see provider options")
        return

    # Create configuration
    config = SystemConfig(
        verbose=not args.quiet,
        storage=SystemConfig().storage
    )

    # Determine base_url
    base_url = args.base_url
    # Priority: --api-key > env API_KEY > "not-needed"
    api_key = args.api_key or os.environ.get("API_KEY") or "not-needed"

    # If using a preset, get its URL
    if args.provider != "custom":
        preset = PROVIDER_PRESETS.get(args.provider)
        if preset:
            base_url = base_url or preset["base_url"]
            api_key = api_key if args.api_key else (preset.get("api_key") or "not-needed")

    # For custom provider, base-url is required
    if not base_url:
        print("\n  Error: --base-url is required for custom provider")
        print("  Example: --base-url http://localhost:11434/v1")
        print("  Or use a preset: --provider ollama")
        return

    config.llm.base_url = base_url
    config.llm.api_key = api_key
    # Set provider type
    # Anthropic uses its own native API format, not OpenAI-compatible
    if args.provider == "anthropic":
        config.llm.provider = "anthropic"
    else:
        config.llm.provider = "openai_compatible"  # All other providers use OpenAI-compatible API

    # Set model if specified
    if args.model:
        config.llm.model = args.model

    # Model discovery - auto-discover if:
    # 1. --discover flag is set, OR
    # 2. No model specified and using a local provider
    should_discover = args.discover or (
        not args.model and 
        any(p in base_url.lower() for p in ["localhost", "127.0.0.1", "0.0.0.0"])
    )

    if should_discover:
        print(f"\n  Connecting to: {base_url}")
        discovery = ModelDiscovery(base_url, api_key)
        models = await discovery.fetch_models()

        if models:
            discovery.display_models(models)
            selected_model = discovery.select_model(models, args.model)
            if selected_model:
                config.llm.model = selected_model
            else:
                print("\n  No model selected. Exiting.")
                return
        else:
            print("\n  Could not fetch models. Using default or specified model.")
            if not args.model:
                print("  Please specify a model with --model")
                return

    # Override loop config
    config.loop.max_iterations = args.max_iterations
    config.loop.convergence_score = args.target_score

    # Override storage config
    config.storage.storage_dir = args.output_dir

    # Print connection info
    if not args.quiet:
        print(f"\n  Provider: Custom OpenAI-compatible")
        print(f"  Model: {config.llm.model}")
        print(f"  Base URL: {config.llm.base_url}")
        print()

    # Create orchestrator
    orchestrator = LoopOrchestrator(config)

    # Run the loop
    try:
        result = await orchestrator.run(
            task=args.task,
            requirements=args.requirements,
            initial_output=args.initial_output
        )

        # Print final summary
        print("\n" + "="*60)
        print("SESSION COMPLETE")
        print("="*60)
        print(f"\n  Task: {result.get('task', 'N/A')[:50]}...")
        print(f"  Final Score: {result.get('best_score', 0):.2f}/1.00")
        print(f"  Iterations: {result.get('total_iterations', 0)}")

        # Show score progression
        history = result.get("iteration_history", [])
        if len(history) > 1:
            first_score = history[0].get("score", 0)
            last_score = history[-1].get("score", 0)
            improvement = last_score - first_score
            print(f"  Improvement: +{improvement:.2f} ({first_score:.2f} → {last_score:.2f})")

        print(f"\n  Files saved:")
        print(f"    final_output.md    ← Open this to read your result")
        print(f"    session_summary.md ← Overview of the improvement process")
        print(f"    final_result.json  ← Raw data for developers")
        print("="*60)

    except KeyboardInterrupt:
        print("\n\nLoop interrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\nError: {e}")
        if args.quiet:
            print("Run without --quiet for detailed error information.")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
