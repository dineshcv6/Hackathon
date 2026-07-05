"""AI-driven UI resolver - reads screen and finds exact XPath for target."""
import os
import re
import json
import html
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage


def get_resolver_llm():
    return AzureChatOpenAI(
        openai_api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
        api_version=os.getenv("OPENAI_API_VERSION", "2023-12-01-preview"),
        azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o-mini"),
        temperature=0,
    )


RESOLVER_PROMPT = """You find Android UI elements to tap.

INPUTS:
- TARGET: what user wants to tap (may be casual wording)
- UI_XML: current screen hierarchy (HTML entities already decoded - use raw text)

TASK:
Return the exact XPath to click.

MATCHING GUIDELINES:
- Match TARGET against @text or @content-desc attributes
- Understand synonyms: "and" matches "&", "phone" matches "device"
- Ignore case
- Prefer clickable="true" ancestors
- For menu items, tappable element may be TextView OR its LinearLayout parent

XPATH FORMAT (VERY IMPORTANT):
- Use RAW characters, NOT HTML entities
- CORRECT: //*[@text='Network & internet']
- WRONG: //*[@text='Network &amp; internet']
- Use single quotes around the value if it contains double quotes
- Use double quotes if it contains single quotes

OUTPUT: ONLY raw JSON (no markdown, no fences):
{"xpath": "//...", "matched_text": "text as shown", "confidence": "high"}

If nothing matches:
{"xpath": "", "matched_text": "", "confidence": "none", "reason": "short reason"}"""


def find_element_xpath(target_description, ui_xml):
    """Use AI to find best XPath for target on current screen."""
    llm = get_resolver_llm()

    if not ui_xml or len(ui_xml) < 100:
        return {"xpath": "", "matched_text": "", "confidence": "none",
                "reason": "UI XML too small: " + str(len(ui_xml)) + " chars"}

    # CRITICAL FIX: Decode HTML entities so &amp; becomes &, &lt; becomes <, etc.
    # Appium/UiAutomator's actual UI has raw & but page_source encodes it.
    decoded_xml = html.unescape(ui_xml)

    # Extract just the important lines to save tokens
    lines = decoded_xml.split(">")
    important = []
    for line in lines:
        if 'text="' in line or 'content-desc="' in line or 'resource-id="' in line:
            important.append(line[:600])
    xml_snippet = ">".join(important[:200])

    if len(xml_snippet) > 15000:
        xml_snippet = xml_snippet[:15000]

    user_msg = ("TARGET: " + target_description + "\n\nUI_XML:\n" + xml_snippet)

    messages = [
        SystemMessage(content=RESOLVER_PROMPT),
        HumanMessage(content=user_msg),
    ]
    try:
        response = llm.invoke(messages)
        content = response.content.strip()
    except Exception as e:
        return {"xpath": "", "matched_text": "", "confidence": "none",
                "reason": "LLM error: " + str(e)[:200]}

    # Strip markdown fences
    fence = chr(96) * 3
    content = re.sub(r"^" + fence + r"(?:json)?\s*", "", content)
    content = re.sub(r"\s*" + fence + r"$", "", content)

    # Extract JSON if buried
    match = re.search(r'\{[^{}]*"xpath"[^{}]*\}', content, re.DOTALL)
    if match:
        content = match.group(0)

    try:
        result = json.loads(content)
        if "xpath" not in result:
            result["xpath"] = ""
        # SAFETY: Decode any HTML entities that AI might have kept in the xpath
        if result["xpath"]:
            result["xpath"] = html.unescape(result["xpath"])
        return result
    except json.JSONDecodeError:
        return {"xpath": "", "matched_text": "", "confidence": "none",
                "reason": "Invalid JSON. Got: " + content[:300]}
