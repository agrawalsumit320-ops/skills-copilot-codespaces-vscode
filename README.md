# AI Chat Assistant

A responsive chat application built with FastAPI and vanilla HTML, CSS, and JavaScript. It uses the OpenAI Chat Completions API and keeps recent conversation turns in server memory for each browser session.

## Requirements

- Python 3.10 or newer
- An OpenAI API key

## Setup

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

   On Windows, activate it with `.venv\Scripts\activate`.

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and set `API_KEY` to your OpenAI API key. `MODEL` is optional and defaults to `gpt-4o-mini`.

4. Start the server:

   ```bash
   uvicorn app:app --reload
   ```

5. Open <http://127.0.0.1:8000>.

The `.env` file is excluded from Git. Session history is held in memory and is lost when the server restarts; each session retains its latest 20 messages.

## API

`POST /chat` accepts a JSON body such as `{"message": "Hello"}` and returns `{"reply": "..."}`. A secure, HTTP-only session cookie keeps the conversation associated with the browser.

## Tests

Run the focused backend tests with:

```bash
python -m unittest discover -s tests
```
