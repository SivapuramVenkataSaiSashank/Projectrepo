"""Run paired live evaluation against a bank seeded with the QuickBite history."""
import argparse
import json
import os
import sys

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
    for number, (category, text) in enumerate(SCENARIOS[:args.limit], 1):
        question = f"For this new {category} report, what should we investigate first? {text}"
        records = [{"id": f"held-out-{number:02}", "text": text, "category": category}]
        try:
            baseline = recommend(question, records)
            enabled = recommend(question, records, memory)
        except ServiceError as exc:
            print(f"Scenario {number} could not be completed. {exc}", file=sys.stderr)
            return 1
        print(json.dumps({
            "scenario": number, "input": text,
            "memory_off": {"metrics": scenario_metrics(category, *baseline),
                           "recommendation": baseline[0]},
            "memory_on": {"metrics": scenario_metrics(category, *enabled),
                          "recommendation": enabled[0], "evidence": enabled[1]},
        }, ensure_ascii=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
