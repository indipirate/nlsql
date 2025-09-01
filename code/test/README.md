# Hackathon Test Runner

This project includes a test runner that uses natural language queries (from an Excel file) to generate SQL queries and produce a test report.

---

## 📂 Project Structure
```
src/ # Application code
test/ # Test scripts + TestCases.xlsx + /reports
```


---

## 🚀 Running Tests

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
    ```
2. start the backend
    ```bash
    uvicorn backend:app --reload.
    ```
3. start the test script
    ```bash
    python test/runTests.py
    ```

📊 Test Report

After running tests, open the report in your browser:

👉 View Latest Test Report in reports/test_report.html