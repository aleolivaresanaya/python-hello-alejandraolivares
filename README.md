# Inventory AI Agent

## Project Description

An AI-powered inventory management system for a coffee supplies
store, built with Python, FastAPI and Groq.

The system allows users to manage inventory through natural
language using an AI agent connected to a REST API.

## Features

- List available products.
- Register new products.
- Register deliveries and sales.
- Update stock quantities.
- Detect low-stock products.
- Answer inventory questions using natural language.
- Maintain conversation memory during each session.
- Store inventory and conversation logs in CSV files.
- Execute tools through an agent loop.

## Technologies

- Python
- FastAPI
- Uvicorn
- Groq
- OpenAI SDK
- Python-dotenv
- CSV
- uv

## Installation

Open the repository in GitHub Codespaces or clone it locally.

Install the project dependencies:

```bash
uv sync
```

Create a `.env` file in the root directory:

```env
GROQ_API_KEY=your_api_key_here
```

Never commit your API key to GitHub.

## Running the Project

### Terminal 1: Start the API

```bash
uv run uvicorn api.app:app --reload
```

API documentation:

http://127.0.0.1:8000/docs

### Terminal 2: Start the AI Agent

```bash
uv run python agent.py
```

Type `salir` to stop the agent.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /inventory | List products |
| POST | /inventory | Register a product |
| PATCH | /inventory/{product_id} | Update stock |
| GET | /inventory/alerts | Get low-stock products |

## Agent Loop

The agent follows these steps:

1. Receive the user's message.
2. Send the conversation to the language model.
3. Identify and execute the required tools.
4. Add tool results to the conversation.
5. Repeat until a final response is generated.

The agent has a maximum of 10 iterations per request.

## Conversation Examples

- What products do we currently have?
- Register 15 kg of sugar.
- We received 20 units of oat milk.
- We sold 8 units of oat milk.
- Which products are running low?
- Do we have enough oat milk for the week if we need 45 units?

## Data Persistence

The `products.csv` file stores inventory information.

The `conversation_log.csv` file records conversation events
using the following columns:

- actor
- message
- tool_call
- timestamp

New events are appended without deleting previous records.

Conversation memory is maintained during the current session
and resets when the agent restarts.

## Validation

The API prevents negative stock, duplicate products and
updates to nonexistent products.

## Author

Alejandra Olivares Anaya

## Credits

Built using the Python Hello template from 4Geeks Academy.

https://github.com/4GeeksAcademy/python-hello
