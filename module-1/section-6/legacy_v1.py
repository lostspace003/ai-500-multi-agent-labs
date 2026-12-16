"""The v1 intake agent, kept for reading only. Agents v1 (azure-ai-agents, threads and runs) retires on 31 March 2027.
Do NOT install azure-ai-agents next to azure-ai-projects 2.x: the packages are incompatible."""
# from azure.ai.agents import AgentsClient                       # v1 package
# from azure.ai.agents.models import FunctionTool, ToolSet
#
# agents = AgentsClient(endpoint=ENDPOINT, credential=DefaultAzureCredential())
# toolset = ToolSet(); toolset.add(FunctionTool({record_fnol}))
# assistant = agents.create_agent(model=MODEL, name="claims-intake", instructions=INTAKE, toolset=toolset)
# thread = agents.threads.create()                               # -> conversation in v2
# agents.messages.create(thread_id=thread.id, role="user", content=text)   # -> an item
# run = agents.runs.create(thread_id=thread.id, agent_id=assistant.id)      # -> a response
# while run.status in ("queued", "in_progress", "requires_action"):
#     if run.status == "requires_action":                        # -> function_call items in response.output
#         outputs = [{"tool_call_id": c.id, "output": run_tool(c)} for c in run.required_action.submit_tool_outputs.tool_calls]
#         agents.runs.submit_tool_outputs(thread_id=thread.id, run_id=run.id, tool_outputs=outputs)
#     time.sleep(1); run = agents.runs.get(thread_id=thread.id, run_id=run.id)
# if run.status == "failed": print(run.last_error)              # -> exceptions, or status + error.code
