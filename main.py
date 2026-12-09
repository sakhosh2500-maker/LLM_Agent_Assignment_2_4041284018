import argparse
import asyncio
import json

from dotenv import load_dotenv

from pipeline import generate_story


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    load_dotenv()  # reads AVALAI_API_KEY / AVALAI_BASE_URL / AVALAI_MODEL from .env if present

    with open(args.input, encoding="utf-8") as f:
        data = json.load(f)

    result = asyncio.run(generate_story(data))

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
