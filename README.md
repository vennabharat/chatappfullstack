# ChatApp Fullstack

A chat application with a Streamlit frontend and a FastAPI backend. The backend
uses an OpenAI chat model and exposes weather and cryptocurrency MCP tools.

## Run with Docker Compose

Create a `.env` file in this directory and set your OpenAI API key:

```dotenv
OPENAI_API_KEY=your_openai_api_key
```

Then start the frontend and backend:

```powershell
docker compose up --build
```

Open <http://localhost:8501>. The API is also available at
<http://localhost:8000>.

## Run locally

Install dependencies with `uv sync`, then set `OPENAI_API_KEY` in your
environment. Start the backend in one terminal:

```powershell
uv run uvicorn chatapp.BackEnd.app:app --host 127.0.0.1 --port 8000
```

Start the frontend in a second terminal:

```powershell
uv run streamlit run src/chatapp/FrontEnd/index.py
```

The frontend uses `http://127.0.0.1:8000/chat` by default. Set `CHAT_API_URL`
to use a different backend URL.

## Tests

Run the backend tests with `uv run --with pytest pytest -q`.
