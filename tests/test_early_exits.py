"""The pipeline's two early exits, checked without calling an LLM.

A stand-in model always returns a cleaning function that crashes, and
retries are set to 0, so any run that gets past the PII check fails its
cleaning on the first try. The test CSVs come from scripts/make_test_data.py.
"""

from pathlib import Path

import pandas as pd
import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from data_analyst_agent import DataAnalystAgent
from data_analyst_agent.guardrails import check_pii_columns

DATA = Path(__file__).resolve().parent.parent / "data"

CRASHING_CLEANER = (
    "```python\n"
    "def data_cleaner(data_raw):\n"
    "    raise ValueError('forced cleaning failure')\n"
    "```"
)


def run(csv_path):
    agent = DataAnalystAgent(model=FakeListChatModel(responses=[CRASHING_CLEANER]))
    agent.invoke_workflow(str(csv_path), max_retries=0)
    return agent


@pytest.mark.parametrize(
    "file_name, flagged",
    [
        ("test_pii_email.csv", ["email"]),
        ("test_pii_mixed.csv", ["customer_name", "Phone Number", "SSN"]),
        ("test_pii_name_only.csv", ["customer_name"]),
    ],
)
def test_pii_columns_stop_the_pipeline_before_cleaning(file_name, flagged):
    agent = run(DATA / file_name)
    assert agent.get_pii_flags() == flagged
    assert agent.response["cleaning_response"] == {}
    assert agent.get_data_cleaned() is None
    assert agent.get_eda_summary() is None


def test_name_patterns_catch_people_but_not_products():
    people = ["name", "Name", "customer_name", "First Name", "last-name", "fullname", "surname", "username"]
    things = ["product_name", "item_name", "store_name", "file_name", "Item", "Transaction ID"]
    assert check_pii_columns(people) == people
    assert check_pii_columns(things) == []


def test_failed_cleaning_skips_the_eda(tmp_path):
    path = tmp_path / "cafe_10_rows.csv"
    pd.read_csv(DATA / "cafe_sales.csv").head(10).to_csv(path, index=False)
    agent = run(path)
    assert agent.get_pii_flags() == []
    assert "forced cleaning failure" in agent.response["cleaning_response"]["data_cleaner_error"]
    assert agent.response["eda_response"] == {}
    assert agent.get_eda_summary() is None
