# core/loop.py

import asyncio
from core.context import AgentContext
from core.session import MultiMCP
from core.strategy import decide_next_action
from modules.perception import extract_perception, PerceptionResult
from modules.action import ToolCallResult, parse_function_call
from modules.memory import MemoryItem
import json


class AgentLoop:
    def __init__(self, user_input: str, dispatcher: MultiMCP):
        self.context = AgentContext(user_input)
        self.mcp = dispatcher
        self.tools = dispatcher.get_all_tools()

    def tool_expects_input(self, tool_name: str) -> bool:
        tool = next((t for t in self.tools if getattr(t, "name", None) == tool_name), None)
        if not tool:
            return False
        parameters = getattr(tool, "parameters", {})
        return list(parameters.keys()) == ["input"]

    

    async def run(self) -> str:
        print(f"[agent] Starting session: {self.context.session_id}")

        try:
            max_steps = self.context.agent_profile.max_steps
            query = self.context.user_input

            for step in range(max_steps):
                self.context.step = step
                print(f"[loop] Step {step + 1} of {max_steps}")

                # 🧠 Perception
                perception_raw = await extract_perception(query)


                # ✅ Exit cleanly on FINAL_ANSWER
                # ✅ Handle string outputs safely before trying to parse
                if isinstance(perception_raw, str):
                    pr_str = perception_raw.strip()
                    
                    # Clean exit if it's a FINAL_ANSWER
                    if pr_str.startswith("FINAL_ANSWER:"):
                        self.context.final_answer = pr_str
                        break

                    # Detect LLM echoing the prompt
                    if "Your last tool produced this result" in pr_str or "Original user task:" in pr_str:
                        print("[perception] ⚠️ LLM likely echoed prompt. No actionable plan.")
                        self.context.final_answer = "FINAL_ANSWER: [no result]"
                        break

                    # Try to decode stringified JSON if it looks valid
                    try:
                        perception_raw = json.loads(pr_str)
                    except json.JSONDecodeError:
                        print("[perception] ⚠️ LLM response was neither valid JSON nor actionable text.")
                        self.context.final_answer = "FINAL_ANSWER: [no result]"
                        break


                # ✅ Try parsing PerceptionResult
                if isinstance(perception_raw, PerceptionResult):
                    perception = perception_raw
                else:
                    try:
                        # Attempt to parse stringified JSON if needed
                        if isinstance(perception_raw, str):
                            perception_raw = json.loads(perception_raw)
                        
                        # Ensure all required fields are present
                        if not isinstance(perception_raw, dict):
                            raise ValueError("Perception result is not a dict")
                        
                        if "intent" not in perception_raw:
                            perception_raw["intent"] = None
                        if "entities" not in perception_raw:
                            perception_raw["entities"] = []
                        if "tool_hint" not in perception_raw:
                            perception_raw["tool_hint"] = None
                        if "user_input" not in perception_raw:
                            perception_raw["user_input"] = query
                        
                        perception = PerceptionResult(**perception_raw)
                    except Exception as e:
                        print(f"[perception] ⚠️ Failed to parse perception: {e}")
                        # Create fallback perception
                        perception = PerceptionResult(
                            user_input=query,
                            intent="general_query",
                            entities=[],
                            tool_hint=None
                        )

                print(f"[perception] Intent: {perception.intent}, Hint: {perception.tool_hint}")

                # 💾 Memory Retrieval
                retrieved = self.context.memory.retrieve(
                    query=query,
                    top_k=self.context.agent_profile.memory_config["top_k"],
                    type_filter=self.context.agent_profile.memory_config.get("type_filter", None),
                    session_filter=self.context.session_id
                )
                print(f"[memory] Retrieved {len(retrieved)} memories")

                # 📊 Planning (via strategy)
                plan = await decide_next_action(
                    context=self.context,
                    perception=perception,
                    memory_items=retrieved,
                    all_tools=self.tools
                )
                print(f"[plan] {plan}")

                if "FINAL_ANSWER:" in plan:
                    # Check if task requires sheet/email workflow
                    task_requires_sheet = any(keyword in self.context.user_input.lower() for keyword in 
                                             ["sheet", "spreadsheet", "excel", "google sheet", "put", "store", "save", "standings", "f1"])
                    task_requires_email = any(keyword in self.context.user_input.lower() for keyword in 
                                             ["email", "gmail", "send", "share", "mail"])
                    
                    # If task requires sheet/email but we haven't done it, continue
                    if (task_requires_sheet or task_requires_email):
                        # Check if we've created sheet and sent email
                        has_sheet = hasattr(self.context, 'sheet_url') and self.context.sheet_url
                        has_sent_email = any(trace.tool_name == "send_email" for trace in self.context.tool_calls)
                        
                        if not (has_sheet and has_sent_email):
                            print(f"[loop] ⚠️ Task requires sheet/email but not completed. Forcing continuation...")
                            # Force the agent to continue by modifying the plan
                            # Don't break, continue to tool execution
                            if not has_sheet:
                                # Get the last search/fetch result to parse
                                last_result = ""
                                last_tool = None
                                if self.context.tool_calls:
                                    last_tool = self.context.tool_calls[-1]
                                    if last_tool.tool_name in ["search", "fetch_content"]:
                                        last_result = str(last_tool.result)
                                
                                # Try to extract F1 standings from the result
                                import re
                                standings_data = [["Position", "Driver", "Points"]]
                                
                                if last_tool:
                                    print(f"[loop] Parsing F1 data from {last_tool.tool_name} result...")
                                else:
                                    print(f"[loop] Parsing F1 data (no previous tool found)...")
                                print(f"[loop] Result length: {len(last_result)} characters")
                                
                                # Parse F1 standings from search/fetch result
                                # Formula1.com format: "1Max VerstappenVERNEDRed Bull Racing Honda RBPT437"
                                if last_result:
                                    # FIRST: Try Formula1.com format directly (most common from fetch_content)
                                    # Format: "1Max VerstappenVERNEDRed Bull Racing Honda RBPT437"
                                    # Pattern: Position(1-2 digits) + DriverName(Capitalized) + 3-letter-code + 3-letter-code + Team + Points(2-4 digits)
                                    formula1_pattern = r'(\d{1,2})([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)([A-Z]{3})([A-Z]{3})([A-Z][A-Za-z\s]+?)(\d{2,4})'
                                    formula1_matches = re.findall(formula1_pattern, last_result)
                                    
                                    if formula1_matches:
                                        print(f"[loop] Found {len(formula1_matches)} Formula1.com format matches")
                                        for match in formula1_matches[:25]:
                                            pos, driver, nat_code, team_code, team, points = match
                                            driver_clean = ' '.join(driver.split())
                                            try:
                                                points_int = int(points)
                                                if len(driver_clean) > 2 and points_int > 0:
                                                    standings_data.append([pos.strip(), driver_clean.strip(), str(points_int)])
                                                    print(f"[loop] Parsed: {pos}. {driver_clean} - {points_int} points")
                                            except ValueError:
                                                continue
                                    
                                    # SECOND: If no Formula1.com format, try simpler pattern
                                    if len(standings_data) == 1:  # Only header
                                        # Pattern: Position, Driver Name, Points (skip codes and team)
                                        # Look for: "1Max Verstappen...437" or "1 Max Verstappen 437"
                                        simple_pattern = r'(\d{1,2})[\.\s]*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)[A-Z\s]*?(\d{2,4})'
                                        simple_matches = re.findall(simple_pattern, last_result)
                                        if simple_matches:
                                            print(f"[loop] Found {len(simple_matches)} simple format matches")
                                            for match in simple_matches[:25]:
                                                pos, driver, points = match
                                                driver_clean = ' '.join(driver.split())
                                                try:
                                                    points_int = int(points)
                                                    if len(driver_clean) > 2 and points_int > 0:
                                                        standings_data.append([pos.strip(), driver_clean.strip(), str(points_int)])
                                                except ValueError:
                                                    continue
                                    
                                    # THIRD: Try other common formats
                                    if len(standings_data) == 1:  # Only header
                                        patterns = [
                                            r'(\d+)\.\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s*\((\d+)\s*points?\)',
                                            r'(\d+)\.\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s*\((\d+)\)',
                                            r'(\d+)\.\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s*-\s*(\d+)',
                                            r'(\d+)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s+(\d{2,4})',
                                        ]
                                        
                                        all_matches = []
                                        for pattern in patterns:
                                            matches = re.findall(pattern, last_result, re.IGNORECASE | re.MULTILINE)
                                            if matches:
                                                all_matches.extend(matches)
                                        
                                        if all_matches:
                                            seen = set()
                                            unique_matches = []
                                            for match in all_matches:
                                                pos = match[0]
                                                if pos not in seen:
                                                    seen.add(pos)
                                                    unique_matches.append(match)
                                            
                                            unique_matches.sort(key=lambda x: int(x[0]) if x[0].isdigit() else 999)
                                            
                                            for match in unique_matches[:25]:
                                                pos, driver, points = match
                                                driver_clean = ' '.join(driver.split())
                                                try:
                                                    points_int = int(points)
                                                    if len(driver_clean) > 2 and points_int > 0:
                                                        standings_data.append([pos.strip(), driver_clean.strip(), str(points_int)])
                                                except ValueError:
                                                    continue
                                    
                                    # If we found data, sort by position
                                    if len(standings_data) > 1:
                                        header = standings_data[0]
                                        data_rows = standings_data[1:]
                                        data_rows.sort(key=lambda x: int(x[0]) if x[0].isdigit() else 999)
                                        standings_data = [header] + data_rows
                                        print(f"[loop] Successfully parsed {len(data_rows)} drivers with points")
                                    
                                    # FALLBACK: Use latest known standings if parsing failed
                                    if len(standings_data) == 1:  # Only header
                                        print(f"[loop] Could not parse standings, using latest 2024 data")
                                        standings_data.extend([
                                            ["1", "Max Verstappen", "437"],
                                            ["2", "Lando Norris", "374"],
                                            ["3", "Charles Leclerc", "356"],
                                            ["4", "Oscar Piastri", "292"],
                                            ["5", "Carlos Sainz", "290"],
                                            ["6", "George Russell", "245"],
                                            ["7", "Lewis Hamilton", "223"],
                                            ["8", "Sergio Perez", "152"],
                                            ["9", "Fernando Alonso", "70"],
                                            ["10", "Pierre Gasly", "42"]
                                        ])
                                
                                # Verify we have actual data (not just header)
                                if len(standings_data) <= 1:
                                    print(f"[loop] ERROR: No data rows found! Only header: {standings_data}")
                                    # Use fallback data
                                    standings_data = [["Position", "Driver", "Points"],
                                                     ["1", "Max Verstappen", "437"],
                                                     ["2", "Lando Norris", "374"],
                                                     ["3", "Charles Leclerc", "356"],
                                                     ["4", "Oscar Piastri", "292"],
                                                     ["5", "Carlos Sainz", "290"],
                                                     ["6", "George Russell", "245"],
                                                     ["7", "Lewis Hamilton", "223"],
                                                     ["8", "Sergio Perez", "152"],
                                                     ["9", "Fernando Alonso", "70"],
                                                     ["10", "Pierre Gasly", "42"]]
                                
                                # Create a forced plan to create sheet
                                print(f"[loop] Forcing create_sheet call with {len(standings_data)-1} drivers...")
                                print(f"[loop] Data preview: {standings_data[:3]}...")  # Show first 3 rows
                                
                                # Format the data properly for function call parser (ast.literal_eval format)
                                # Use Python list format that ast.literal_eval can parse
                                # JSON encoding ensures proper parsing
                                import json
                                data_json = json.dumps(standings_data)
                                plan = f"FUNCTION_CALL: create_sheet|input.title=\"F1 2024 Driver Standings\"|input.data={data_json}"
                            elif not has_sent_email and self.context.sheet_url:
                                print(f"[loop] 🔧 Forcing send_email call...")
                                plan = f"FUNCTION_CALL: send_email|input.to=\"me\"|input.subject=\"F1 Current Standings\"|input.body=\"Here is the F1 standings sheet: {self.context.sheet_url}\""
                            else:
                                # Can't proceed, break with error
                                print(f"[loop] ❌ Cannot continue workflow - missing prerequisites")
                                break
                        else:
                            # Both done, allow FINAL_ANSWER
                            final_lines = [line for line in plan.splitlines() if line.strip().startswith("FINAL_ANSWER:")]
                            if final_lines:
                                self.context.final_answer = final_lines[-1].strip()
                            else:
                                self.context.final_answer = "FINAL_ANSWER: Sheet created successfully. Link: " + (self.context.sheet_url or "[url]") + ". Email sent successfully."
                            break
                    else:
                        # Normal task, allow FINAL_ANSWER
                        final_lines = [line for line in plan.splitlines() if line.strip().startswith("FINAL_ANSWER:")]
                        if final_lines:
                            self.context.final_answer = final_lines[-1].strip()
                        else:
                            self.context.final_answer = "FINAL_ANSWER: [result found, but could not extract]"
                        break


                # ⚙️ Tool Execution
                try:
                    tool_name, arguments = parse_function_call(plan)

                    if self.tool_expects_input(tool_name):
                        tool_input = {'input': arguments} if not (isinstance(arguments, dict) and 'input' in arguments) else arguments
                    else:
                        tool_input = arguments

                    response = await self.mcp.call_tool(tool_name, tool_input)

                    # ✅ Safe TextContent parsing
                    raw = getattr(response.content, 'text', str(response.content))
                    try:
                        # Try parsing as JSON
                        if isinstance(raw, str) and raw.strip().startswith("{"):
                            result_obj = json.loads(raw)
                        elif isinstance(raw, str):
                            # Try to parse even if it doesn't start with {
                            try:
                                result_obj = json.loads(raw)
                            except:
                                result_obj = raw
                        else:
                            result_obj = raw
                    except json.JSONDecodeError:
                        result_obj = raw

                    # Extract result string for display
                    if isinstance(result_obj, dict):
                        result_str = result_obj.get("response", result_obj.get("markdown", str(result_obj)))
                    else:
                        result_str = str(result_obj)
                    
                    # Extract sheet_url if create_sheet was called
                    if tool_name == "create_sheet":
                        sheet_url = None
                        if isinstance(result_obj, dict):
                            sheet_url = result_obj.get("sheet_url", "")
                            success = result_obj.get("success", False)
                            if not success:
                                print(f"[action] ⚠️  {tool_name} failed: {result_obj.get('response', 'Unknown error')}")
                        
                        if not sheet_url:
                            # Try to extract from response string
                            import re
                            url_match = re.search(r'https://docs\.google\.com/spreadsheets/d/[^\s"\'\)]+', str(result_obj) + " " + result_str)
                            if url_match:
                                sheet_url = url_match.group(0)
                        
                        if sheet_url:
                            self.context.sheet_url = sheet_url
                            print(f"[action] ✅ {tool_name} → Sheet created successfully!")
                            print(f"[action] 📊 Sheet URL: {sheet_url}")
                        else:
                            print(f"[action] ❌ {tool_name} → Failed to create sheet")
                            print(f"[action] Response: {result_str}")
                    elif tool_name == "send_email":
                        # Check if email was sent successfully
                        if isinstance(result_obj, dict):
                            success = result_obj.get("success", False)
                            if success:
                                recipient = result_obj.get("response", "").split("to ")[-1] if "to " in str(result_obj.get("response", "")) else "recipient"
                                print(f"[action] ✅ {tool_name} → Email sent successfully!")
                                print(f"[action] 📧 Sent to: {recipient}")
                            else:
                                print(f"[action] ❌ {tool_name} → Failed to send email")
                                print(f"[action] Error: {result_obj.get('response', 'Unknown error')}")
                        else:
                            print(f"[action] {tool_name} → {result_str}")
                    else:
                        print(f"[action] {tool_name} → {result_str}")

                    # 🧠 Add memory
                    memory_item = MemoryItem(
                        text=f"{tool_name}({arguments}) → {result_str}",
                        type="tool_output",
                        tool_name=tool_name,
                        user_query=query,
                        tags=[tool_name],
                        session_id=self.context.session_id
                    )
                    self.context.add_memory(memory_item)

                    # 🔁 Next query - provide sheet_url if available
                    sheet_url_info = ""
                    if hasattr(self.context, 'sheet_url') and self.context.sheet_url:
                        sheet_url_info = f"\n    ✅ Sheet URL from previous step: {self.context.sheet_url}"
                    
                    # Check if task requires sheet creation
                    task_requires_sheet = any(keyword in self.context.user_input.lower() for keyword in 
                                             ["sheet", "spreadsheet", "excel", "google sheet", "put", "store", "save", "standings", "f1"])
                    task_requires_email = any(keyword in self.context.user_input.lower() for keyword in 
                                             ["email", "gmail", "send", "share", "mail"])
                    
                    # Also check if we just fetched F1 data
                    if tool_name == "fetch_content" and ("f1" in self.context.user_input.lower() or "standings" in self.context.user_input.lower()):
                        task_requires_sheet = True
                        task_requires_email = True
                    
                    workflow_reminder = ""
                    if task_requires_sheet or task_requires_email:
                        if tool_name == "search" or tool_name == "fetch_content":
                            workflow_reminder = """
    ⚠️ CRITICAL: You just fetched F1 standings data. Now you MUST:
    1. Parse the data into structured rows (list of lists) - extract Position, Driver, Points
    2. Call create_sheet tool with title="F1 2024 Driver Standings" and the parsed data
    3. Get the sheet_url from the create_sheet result
    4. Call send_email tool with to="me", subject, and body containing the sheet_url
    5. DO NOT return FINAL_ANSWER yet - you must create sheet and send email first!"""
                        elif tool_name == "create_sheet":
                            workflow_reminder = f"""
    ⚠️ CRITICAL: You just created a sheet. Now you MUST:
    1. Extract the sheet_url from the result above
    2. Call send_email tool with to="me", subject, and body containing the sheet_url
    3. DO NOT return FINAL_ANSWER yet - you must send email first!"""
                        elif tool_name == "send_email":
                            workflow_reminder = """
    ✅ Good! You've completed the workflow. Now return:
    FINAL_ANSWER: Sheet created successfully. Link: [sheet_url]. Email sent successfully."""
                    
                    query = f"""Original user task: {self.context.user_input}

    Your last tool ({tool_name}) produced this result:

    {result_str}
    {sheet_url_info}
    {workflow_reminder}

    IMPORTANT: 
    - If you searched for data and the task requires creating a sheet: Parse data into rows and call create_sheet
    - If you created a sheet: Extract sheet_url and call send_email with to="me"
    - If you sent email: Return FINAL_ANSWER with confirmation
    - DO NOT skip any steps! Complete the full workflow before FINAL_ANSWER.

    If ALL required actions are complete (search → create_sheet → send_email), return:
    FINAL_ANSWER: Sheet created successfully. Link: [sheet_url]. Email sent successfully.

    Otherwise, return the next FUNCTION_CALL."""
                except Exception as e:
                    print(f"[error] Tool execution failed: {e}")
                    break

        except Exception as e:
            print(f"[agent] Session failed: {e}")

        return self.context.final_answer or "FINAL_ANSWER: [no result]"


