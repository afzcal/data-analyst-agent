"""Write the CSVs used to test the pipeline's early exits.

Run from the repo root: poetry run python scripts/make_test_data.py

PII files: the first 10 rows of data/cafe_sales.csv plus made-up personal
columns (example.com emails, 555 phone numbers, SSNs in the 900 range,
which are never issued).

- data/test_pii_email.csv: email
- data/test_pii_mixed.csv: customer_name, Phone Number, and SSN
- data/test_pii_name_only.csv: customer_name only

Messy files: orders where two columns are fine and the rest mix types and
formats on purpose.

- data/messy_shifted.csv: three rows lost a comma, so their values slid one
  column to the left. pandas reads the file without complaint.
- data/messy_extra_commas.csv: the same, plus two rows with an extra comma,
  so they have more fields than the header. pandas refuses to read it.
"""

import csv
import io
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"

NAMES = ["Ana Lopez", "Ben Carter", "Cal Moreno", "Dee Patel", "Eli Novak",
         "Fay Okafor", "Gus Romero", "Hal Kim", "Ivy Chen", "Jo Silva"]


def write_pii_files():
    lines = (DATA / "cafe_sales.csv").read_text().splitlines()
    header, rows = next(csv.reader([lines[0]])), list(csv.reader(lines[1:11]))
    first = [n.split()[0].lower() for n in NAMES]
    extras = {
        "test_pii_email.csv": {"email": [f"{f}@example.com" for f in first]},
        "test_pii_mixed.csv": {
            "customer_name": NAMES,
            "Phone Number": [f"555-01{i:02d}" for i in range(10)],
            "SSN": [f"9{i:02d}-12-34{i:02d}" for i in range(10)],
        },
        "test_pii_name_only.csv": {"customer_name": NAMES},
    }
    for name, columns in extras.items():
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(header + list(columns))
        for i, row in enumerate(rows):
            writer.writerow(row + [values[i] for values in columns.values()])
        (DATA / name).write_text(out.getvalue())


# order_id and store are clean. mixed_value holds numbers, text, timestamps,
# and blanks. amount holds numbers, numbers in literal quotes, numbers in words
# (with and without quotes), and money text. event_time holds timestamps to
# the millisecond, second, and minute, plain dates, quoted dates, and Unix
# times in milliseconds and seconds.
MIXED = ["42", "see notes", "2024-03-05 14:22:31", "", "NaN", "17", "n/a",
         "3.5", "unknown", "2024/03/06", "-8", "N/A"]
AMOUNT = ["12", '"12"', "twelve", '"twelve"', "12.50", "$12", " 12 ",
          "1,200", "Twelve Dollars", '"7.25"', "seven", "0"]
EVENT = ["2024-03-05 14:22:31.123", "2024-03-05 14:22", "2024-03-05",
         '"2024-03-05"', "1709648551123", "1709648551", "2024-03-05T14:22:31Z",
         "03/06/2024 2:22 PM", '"1709734951"', "2024-03-07 09:15:00",
         "Mar 7, 2024", ""]
NOTES = ["", "late, refunded", "ok", "", "card declined", "",
         "VIP", "", "duplicate?", "", "ok", ""]
STORES = ["Downtown", "Airport", "Mall"]


def messy_rows():
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["order_id", "store", "mixed_value", "amount", "event_time", "notes"])
    for i in range(30):
        writer.writerow([f"O-{i + 1:03d}", STORES[i % 3], MIXED[i % 12],
                         AMOUNT[(i * 5) % 12], EVENT[(i * 7) % 12], NOTES[i % 12]])
    return out.getvalue()


# A lost comma merges two fields, so every later value slides one column left.
SHIFTED = [
    "O-031,Airport 42,12,2024-03-08,ok\n",
    "O-032,Mall,seven 1709648551,2024-03-08 10:00\n",
    "O-033,Downtown,n/a,$15 2024-03-09\n",
]
# An unquoted comma inside a value adds a field the header doesn't have.
EXTRA = [
    "O-034,Airport,17,12,2024-03-10,late, refunded\n",
    "O-035,Mall,3.5,twelve,2024-03-10,card, declined, retried\n",
]


def main():
    write_pii_files()
    shifted = messy_rows() + "".join(SHIFTED)
    (DATA / "messy_shifted.csv").write_text(shifted)
    (DATA / "messy_extra_commas.csv").write_text(shifted + "".join(EXTRA))
    print("Wrote 5 files to", DATA)


if __name__ == "__main__":
    main()
