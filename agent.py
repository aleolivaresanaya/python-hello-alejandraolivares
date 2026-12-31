import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

API_URL = "http://127.0.0.1:8000"
MODEL = "openai/gpt-oss-120b"
MAX_ITERATIONS = 10

LOG_FILE = Path(__file__).resolve().parent / "conversation_log.csv"

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)


def log_event(actor, message, tool_call=""):
    write_header = not LOG_FILE.exists() or LOG_FILE.stat().st_size == 0

    with LOG_FILE.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["actor", "message", "tool_call", "timestamp"],
        )

        if write_header:
            writer.writeheader()

        writer.writerow({
            "actor": actor,
            "message": message,
            "tool_call": tool_call,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })


def api_request(method, endpoint, data=None):
    body = json.dumps(data).encode("utf-8") if data is not None else None

    request = Request(
        API_URL + endpoint,
        data=body,
        headers={"Content-Type": "application/json"},
        method=method,
    )

    try:
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))

    except HTTPError as error:
        return {
            "error": error.code,
            "detail": error.read().decode("utf-8"),
        }

    except URLError:
        return {"error": "Inventory API is unavailable"}


def list_products():
    return api_request("GET", "/inventory")


def create_product(name, quantity, unit):
    return api_request(
        "POST",
        "/inventory",
        {
            "name": name,
            "quantity": quantity,
            "unit": unit,
        },
    )


def update_stock(product_id, delta):
    return api_request(
        "PATCH",
        f"/inventory/{product_id}",
        {"delta": delta},
    )


def get_low_stock_alerts(threshold=10):
    return api_request(
        "GET",
        f"/inventory/alerts?threshold={threshold}",
    )


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_products",
            "description": "List all products and their current stock.",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_product",
            "description": "Register a new product in the inventory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "quantity": {"type": "number"},
                    "unit": {"type": "string"},
                },
                "required": ["name", "quantity", "unit"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_stock",
            "description": (
                "Update an existing product. Use a positive delta "
                "for deliveries and a negative delta for sales."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "integer"},
                    "delta": {"type": "number"},
                },
                "required": ["product_id", "delta"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_low_stock_alerts",
            "description": "List products below the stock threshold.",
            "parameters": {
                "type": "object",
                "properties": {
                    "threshold": {
                        "type": "number",
                        "description": "Minimum stock threshold. Default: 10.",
                    },
                },
            },
        },
    },
]


AVAILABLE_TOOLS = {
    "list_products": list_products,
    "create_product": create_product,
    "update_stock": update_stock,
    "get_low_stock_alerts": get_low_stock_alerts,
}


messages = [
    {
        "role": "system",
        "content": (
            "You are an inventory assistant for a coffee supplies store. "
            "Respond in the user's language. "
            "Use the available tools to obtain real inventory data. "
            "Never invent products, quantities or product IDs. "
            "List products first when you need to identify a product ID. "
            "Use positive stock changes for deliveries and negative "
            "stock changes for sales. "
            "Only modify inventory when the user requests it. "
            "Ask for clarification when necessary. "
            "Do not confirm an operation if the tool returns an error. "
            "If asked whether stock is enough for the week, request "
            "expected weekly consumption if it is unknown."
        ),
    }
]


def run_agent(user_input):
    messages.append({
        "role": "user",
        "content": user_input,
    })

    log_event("user", user_input)

    for _ in range(MAX_ITERATIONS):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )

        assistant_message = response.choices[0].message

        if assistant_message.tool_calls:
            messages.append({
                "role": "assistant",
                "content": assistant_message.content,
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.function.name,
                            "arguments": call.function.arguments,
                        },
                    }
                    for call in assistant_message.tool_calls
                ],
            })

            for call in assistant_message.tool_calls:
                tool_name = call.function.name

                log_event(
                    "agent",
                    call.function.arguments,
                    tool_name,
                )

                try:
                    arguments = json.loads(call.function.arguments)
                    tool = AVAILABLE_TOOLS.get(tool_name)

                    if tool is None:
                        result = {"error": "Unknown tool"}
                    else:
                        result = tool(**arguments)

                except Exception as error:
                    result = {"error": str(error)}

                result_text = json.dumps(
                    result,
                    ensure_ascii=False,
                )

                log_event("tool", result_text, tool_name)

                messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": result_text,
                })

        else:
            final_response = (
                assistant_message.content or "No response received."
            )

            messages.append({
                "role": "assistant",
                "content": final_response,
            })

            log_event("agent", final_response)

            return final_response

    final_response = "Se alcanzó el límite de iteraciones del agente."

    messages.append({
        "role": "assistant",
        "content": final_response,
    })

    log_event("agent", final_response)

    return final_response


def main():
    print("Inventory AI Assistant")
    print("Escribe 'salir' para terminar.")

    while True:
        try:
            user_input = input("\nCarla: ").strip()

            if user_input.lower() in ("salir", "exit", "quit"):
                print("Hasta luego.")
                break

            if not user_input:
                continue

            answer = run_agent(user_input)
            print(f"\nAgente: {answer}")

        except (KeyboardInterrupt, EOFError):
            print("\nHasta luego.")
            break

        except Exception as error:
            message = f"Error: {error}"
            log_event("agent", message)
            print(message)


if __name__ == "__main__":
    main()