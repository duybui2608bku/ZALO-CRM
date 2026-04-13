import asyncio
import os
import sys

# Thêm thư mục 'src' vào PYTHONPATH để máy tìm thấy thư viện 'agentscope'
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from agentscope.agent import ReActAgent, UserAgent
from agentscope.formatter import OpenAIChatFormatter
from agentscope.memory import InMemoryMemory
from agentscope.model import OpenAIChatModel

async def main() -> None:
    # Lấy API key từ biến môi trường hoặc thay thế trực tiếp vào đây
    api_key = os.environ.get("OPENAI_API_KEY", "your-openai-api-key")

    # Khởi tạo model ChatGPT (OpenAI)
    model = OpenAIChatModel(
        api_key=api_key,
        model_name="gpt-3.5-turbo",
        stream=True
    )
    
    # Khởi tạo ReactAgent với model và config cơ bản
    agent = ReActAgent(
        name="Assistant",
        sys_prompt="Bạn là một trợ lý AI hữu ích được cung cấp sức mạnh bởi ChatGPT. Hãy trả lời ngắn gọn và súc tích bằng tiếng Việt.",
        model=model,
        formatter=OpenAIChatFormatter(),
        memory=InMemoryMemory(),
    )

    # Khởi tạo UserAgent để nhập liệu từ terminal
    user = UserAgent("User")

    msg = None
    print("========================================")
    print("Chào mừng đến với AgentScope sử dụng ChatGPT!")
    print("Gõ 'exit' hoặc 'quit' để thoát chương trình.")
    print("========================================")
    
    while True:
        # Lấy input từ user
        msg = await user(msg)
        
        # Kiểm tra điều kiện thoát
        if msg.get_text_content().lower() in ["exit", "q", "quit"]:
            print("Đã thoát chương trình.")
            break
            
        # Agent trả lời
        msg = await agent(msg)

if __name__ == "__main__":
    asyncio.run(main())
