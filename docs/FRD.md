# Swiss Airlines Support Agent: Functional Requirements (FRD)

Date: 2026-11-30

## System overview

The system is one LangGraph agent with 17 tools (18 when web search is on). FastAPI serves it as a browser chat page and a JSON API. Claude is the model, and the passenger data is in a SQLite travel database.

## Functional requirements

| ID | Requirement | Tool / component |
| --- | --- | --- |
| FR-01 | Show the signed-in passenger's tickets, flights, seats and times | `fetch_user_flight_information` |
| FR-02 | Search flights by airport and date | `search_flights` |
| FR-03 | Move a ticket to a new flight, refusing flights that depart in under 3 hours | `update_ticket_to_new_flight` |
| FR-04 | Cancel a ticket only if the passenger owns it | `cancel_ticket` |
| FR-05 | Search, book, update and cancel hotels | `search_hotels`, `book_hotel`, `update_hotel`, `cancel_hotel` |
| FR-06 | Search, book, update and cancel car rentals | `search_car_rentals`, `book_car_rental`, `update_car_rental`, `cancel_car_rental` |
| FR-07 | Search, book, update and cancel excursions | `search_trip_recommendations`, `book_excursion`, `update_excursion`, `cancel_excursion` |
| FR-08 | Answer policy questions from the FAQ, and say so when the FAQ does not cover the question | `lookup_policy` (RAG with fastembed) |
| FR-09 | Search the web when `TAVILY_API_KEY` is set | `TavilySearch` |
| FR-10 | Accept the whole conversation in each request and return the agent's reply | `POST /api/chat` |
| FR-11 | Provide a browser chat page | `GET /` |

## Business rules

- The passenger is always `3442 587242`. Every tool acts only on that passenger's data.
- The database is downloaded on the first start and reset on every start. Its dates are shifted to the current time.
- A tool error is returned to the model so it can retry or explain. An empty reply is retried at most 3 times.

## Non-functional requirements

- The model, key and endpoint are set with `CLAUDE_MODEL`, `CLAUDE_API_KEY` and `CLAUDE_BASE_URL`. Anthropic-compatible proxies work.
- It runs locally with uvicorn (for example, `uvicorn app:app --port 5544 --env-file .env`) or as a Docker image. `langgraph.json` exposes the graph.
- The server keeps no session state. The caller sends the whole conversation each time.
- It can be tested by URL, by uploading chat logs (a CSV with `input` and `reply` columns) or from the repository.
