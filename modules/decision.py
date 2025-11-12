from typing import List, Optional
from modules.perception import PerceptionResult
from modules.memory import MemoryItem
from modules.model_manager import ModelManager
from dotenv import load_dotenv
import os
import asyncio

# Optional: import logger if available
try:
    from agent import log
except ImportError:
    import datetime
    def log(stage: str, msg: str):
        now = datetime.datetime.now().strftime("%H:%M:%S")
        print(f"[{now}] [{stage}] {msg}")

model = ModelManager()


async def generate_plan(
    perception: PerceptionResult,
    memory_items: List[MemoryItem],
    tool_descriptions: Optional[str] = None,
    step_num: int = 1,
    max_steps: int = 3
) -> str:
    """Generates the next step plan for the agent: either tool usage or final answer."""

    memory_texts = "\n".join(f"- {m.text}" for m in memory_items) or "None"
    tool_context = f"\nYou have access to the following tools:\n{tool_descriptions}" if tool_descriptions else ""

    prompt = f"""
You are a reasoning-driven AI agent with access to tools and memory.
Your job is to solve the user's request step-by-step by reasoning through the problem, selecting a tool if needed, and continuing until the FINAL_ANSWER is produced.

CRITICAL: If the user asks to find information and put it in a Google Sheet or send via email, you MUST:
1. First search for the information
2. Parse the results into structured data (rows and columns)
3. Create a Google Sheet using create_sheet tool
4. Send an email with the sheet link using send_email tool
5. ONLY THEN return FINAL_ANSWER

DO NOT return FINAL_ANSWER with just the data - you MUST create the sheet and send email first!

Respond in **exactly one line** using one of the following formats:

- FUNCTION_CALL: tool_name|param1=value1|param2=value2
- FINAL_ANSWER: [your final result] *(Only after completing ALL required actions like creating sheet and sending email)

🧠 Context:
- Step: {step_num} of {max_steps}
- Memory: 
{memory_texts}
{tool_context}

🎯 Input Summary:
- User input: "{perception.user_input}"
- Intent: {perception.intent}
- Entities: {', '.join(perception.entities)}
- Tool hint: {perception.tool_hint or 'None'}

✅ Examples:
- FUNCTION_CALL: add|a=5|b=3
- FUNCTION_CALL: strings_to_chars_to_int|input.string=INDIA
- FUNCTION_CALL: int_list_to_exponential_sum|input.int_list=[73,78,68,73,65]
- FINAL_ANSWER: [42] → Always mention final answer to the query, not that some other description.

✅ Examples:
- User asks: "What's the relationship between Cricket and Sachin Tendulkar"
  - FUNCTION_CALL: search_documents|query="relationship between Cricket and Sachin Tendulkar"
  - [receives a detailed document]
  - FINAL_ANSWER: [Sachin Tendulkar is widely regarded as the "God of Cricket" due to his exceptional skills, longevity, and impact on the sport in India. He is the leading run-scorer in both Test and ODI cricket, and the first to score 100 centuries in international cricket. His influence extends beyond his statistics, as he is seen as a symbol of passion, perseverance, and a national icon. ]

- User asks: "Find F1 standings and put in Google Sheet, then email me"
  - FUNCTION_CALL: search|query="F1 current point standings 2024"
  - [receives F1 standings data - parse into rows]
  - FUNCTION_CALL: create_sheet|input.title="F1 Standings"|input.data=[["Position", "Driver", "Team", "Points"], ["1", "Max Verstappen", "Red Bull", "400"], ["2", "Lewis Hamilton", "Mercedes", "350"]]
  - [receives result with sheet_url field - extract it]
  - FUNCTION_CALL: send_email|input.to="your-email@example.com"|input.subject="F1 Standings"|input.body="Here is the F1 standings sheet: https://docs.google.com/spreadsheets/d/..."
  - FINAL_ANSWER: [Sheet created successfully. Link: https://docs.google.com/spreadsheets/d/... Email sent successfully.]

---

📏 IMPORTANT Rules:

- 🚫 Do NOT invent tools. Use only the tools listed above. Tool description has useage pattern, only use that.
- 📄 If the question may relate to public/factual knowledge (like companies, people, places), use the `search` tool to look for the answer.
- 🧮 If the question is mathematical, use the appropriate math tool.
- 📊 CRITICAL: If the user asks to find information and put it in a Google Sheet or send via email:
  1. FIRST: Search for the information using `search` tool
  2. PARSE: Extract the data from search results and structure it as rows (list of lists)
     - Example: [["Position", "Driver", "Points"], ["1", "Max Verstappen", "437"], ["2", "Lando Norris", "374"]]
  3. CREATE: Use `create_sheet` tool with title and data (MUST DO THIS - DO NOT SKIP)
  4. EXTRACT: Get the sheet_url from the create_sheet result
  5. EMAIL: Use `send_email` tool with to="me", subject, and body containing the sheet_url (MUST DO THIS - DO NOT SKIP)
  6. FINAL: Only after steps 3-5 are complete, return FINAL_ANSWER with confirmation
- ❌ NEVER return FINAL_ANSWER with just the data text - you MUST create the sheet and send email first!
- 📧 If the user asks to send an email or share something via email:
  1. Get the content/link to share
  2. Use `send_email` tool with to="me" (or leave empty to send to authenticated account), subject, and body
  3. Return FINAL_ANSWER with confirmation
- 🔁 Analyze that whether you have already got a good factual result from a tool, do NOT search again — BUT if task requires sheet/email, you MUST still create sheet and send email before FINAL_ANSWER.
- ❌ NEVER repeat tool calls with the same parameters unless the result was empty. When searching rely on first reponse from tools, as that is the best response probably.
- ❌ NEVER output explanation text — only structured FUNCTION_CALL or FINAL_ANSWER.
- ❌ NEVER return FINAL_ANSWER if the task mentions "sheet", "spreadsheet", "email", "gmail", "put", "store", "save", "send" UNLESS you have:
  1. Created a sheet using create_sheet tool
  2. Sent an email using send_email tool
- ✅ Use nested keys like `input.string` or `input.int_list`, and square brackets for lists.
- ✅ For create_sheet: data must be a list of lists, e.g., [["Header1", "Header2"], ["Row1Col1", "Row1Col2"]]
- ✅ When parsing search results for F1 standings, extract: Position, Driver Name, Points
- 💡 If no tool fits or you're unsure, end with: FINAL_ANSWER: [unknown]
- ⏳ You have {max_steps} attempts. For sheet/email tasks, use all steps: search → create_sheet → send_email → FINAL_ANSWER.
"""



    try:
        raw = (await model.generate_text(prompt)).strip()
        log("plan", f"LLM output: {raw}")

        for line in raw.splitlines():
            if line.strip().startswith("FUNCTION_CALL:") or line.strip().startswith("FINAL_ANSWER:"):
                return line.strip()

        return "FINAL_ANSWER: [unknown]"

    except Exception as e:
        error_str = str(e)
        # Check if it's a rate limit error
        if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
            log("plan", f"⚠️ Gemini rate limited. Retrying with Ollama fallback...")
            # Try to switch to Ollama and retry
            try:
                # Force fallback to Ollama
                model.text_model_key = "phi4"
                model.model_info = model.config["models"]["phi4"]
                model.model_type = "ollama"
                
                raw = (await model.generate_text(prompt)).strip()
                log("plan", f"LLM output (Ollama): {raw}")
                
                for line in raw.splitlines():
                    if line.strip().startswith("FUNCTION_CALL:") or line.strip().startswith("FINAL_ANSWER:"):
                        return line.strip()
                
                return "FINAL_ANSWER: [unknown]"
            except Exception as retry_error:
                log("plan", f"⚠️ Both Gemini and Ollama failed: {retry_error}")
                return "FINAL_ANSWER: [unknown]"
        else:
            log("plan", f"⚠️ Planning failed: {e}")
            return "FINAL_ANSWER: [unknown]"

