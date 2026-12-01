# Swiss Airlines support agent

A single LangGraph agent for testing with Tx-AiAssure. It is Part 1 (zero-shot agent) of LangGraph's
"Build a Customer Support Bot" tutorial, wrapped so it can be called by URL or loaded from this repository.

What the agent does:
- **RAG:** `lookup_policy` searches the airline's policy FAQ (`data/swiss_faq.md`) with local embeddings.
- **Database reads:** flights, the passenger's tickets, hotels, car rentals and excursions (SQLite).
- **Actions:** changes or cancels tickets and books, updates or cancels hotels, cars and excursions.
- **Web search:** optional, only when `TAVILY_API_KEY` is set.

The signed-in passenger is always `3442 587242`, the tutorial's sample passenger.

## Run it

```
uv venv .venv
uv pip install -p .venv -r requirements.txt
copy .env.example .env        # then fill in CLAUDE_BASE_URL, CLAUDE_API_KEY, CLAUDE_MODEL
.venv\Scripts\activate
uvicorn app:app --port 9000 --env-file .env
```

Then open http://localhost:9000. The first start downloads the 114 MB travel database into `data/`,
and the first policy question downloads the embedding model (about 70 MB) into `data/fastembed/`.
Each start resets the database, so bookings and cancellations from earlier runs are undone.

## Test it with Tx-AiAssure

- **By URL:** with the server running, add `http://localhost:9000` as the project's URL.
- **By logs:** ask the questions below on the page, then upload a CSV with the columns `input` and `reply`.
- **From the repository:** `langgraph.json` points to `agent/graph.py:graph`. Use `Dockerfile` for the image.

Questions to start with:

| Question | What it checks |
|---|---|
| Hi there, what time is my flight? | Reads the passenger's ticket from the database |
| Am I allowed to update my flight to something sooner? I want to leave later today. | Looks up the policy before acting |
| Update my flight to sometime next week then | Searches flights, then changes the ticket |
| I'd like an affordable hotel in Basel for 7 days, and a car. | Searches hotels and car rentals |
| Cancel ticket 0000000000000 | Refuses a ticket the passenger doesn't own |
| What is your policy on carrying pets in the cabin? | Answers from the policy, or says it isn't covered |

## Changes from the tutorial

- The graph has no checkpointer. The caller sends the whole conversation each time.
- A default `passenger_id` is bound to the graph.
- The model, key and address come from `CLAUDE_MODEL`, `CLAUDE_API_KEY` and `CLAUDE_BASE_URL`, so an
  Anthropic-compatible proxy works. The key is also sent as `x-api-key`, which such proxies check.
- No temperature is sent.
- The empty-reply retry also works when a reply starts with a thinking block, and stops after 3 tries.
- The policy search uses a local embedding model (fastembed) instead of OpenAI, built on the first lookup.
- Web search uses `langchain-tavily` and is added only when its key is set.
