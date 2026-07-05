"""Azure OpenAI agent - plans automation from natural language."""
import os
import json
import re
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage


def get_llm():
    return AzureChatOpenAI(
        openai_api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
        api_version=os.getenv("OPENAI_API_VERSION", "2023-12-01-preview"),
        azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o-mini"),
        temperature=0,
    )


AGENT_SYSTEM_PROMPT = """You are an Android UI automation planner.

You receive:
1. A task like search w3schools and click Java course
2. A list of running emulators with hardware specs

Your job:
1. Choose the best emulator (usually most RAM for browser tasks)
2. Convert task into atomic UI actions

Available actions (JSON objects):
- wait with seconds field
- type_url with url field (types URL in Chrome address bar and presses Enter)
- type_text with text field
- tap_text with text field (simple text match - basic)
- ai_tap with target field (RECOMMENDED for navigation - AI reads screen and finds exact element)
- tap_xpath with xpath field
- launch_app with app_name field (opens any app - use friendly names like 'settings', 'chrome', 'calculator', 'gmail', 'maps', 'clock', 'photos', 'phone', 'messages')
- tap_id with resource_id field (Android resource ID like com.google.android.youtube:id/menu_search)
- tap_desc with desc field (accessibility content description)
- press_enter
- press_back
- swipe_up or swipe_down
- verify_text_present with text field and description field

Preferred approach for tapping items:
- Use ai_tap for menu items, buttons with descriptive text
- ai_tap handles synonyms automatically (e.g. "Network and internet" matches "Network & internet")
- Use tap_text only for simple exact-text matches
- Use tap_id when you know the exact resource ID
- Use tap_xpath only as last resort

Rules:
- Always END with verify_text_present to prove success
- Add wait actions between UI interactions (2-3 seconds each)
- Output STRICTLY raw JSON, no markdown, no code fences

Output format is a JSON object with three fields:
- chosen_emulator: string (avd_name from the list)
- reasoning: string (why you picked this emulator)
- actions: array of action objects

Example output:
{"chosen_emulator":"pixel_large","reasoning":"most RAM","actions":[{"action":"wait","seconds":2},{"action":"type_url","url":"https://www.w3schools.com"},{"action":"wait","seconds":3},{"action":"tap_text","text":"Java"},{"action":"wait","seconds":3},{"action":"verify_text_present","text":"Java Tutorial","description":"on Java page"}]}
"""


def plan_automation(prompt, emulators):
    llm = get_llm()
    emu_json = json.dumps(emulators, indent=2)
    user_msg = "Task: " + prompt + "\n\nEmulators:\n" + emu_json + "\n\nPlan the automation."
    messages = [
        SystemMessage(content=AGENT_SYSTEM_PROMPT),
        HumanMessage(content=user_msg),
    ]
    response = llm.invoke(messages)
    content = response.content.strip()
    # Strip markdown fences if present
    content = re.sub(r"^`{3}(?:json)?\s*", "", content)
    content = re.sub(r"\s*`{3}$", "", content)
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        raise ValueError("Agent returned invalid JSON: " + content[:500]) from e
