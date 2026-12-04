"""
Fetch American Community Survey (ACS) labor force data from the Census API.

Docs: https://www.census.gov/data/developers/data-sets/acs-1year.html

The ACS 1-year estimates give the most current annual snapshot; use the
5-year estimates instead if you need small-geography (county/tract) detail.
"""
import os
import json
from datetime import datetime

import requests
from dotenv import load_dotenv

load_dotenv()

CENSUS_API_KEY = os.getenv("CENSUS_API_KEY")
ACS_BASE_URL = "https://api.census.gov/data/{year}/acs/acs1"

# Example ACS variables:
# B23025_003E = Labor force (population 16+)
# B23025_005E = Unemployed
# B15003_022E = Population 25+ with a bachelor's degree
# B01001_001E = Total population
VARIABLES = {
    "labor_force": "B23025_003E",
    "unemployed": "B23025_005E",
    "bachelors_degree": "B15003_022E",
    "total_population": "B01001_001E",
}

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "census_raw.json")


def fetch_state_data():
    """Fetch the latest available ACS 1-year labor force / education data."""
    var_codes = ",".join(VARIABLES.values())
    params = {
        "get": f"NAME,{var_codes}",
        "for": "state:*",
    }
    if CENSUS_API_KEY:
        params["key"] = CENSUS_API_KEY
    else:
        print("WARNING: No CENSUS_API_KEY found in .env — proceeding "
              "unauthenticated with lower rate limits.")

    current_year = datetime.now().year
    for year in range(current_year - 1, current_year - 6, -1):
        response = requests.get(ACS_BASE_URL.format(year=year), params=params)
        if response.status_code == 404:
            continue
        response.raise_for_status()
        print(f"Using ACS {year} 1-year estimates.")
        return response.json()

    raise RuntimeError(
        f"No ACS 1-year estimates found for {current_year - 5}–{current_year - 1}."
    )


def main():
    print("Fetching the latest ACS 1-year estimates for all states...")
    raw = fetch_state_data()

    header, *rows = raw
    records = [dict(zip(header, row)) for row in rows]

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w") as f:
        json.dump(records, f, indent=2)

    print(f"Saved {len(records)} state records to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
