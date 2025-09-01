import time
import requests
import pandas as pd
import os
from datetime import datetime

BACKEND_URL = "http://localhost:8000/generate_query"
# Ensure reports directory exists
os.makedirs("reports", exist_ok=True)

def call_backend_with_retry(query, max_retries=3, base_delay=5):
    """Call backend with retries and exponential backoff."""
    for attempt in range(1, max_retries + 1):
        try:
            response = requests.post(
                BACKEND_URL,
                json={"query": query},
                timeout=30
            )
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 429:  # Rate limit
                wait_time = base_delay * attempt
                print(f"⚠️ Rate limited. Retrying in {wait_time}s (attempt {attempt}/{max_retries})...")
                time.sleep(wait_time)
            else:
                print(f"⚠️ Error {response.status_code}: {response.text}")
                return {"error": response.text}
        except requests.exceptions.RequestException as e:
            wait_time = base_delay * attempt
            print(f"⚠️ Request failed: {e}. Retrying in {wait_time}s...")
            time.sleep(wait_time)

    return {"error": "Max retries exceeded"}

def run_tests(excel_file="TestCases.xlsx"):
    # Load test cases
    df = pd.read_excel(excel_file)
    results = []

    for i, row in df.iterrows():
        test_id = row["Test Case ID"]
        nl_query = row["Natural Language Query"]

        print(f"\n▶ Running Test {test_id}: {nl_query}")

        # Call backend with retry
        start_time = time.time()
        result = call_backend_with_retry(nl_query)
        duration = round(time.time() - start_time, 2)

        sql = result.get("sql", "") if result and not result.get("error") else ""
        error = result.get("error", "")

        results.append({
            "Test Case ID": test_id,
            "Natural Language Query": nl_query,
            "Generated SQL": sql,
            "Error": error,
            "Duration (s)": duration,
            "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

        # Wait 5 seconds between test cases to avoid rate limits
        time.sleep(5)

    # Save results as HTML
    results_df = pd.DataFrame(results)
    html_file = "reports/test_report.html"
    results_df.to_html(html_file, index=False, escape=False)

    print(f"\n✅ Test run complete. Report saved to {html_file}")


if __name__ == "__main__":
    run_tests()
