# Text-to-SQL Assistant

A natural-language-to-SQL prototype that combines a Streamlit interface, SQLite schema context, uploaded documents and a Gemini-backed SQL generator.

`Python` · `Streamlit` · `SQLite` · `pandas` · `Gemini API`

## Architecture

| Path | Role |
| --- | --- |
| [`app.py`](app.py) | Streamlit workspace and session state |
| [`sql_generator.py`](sql_generator.py) | Schema introspection and model prompts |
| [`document_processor.py`](document_processor.py) | Uploaded-document extraction |
| [`sql.py`](sql.py) and [`check_db.py`](check_db.py) | Database utilities |
| [`requirements.txt`](requirements.txt) | Dependencies |

## Quick start

```bash
python -m venv .venv
# Activate your virtual environment.
python -m pip install -r requirements.txt
streamlit run app.py
```

Use an isolated disposable database and non-sensitive sample documents. Review generated SQL before executing it, and check provider/model availability before configuring a key. SQL generation sends the question and table/column metadata (not sample rows/default values) to Gemini. Documents and query result rows are excluded unless explicitly enabled in the app. Results remain visible locally even with AI result summaries disabled. Do not enter sensitive information into questions or opt into sharing confidential rows/documents with an external provider.

## SQL execution safeguards

- SQLite opens in `mode=ro` with `query_only=ON`; an authorizer denies all operations except permitted SELECT/read/CTE actions and a limited set of read-only functions.
- Python's single-statement `execute()` rejects multiple statements. The app rejects non-SELECT/non-CTE requests, including writes, schema changes, PRAGMA, ATTACH and extension loading.
- Queries fail closed on exceeding 500 rows, approximately 1 MiB serialized results, or a 2-second SQLite execution budget. SQLite limits individual row/value and SQL sizes when Python 3.11+ is used (recommended). Add filters or LIMIT for large queries.
- The app summarizes actual executed results rather than generating and running a second query.
- These controls are defense-in-depth, not tenant isolation, data-access authorization, or a guaranteed hard resource sandbox. This remains a prototype; use only disposable non-sensitive databases until authentication, row-level access policy, concurrency/load and security review are complete. Provider availability and live deployment are not verified.

## Safety regressions

With requirements installed, run `python -m unittest discover -s tests -v`. Tests use temporary synthetic SQLite files and a fake model; they do not call Gemini or require an API key.


## Contributing

Review the implementation before proposing changes. Keep changes scoped to SQL validation, schema handling, safe query execution, and regression examples, include a reproducible example or validation step, and submit a pull request against the default branch. Never commit credentials or real user data.
