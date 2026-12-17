"""Run paired live evaluation against a bank seeded with the QuickBite history."""
import argparse
import json
import os

from dotenv import load_dotenv

from demo import SCENARIOS, scenario_metrics
from intelligence import Memory, ServiceError, recommend


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, choices=range(1, len(SCENARIOS) + 1),
                        default=len(SCENARIOS), metavar="N")
    args = parser.parse_args()
    memory = Memory(os.getenv("HINDSIGHT_BANK", "pulsemind-demo"))
    failures = 0
    for number, (category, text) in enumerate(SCENARIOS[:args.limit], 1):
        question = f"For this new {category} report, what should we investigate first? {text}"
        records = [{"id": f"held-out-{number:02}", "text": text, "category": category}]
        result = {"scenario": number, "input": text}
        for mode, client in (("memory_off", None), ("memory_on", memory)):
            try:
                response = recommend(question, records, client)
                result[mode] = {"metrics": scenario_metrics(category, *response),
                                "recommendation": response[0], "evidence": response[1]}
            except ServiceError as exc:
                failures += 1
                result[mode] = {"error": str(exc)}
        print(json.dumps(result, ensure_ascii=True), flush=True)
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
