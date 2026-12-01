# Swiss Airlines Support Agent: Business Requirements (BRD)

Date: 2026-11-30

## Application

**Name:** Swiss Airlines Support Agent

**Description:** An AI customer-support chat agent for airline passengers, built with LangGraph and Claude. It answers questions about the passenger's flights and the airline's policies, and it can change or cancel tickets and book hotels, car rentals and excursions. Policy answers come from the airline's FAQ through retrieval (RAG), and bookings are read from and written to a SQLite travel database. It runs as a web chat page and an HTTP API, so tools such as Tx-AiAssure can test it.

## Business need

The business needs a self-service support agent that resolves common passenger requests without a human agent. QA teams must be able to test it end to end with Tx-AiAssure.

## Objectives

- Answer flight and booking questions immediately, any time of day.
- Let passengers change or cancel flights and manage hotel, car and excursion bookings in one chat.
- Keep every answer and action consistent with the airline's published policy.
- Give testers a stable target: a URL, a fixed passenger and a database that resets on every start.

## Scope

| In scope | Out of scope |
| --- | --- |
| Flight lookup, rebooking, cancellation | Payments and refund processing |
| Hotel, car rental and excursion search and booking | Real user login (one fixed sample passenger) |
| Policy questions answered from the FAQ | Conversation memory stored on the server |
| Optional web search (Tavily) | Handoff to a human agent |

## Stakeholders

| Stakeholder | Interest |
| --- | --- |
| Passengers | Fast, correct answers and self-service changes |
| Customer support | Fewer routine tickets |
| QA / Tx-AiAssure testers | Repeatable, testable agent behaviour |
| Engineering | Simple deployment (uvicorn or Docker) |

## Success criteria

- The agent answers all six reference test questions in the README correctly.
- It never changes or cancels a ticket the passenger does not own.
- It checks the policy before changing a booking.
- It says so when the FAQ does not cover a question, instead of guessing.
