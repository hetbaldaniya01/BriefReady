"""Run the analysis from the terminal:
    python -m app.ai.cli samples/ecommerce.txt
    python -m app.ai.cli --rules-only < request.txt
"""

import argparse
import sys

from .engine import analyze_request
from .llm import ChatCompletionsClient


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Analyse a project request.")
    parser.add_argument("file", nargs="?", help="text file containing the request (default: stdin)")
    parser.add_argument("--rules-only", action="store_true", help="skip the AI even if LLM_API_KEY is set")
    args = parser.parse_args(argv)

    if args.file:
        with open(args.file, encoding="utf-8") as handle:
            source = handle.read()
    else:
        source = sys.stdin.read()

    extractor = None if args.rules_only else ChatCompletionsClient.from_env()
    result = analyze_request(source, extractor)
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
