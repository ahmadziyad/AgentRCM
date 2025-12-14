# User Testing Guide for AgentRCM

This guide provides steps to run the Compliance Monitoring Agent server and test its endpoints using the Swagger UI.

## 1. Starting the Server

To start the server with the Swagger UI enabled, run the following command in your terminal:

```bash
python run_swagger.py
```

You should see output indicating that the server is running, typically on `http://0.0.0.0:8000`.

## 2. Accessing Swagger UI

Open your web browser and navigate to:

[http://localhost:8000/docs](http://localhost:8000/docs)

You will see the interactive API documentation where you can test each endpoint.

## 3. Testing Endpoints

Here are the steps to test each available endpoint:

### A. Query Compliance (`/query_compliance`)

Ask a question about regulatory topics.

1.  Click on **POST /query_compliance**.
2.  Click **Try it out**.
3.  Enter a JSON payload in the Request body:
    ```json
    {
      "question": "What are the requirements for title insurance in California?",
      "max_sources": 3
    }
    ```
4.  Click **Execute**.
5.  Check the **Response body** for the answer and citations.

### B. Get Recent Alerts (`/get_recent_alerts`)

View recent compliance alerts.

1.  Click on **POST /get_recent_alerts**.
2.  Click **Try it out**.
3.  Enter a JSON payload (optional filters):
    ```json
    {
      "limit": 5,
      "severity": "high"
    }
    ```
    *Note: You can remove "severity" to see all alerts.*
4.  Click **Execute**.

### C. Search Documents (`/search_documents`)

Search for specific regulatory documents.

1.  Click on **POST /search_documents**.
2.  Click **Try it out**.
3.  Enter a JSON payload:
    ```json
    {
      "query": "underwriting manual",
      "top_k": 3
    }
    ```
4.  Click **Execute**.

### D. Analyze Policy (`/analyze_policy`)

Analyze a policy text for compliance gaps.

1.  Click on **POST /analyze_policy**.
2.  Click **Try it out**.
3.  Enter a JSON payload with sample policy text:
    ```json
    {
      "policy_text": "All underwriting decisions must be approved by a manager. Title insurance policies shall be issued within 24 hours of closing. No specific disclosure requirements are mentioned.",
      "max_sources": 5
    }
    ```
4.  Click **Execute**.
5.  Review the analysis report in the response.

## 4. Troubleshooting

-   **Server not starting?** Ensure all dependencies are installed and you are in the correct virtual environment.
-   **"RAG pipeline not initialized"?** The server initializes services on startup. If you see this error, check the console logs for initialization errors.
