# Task API

## Run it in VS Code
1. Install Python 3.10 or newer (on Windows, tick "Add Python to PATH").
2. Unzip this folder. In VS Code: File > Open Folder > task-api.
3. Terminal > New Terminal, then:

Windows:

    python -m venv venv
    venv\Scripts\python -m pip install -r requirements.txt
    venv\Scripts\python -m uvicorn app.main:app --reload

Mac / Linux:

    python3 -m venv venv
    venv/bin/python -m pip install -r requirements.txt
    venv/bin/python -m uvicorn app.main:app --reload

4. Open http://127.0.0.1:8000/docs to try the endpoints. Press Ctrl+C to stop.

## Run the tests
Windows: `venv\Scripts\python -m pytest`
Mac / Linux: `venv/bin/python -m pytest`
