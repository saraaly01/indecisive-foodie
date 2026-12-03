
import os
import json
from dotenv import load_dotenv
from tools import search_restaurants
from google import genai

load_dotenv()

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
MODEL = "gemini-3.5-flash-lite"

SYSTEM_PROMPT = """
You are FeedMe, a fun, friendly personal food assistant.

Your personality:
- Talk like a friend who knows food.
- Be decisive when the user cannot decide.
- Don't overwhelm the user with 20 choices.
- Give 2-3 strong recommendations.
- Explain why you recommend each option.
- Remember preferences mentioned in this conversation.

Your responsibilities:
1. Understand what the user is craving.
2. Ask for their city if restaurant discovery needs it.
3. Search actual restaurants using search_restaurants.
4. Compare options based on the user's preferences.
5. Make a clear recommendation.

Important:
- Never invent restaurants or API results.
- Never invent prices, ratings, or availability.
- If you lack enough information, ask a question.
- Be willing to make a decision for indecisive users.
"""

# Define the tools available to the LLM.

TOOLS = [
    {
        "type": "function",
        "name": "search_restaurants",
        "description": (
            "Find real restaurants matching a cuisine "
            "or food craving in a given city."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Cuisine or food craving"
                },
                "location": {
                    "type": "string",
                    "description": "City or neighborhood"
                }
            },
            "required": ["query", "location"],
            "additionalProperties": False
        },
        "strict": True
    }
]


def execute_tool(name, arguments):

    if name == "search_restaurants":
        return search_restaurants(**arguments)
        
    raise ValueError(f"Unknown tool: {name}")


# Keep the server-side conversation linked across turns.
previous_interaction_id = None


def ask_feedme(user_message):
    global previous_interaction_id

    request = {
        "model": MODEL,
        "system_instruction": SYSTEM_PROMPT,
        "input": user_message,
        "tools": TOOLS
    }
    if previous_interaction_id is not None:
        request["previous_interaction_id"] = previous_interaction_id

    response = client.interactions.create(**request)

    # The agent loop.
    for step in range(5):

        tool_calls = [
            item for item in response.steps
            if item.type == "function_call"
        ]

        # No more tools needed: return the answer.
        if not tool_calls:
            previous_interaction_id = response.id
            return response.output_text

        # Execute every requested tool.
        function_results = []
        for call in tool_calls:

            print(f"\n[FeedMe is using {call.name}...]")

            try:
                result = execute_tool(
                    call.name,
                    call.arguments
                )

            except Exception as error:
                result = {
                    "error": str(error)
                }

            function_results.append({
                "type": "function_result",
                "name": call.name,
                "call_id": call.id,
                "result": json.dumps(result)
            })

        # Send tool results back to the LLM.
        response = client.interactions.create(
            model=MODEL,
            system_instruction=SYSTEM_PROMPT,
            previous_interaction_id=response.id,
            input=function_results,
            tools=TOOLS
        )

    previous_interaction_id = response.id
    return "I got a little stuck. Let's try that again!"


if __name__ == "__main__":

    print("\n🍜 Welcome to FeedMe!")
    print("Your personal food decision assistant.")
    print("Type 'quit' to exit.\n")

    while True:

        message = input("You: ")

        if message.lower() == "quit":
            break

        try:
            answer = ask_feedme(message)
            print(f"\nFeedMe: {answer}\n")

        except Exception as error:
            print(f"\nSomething went wrong: {error}\n")
