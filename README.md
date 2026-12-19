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

Use an isolated disposable database and non-sensitive sample documents. Review generated SQL before executing it, and check provider/model availability before configuring a key. The generator includes schema and sample-row context in its model prompt; never submit sensitive or proprietary data without authorization. The prototype is not a hardened read-only query service.


## Contributing

Review the implementation before proposing changes. Keep changes scoped to SQL validation, schema handling, safe query execution, and regression examples, include a reproducible example or validation step, and submit a pull request against the default branch. Never commit credentials or real user data.
