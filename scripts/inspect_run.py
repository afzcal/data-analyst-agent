"""Run the full pipeline on one CSV and show what each stage did.

Run from the repo root: poetry run python scripts/inspect_run.py data/messy_shifted.csv

Unlike example_usage.py, it also prints the cleaning stage's retries, its
last error, the column types before and after, and the cleaning function the
LLM wrote, so you can see why a run stopped or went on to the EDA.
"""

import logging
import sys
import warnings

warnings.filterwarnings("ignore", category=FutureWarning)
logging.basicConfig(level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)

import pandas as pd
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from data_analyst_agent import DataAnalystAgent


def main(csv_path):
    load_dotenv()
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, max_tokens=2000, timeout=120, max_retries=1)
    agent = DataAnalystAgent(model=llm)
    agent.invoke_workflow(csv_path, user_instructions="Apply standard cleaning, then keep types consistent.")
    response = agent.response

    print("\n=== PII check ===")
    print("Flagged columns:", agent.get_pii_flags() or "none")

    cleaning = response.get("cleaning_response", {})
    print("\n=== Cleaning ===")
    if not cleaning:
        print("Did not run.")
    else:
        print("Retries used:", cleaning.get("retry_count"), "of", cleaning.get("max_retries"))
        print("Last error:", cleaning.get("data_cleaner_error") or "none")
        raw = pd.DataFrame(response["data_raw"])
        print("Raw shape:", raw.shape)
        print("Raw types:", raw.dtypes.astype(str).to_dict())
        cleaned = agent.get_data_cleaned()
        if cleaned is not None:
            print("Cleaned shape:", cleaned.shape)
            print("Cleaned types:", cleaned.dtypes.astype(str).to_dict())
            print(cleaned.head(10).to_string())
        print("\n--- Cleaning function the LLM wrote (last version) ---")
        print(cleaning.get("data_cleaner_function"))

    print("\n=== EDA ===")
    if not response.get("eda_response"):
        print("Did not run (skipped by route_after_cleaning).")
    else:
        print("Summary:", agent.get_eda_summary())
        for i, item in enumerate(agent.get_eda_recommendations() or [], start=1):
            print(f"{i}. {item}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/messy_shifted.csv")
