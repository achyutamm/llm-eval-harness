# LLM Eval Harness

A small harness that compares two prompts on a fixed, labelled test set and reports accuracy, latency, tokens and cost.

## Why

"The new prompt feels better" is not a release decision. A prompt change is a code change, so it should be measured like one: same inputs, known expected outputs, numbers you can compare.

The use case here is triaging data-pipeline failures. Each error message is sorted into one of four labels, so it can go to the right fix:

| Label | Meaning | Usual fix |
|---|---|---|
| `AUTH` | Credentials or permissions problem | Update credentials or access |
| `NETWORK` | Source unreachable or too slow | Retry later |
| `SOURCE_CHANGE` | Source changed its structure or format | Update the extraction code |
| `DATA_QUALITY` | Structure is fine, values are wrong or missing | Check the data |

## How it works

```mermaid
flowchart LR
    A[Test set<br/>16 labelled errors] --> B[Prompt template<br/>A or B]
    B --> C[LLM<br/>temperature 0]
    C --> D[Scorer<br/>compare to expected label]
    D --> E[Report<br/>accuracy, per label, tokens, cost]
```

- `compare.py` puts each error message into each prompt template and sends it to the model.
- The answer is normalised (trimmed, upper-cased) and compared with the expected label.
- Tokens and time are taken from each API call. Cost uses the per-token prices you set in `.env`.
- The client works with any OpenAI-compatible API. It is currently set up for Groq with the model `openai/gpt-oss-120b`.

## Results

Run on 16 synthetic error messages, 4 per label.

| | Prompt A | Prompt B |
|---|---|---|
| Prompt style | One-line instruction | Definitions + rules + examples |
| Accuracy | 14/16 (88%) | 16/16 (100%) |
| Tokens in / out | 1,919 / 856 | 5,935 / 810 |
| Latency | ~0.5 s per call | ~0.5 s per call |
| Projected cost, 10,000 errors/month | ~$0.50 | ~$0.86 |

Cost uses Groq's listed price for this model: $0.15 per 1M input tokens and $0.60 per 1M output tokens. Two runs at temperature 0 gave identical answers.

**Accuracy per label**

| Label | Prompt A | Prompt B |
|---|---|---|
| AUTH | 4/4 | 4/4 |
| NETWORK | 4/4 | 4/4 |
| SOURCE_CHANGE | 3/4 | 4/4 |
| DATA_QUALITY | 3/4 | 4/4 |

**Prompt A's misses**

- #13, date in a new format (`25/11/2026`): expected `SOURCE_CHANGE`, got `DATA_QUALITY`.
- #16, job succeeded with 0 records: expected `DATA_QUALITY`, got `SOURCE_CHANGE`.

## What I learned

- **Per-label accuracy shows where a prompt fails.** 88% overall hides the real problem. Prompt A mixes up `SOURCE_CHANGE` and `DATA_QUALITY` and is fine on the other two labels.
- **Never use test rows as prompt examples.** If a test row appears in the prompt, the model has seen the answer and the score means nothing. Prompt B's examples are new messages, not copies of test rows.
- **Prompt B's 100% is optimistic.** Its rules were written after seeing the tricky rows (#5, #13, #16). It may be fitted to this test set. It needs a held-out set it has never been tuned on before the score can be trusted.

## Project structure

```
llm-eval-harness/
├── data/
│   └── pipeline_errors.csv   # 16 labelled test errors (id, error_message, expected)
├── prompts/
│   ├── prompt_a.txt          # one-line instruction
│   └── prompt_b.txt          # label definitions, rules and examples
├── reports/                  # empty for now (see Roadmap)
├── src/
│   ├── llm_client.py         # calls the LLM, returns answer, tokens and time
│   ├── compare.py            # runs both prompts and prints the report
│   └── hello.py              # setup check
├── tests/                    # empty for now
├── .env.example              # settings template, no secrets
└── requirements.txt
```

## Quickstart (Windows PowerShell)

```powershell
git clone https://github.com/<your-username>/llm-eval-harness.git
cd llm-eval-harness
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Open `.env` and add your own API key as `LLM_API_KEY`. To see costs, also add the prices per 1M tokens (otherwise cost shows as 0):

```
PRICE_INPUT_PER_M=0.15
PRICE_OUTPUT_PER_M=0.60
```

Then run:

```powershell
python -m src.compare
```

The script waits 2 seconds between calls to stay under free-tier rate limits, so a full run takes about a minute and a half.

## Roadmap

- Held-out test set that no prompt is tuned on
- Save each run's report to `reports/`
- Compare models, not only prompts
- CI quality gate: fail the build if accuracy drops
- Track cost and latency over time

## Notes

All data in this repo is synthetic. It contains no client or company data.

## Author

Achyutam Mehta – https://www.linkedin.com/in/achyutam-mehta-23b72466/

## License

MIT. See [LICENSE](LICENSE).
