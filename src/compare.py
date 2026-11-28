import csv
import os
import time

from dotenv import load_dotenv

from src.llm_client import call_llm

load_dotenv()

# ---- Settings ----
LABELS = ["AUTH", "NETWORK", "SOURCE_CHANGE", "DATA_QUALITY"]
PROMPTS = {"A": "prompts/prompt_a.txt", "B": "prompts/prompt_b.txt"}
DATA_FILE = "data/pipeline_errors.csv"
PRICE_IN = float(os.getenv("PRICE_INPUT_PER_M", "0"))
PRICE_OUT = float(os.getenv("PRICE_OUTPUT_PER_M", "0"))
MONTHLY_ERRORS = 10_000  # "what if we used this in production?"


def load_rows():
    with open(DATA_FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_prompt(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def clean(answer):
    """Make answers comparable: ' sds.\n' -> 'SDS', 'Source change' -> 'SOURCE_CHANGE'."""
    return (answer or "").strip().upper().rstrip(".").replace(" ", "_")


def run_prompt(template, rows):
    stats = {
        "correct": 0, "tokens_in": 0, "tokens_out": 0, "seconds": 0.0,
        "per_label": {label: [0, 0] for label in LABELS},  # label -> [correct, total]
        "wrong": [],
    }

    for row in rows:
        prompt = template.replace("{error_message}", row["error_message"])
        expected = row["expected"].strip()

        try:
            answer, t_in, t_out, secs = call_llm(prompt)
        except Exception as e:  # one failed call should not stop the whole run
            answer, t_in, t_out, secs = f"ERROR: {e}", 0, 0, 0.0

        got = clean(answer)
        stats["tokens_in"] += t_in
        stats["tokens_out"] += t_out
        stats["seconds"] += secs
        stats["per_label"][expected][1] += 1

        if got == expected:
            stats["correct"] += 1
            stats["per_label"][expected][0] += 1
        else:
            stats["wrong"].append((row["id"], expected, got))

        print(f"  #{row['id']:>2}  expected {expected:<14} got {got}")
        time.sleep(2)  # stay under the free-tier rate limit

    stats["cost"] = (stats["tokens_in"] / 1_000_000 * PRICE_IN
                     + stats["tokens_out"] / 1_000_000 * PRICE_OUT)
    return stats


def main():
    rows = load_rows()
    total = len(rows)
    results = {}

    for name, path in PROMPTS.items():
        print(f"\nRunning prompt {name} on {total} errors...")
        results[name] = run_prompt(load_prompt(path), rows)

    # 1. Summary
    print("\n=== Summary ===")
    print(f"{'Prompt':<8}{'Accuracy':<14}{'Avg sec':<10}{'Tokens in/out':<16}Cost (USD)")
    for name, s in results.items():
        acc = f"{s['correct']}/{total} ({s['correct'] / total:.0%})"
        tokens = f"{s['tokens_in']}/{s['tokens_out']}"
        print(f"{name:<8}{acc:<14}{s['seconds'] / total:<10.2f}{tokens:<16}{s['cost']:.6f}")

    # 2. Per-label accuracy
    print("\n=== Accuracy per label ===")
    print(f"{'Label':<16}" + "".join(f"Prompt {n:<5}" for n in results))
    for label in LABELS:
        line = f"{label:<16}"
        for s in results.values():
            c, t = s["per_label"][label]
            line += f"{c}/{t:<10}"
        print(line)

    # 3. Wrong answers
    print("\n=== Wrong answers ===")
    for name, s in results.items():
        print(f"Prompt {name}:")
        if not s["wrong"]:
            print("  none")
        for row_id, expected, got in s["wrong"]:
            print(f"  #{row_id}: expected {expected}, got {got}")

    # 4. Business view: cost at scale
    print(f"\n=== At {MONTHLY_ERRORS:,} pipeline errors per month ===")
    for name, s in results.items():
        monthly_cost = s["cost"] / total * MONTHLY_ERRORS
        right = round(s["correct"] / total * MONTHLY_ERRORS)
        print(f"Prompt {name}: ${monthly_cost:,.2f}/month | "
              f"~{right:,} routed correctly | ~{MONTHLY_ERRORS - right:,} need a human")


if __name__ == "__main__":
    main()