import asyncio
import warnings
from agentscope.agent import Agent
from agentscope.model import DashScopeChatModel
from agentscope.credential import DashScopeCredential
from agentscope.tool import Toolkit, ToolResponse
from agentscope.message import Msg, TextBlock, ToolResultBlock
from agentscope.formatter import DashScopeChatFormatter
from agentscope.event import RequireExternalExecutionEvent, ExternalExecutionResultEvent

warnings.filterwarnings("ignore", category=DeprecationWarning)

from tools import (
    add_tool, subtract_tool, multiply_tool, divide_tool,
    gmail_read_tool, gmail_search_tool, gmail_save_draft_tool, gmail_delete_draft_tool, gmail_delete_inbox_tool,
    gmail_send_tool,gmail_send_draft_tool
)

toolkit = Toolkit(tools=[
    add_tool, subtract_tool, multiply_tool, divide_tool,
    gmail_read_tool, gmail_search_tool, gmail_save_draft_tool,
    gmail_delete_draft_tool, gmail_delete_inbox_tool,gmail_send_tool,
    gmail_send_draft_tool
])

from dotenv import load_dotenv  # not: import load_dotenv
import os

load_dotenv()

def create_agent():
    credential = DashScopeCredential(
        api_key=os.getenv("DASHSCOPE_APIKEY"),
        base_url=os.getenv("BASE_URL")
    )
    model = DashScopeChatModel(
        credential=credential,
        model="qwen-plus",
        stream=False,
        formatter=DashScopeChatFormatter()
    )
    return Agent(
        name="CalculatorAgent",
        system_prompt="You are a calculator assistant.",
        model=model,
        toolkit=toolkit,
    )

async def handle_reply(agent, inputs):
    async for evt in agent._reply(inputs=inputs):
        if isinstance(evt, RequireExternalExecutionEvent):
            tool_result_blocks = []

            for tool_call in evt.tool_calls:
                tool_response = None
                async for chunk in toolkit.call_tool(tool_call, agent.state):
                    tool_response = chunk  # last item is ToolResponse

                print(f"  [Called: {tool_call.name}({tool_call.input}) => {tool_response.content}]")
                tool_result_blocks.append(
                    ToolResultBlock(
                        id=tool_call.id,
                        name=tool_call.name,
                        output=tool_response.content,
                        state=tool_response.state,
                    )
                )

            await handle_reply(
                agent,
                ExternalExecutionResultEvent(
                    reply_id=evt.reply_id,
                    execution_results=tool_result_blocks,
                )
            )
            return

        elif isinstance(evt, Msg):
            print("AI:", evt.content[0].text)

async def run():
    agent = create_agent()
    while True:
        user_input = input("\nYou: ")
        if user_input.lower() in ["exit", "quit"]:
            break
        msg = Msg(name="user", role="user", content=[TextBlock(type="text", text=user_input)])
        await handle_reply(agent, msg)

if __name__ == "__main__":
    asyncio.run(run())