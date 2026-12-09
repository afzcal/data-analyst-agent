# DataAnalystAgent

A lightweight orchestration layer that chains two existing LangGraph projects into a single pipeline:

1. **`data-cleaning-agent`**: LLM-driven data cleaning
2. **`eda-workflow`**: automated first-pass exploratory data analysis

Flow: **raw CSV → PII guardrail → clean data → EDA report**

## Why this project exists

`DataAnalystAgent` demonstrates agent-to-agent orchestration without rewriting either sub-project. The parent graph handles state passing, input guardrails (PII detection), and conditional routing (e.g. blocking the pipeline when PII is found, or skipping EDA when cleaning fails).

## What I built

The starter left three pieces in `data_analyst_agent/orchestrator.py` to fill in:

| Piece | What it does |
|---|---|
| `run_eda_node` | Hands the cleaned data to the EDA sub-graph under the name it expects (`dataframe`), with empty results, observations, summary, and recommendations, and keeps its whole response as `eda_response`, where the getters read it. |
| `route_after_cleaning` | Goes on to the EDA only when there is cleaned data **and** no cleaning error. The cleaning agent can end its last retry with failed checks and still hold that output, so checking for cleaned data alone would send it on. |
| The graph | `pii_check` → `clean_data` → `run_eda`, with an exit to the end after each of the first two. |

```
__start__ -> pii_check
pii_check -> clean_data  or  __end__
clean_data -> run_eda    or  __end__
run_eda   -> __end__
```

The two sub-projects are my own: the Module 03 cleaning agent (https://github.com/afzcal/data-cleaning-agent) and the lesson 4 EDA workflow (https://github.com/afzcal/eda-workflow).

## Setup

### Prerequisites
- Python 3.10 or 3.11
- Poetry
- OpenAI API key

### Link your Week 3 and Week 4 projects
Open `pyproject.toml` and point these two paths at your own Week 3 and Week 4 project folders (relative to this folder):

```toml
data-cleaning-agent = { path = "../data-cleaning-agent-start", develop = true }
eda-workflow = { path = "../eda-workflow-start", develop = true }
```

### Install
From this folder:

```bash
poetry lock
poetry install
```

Copy the example environment file and fill in your key:

```bash
cp .env.example .env
```

Then edit `.env` and set your OpenAI API key:

```bash
OPENAI_API_KEY=sk-your-key-here
```

## Run example

```bash
poetry run python example_usage.py
```

Output of a run on the sample cafe data (2026-12-08, `gpt-4o-mini`):

![Example run on the cafe data](docs/example_run_cafe.png)

To see what each stage did on any CSV (the cleaning retries, its last error, the column types before and after, and the cleaning function the LLM wrote):

```bash
poetry run python scripts/inspect_run.py data/messy_shifted.csv
```

## Tests

```bash
poetry run pytest
```

The tests check the two early exits without calling an LLM: a stand-in model returns a cleaning function that always crashes, with retries set to 0. `scripts/make_test_data.py` writes the test files in `data/`.

| File | What happens |
|---|---|
| `test_pii_email.csv` | `email` is flagged; the run stops before cleaning. |
| `test_pii_mixed.csv` | `customer_name`, `Phone Number`, and `SSN` are flagged; the run stops before cleaning. |
| `test_pii_name_only.csv` | `customer_name` is flagged; the run stops before cleaning. The starter's patterns had nothing for names, so I added two: a column called just `name`, and names such as `first_name` or `customer_name`. Columns such as `product_name` still pass. The guardrail checks column names only, not values. |
| 10 cafe rows, forced cleaning failure | Cleaning ends with an error, and the EDA is skipped. |

Two deliberately messy files are for trying the full pipeline by hand with the real LLM:

- `messy_shifted.csv` mixes types and formats in most columns (numbers, quoted numbers, and words in one; dates written 11 ways in another), and three rows lost a comma, so their values slid one column left. On 2026-12-08 the cleaning agent failed its checks on all 4 tries, and the run stopped before the EDA.
- `messy_extra_commas.csv` has two rows with one field more than the header. `pd.read_csv` raises an error before the PII check runs.

## Project structure

```text
data-analyst-agent/
├── data/
│   ├── cafe_sales.csv
│   ├── test_pii_*.csv         # Three files for the PII tests
│   └── messy_*.csv            # Two deliberately messy files
├── data_analyst_agent/
│   ├── __init__.py
│   ├── guardrails.py
│   └── orchestrator.py
├── docs/
│   └── example_run_cafe.png   # Output of a run on the sample data
├── scripts/
│   ├── inspect_run.py         # Shows what each stage of a run did
│   └── make_test_data.py      # Writes the test files in data/
├── tests/
│   └── test_early_exits.py    # The PII and cleaning-failure exits, no LLM calls
├── .env.example
├── example_usage.py
├── pyproject.toml
└── README.md
```

- **`orchestrator.py`** — The orchestrator, with the starter's TODOs filled in.
- **`guardrails.py`** — PII column detection guardrail.

## Graph visualization

Running `example_usage.py` generates a `graph.png` diagram of the orchestration graph.

## LangSmith (optional)

To enable tracing, set the LangSmith variables in your `.env` file. If they are not set, the pipeline runs normally without tracing.

## Notes
- Both sub-projects are linked as **local path dependencies** in `pyproject.toml`. When you run `poetry install`, Poetry resolves them from those local paths rather than from PyPI.
- A PII guardrail runs before any LLM call and blocks the pipeline if sensitive columns are detected.
- If cleaning fails, EDA is skipped.
