import os
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from agentscope.agent import ReActAgent
from agentscope.formatter import OpenAIChatFormatter
from agentscope.memory import InMemoryMemory
from agentscope.model import OpenAIChatModel
from agentscope.message import Msg
from agentscope.tool import Toolkit
from rag_tool import search_documents
from web_tool import search_internet
from screenshot_tool import take_screenshot

def test():
    import asyncio
    
    api_key = os.environ.get("OPENAI_API_KEY", "your-openai-api-key")

    model = OpenAIChatModel(
        api_key=api_key,
        model_name="gpt-4o-mini",
        stream=False
    )

    my_toolkit = Toolkit()
    my_toolkit.register_tool_function(search_documents)
    my_toolkit.register_tool_function(search_internet)
    my_toolkit.register_tool_function(take_screenshot)

    agent = ReActAgent(
        name=f"Assistant",
        sys_prompt="Bạn là một trợ lý ảo.",
        model=model,
        formatter=OpenAIChatFormatter(),
        memory=InMemoryMemory(),
        toolkit=my_toolkit,
        max_iters=5
    )


    async def run():
        user_msg = Msg(name="User", content="giá vàng hôm nay là bao nhiêu?", role="user")
        try:
            agent_msg = await agent(user_msg)
            print("SUCCESS! Response:", agent_msg)
        except Exception as e:
            import traceback
            print("ERROR IN AGENT EXECUTION:")
            traceback.print_exc()

    asyncio.run(run())

if __name__ == "__main__":
    test()
