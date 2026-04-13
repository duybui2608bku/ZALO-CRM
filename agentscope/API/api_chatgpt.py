import os
import sys

# Thêm thư mục gốc 'agentscope' vào PYTHONPATH
# (API/ là thư mục con, nên cần lùi 1 cấp về thư mục cha)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))
sys.path.insert(0, PROJECT_ROOT)

from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn

from agentscope.agent import ReActAgent
from agentscope.formatter import OpenAIChatFormatter, AnthropicChatFormatter
from agentscope.memory import InMemoryMemory
from agentscope.model import OpenAIChatModel, AnthropicChatModel
from agentscope.message import Msg
from agentscope.tool import Toolkit, execute_python_code
from tool.rag_tool import search_documents
from tool.web_tool import search_internet
from tool.screenshot_tool import take_screenshot, browse_and_screenshot
from tool.file_tool import list_files, read_file, send_file, find_and_send_file
from tool.database_tool import cap_nhat_thong_tin_nhan_vien, doc_thong_tin_nhan_vien, giao_viec, cap_nhat_trang_thai_task
import json

MEMORY_DIR = os.path.join(PROJECT_ROOT, "memory")
os.makedirs(MEMORY_DIR, exist_ok=True)

app = FastAPI(
    title="AgentScope ChatGPT API",
    description="API server for AgentScope using FastAPI thay vì terminal",
    version="1.0.0"
)

# Khởi tạo model và agent 1 lần (Global)
# Giữ OpenAI key cho RAG embedding (search_documents vẫn dùng OpenAI)
api_key = os.environ.get("OPENAI_API_KEY", "your-openai-api-key")

# Claude Sonnet 4 - EQ cao, tự nhiên, phản hồi nhanh
anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY", "your-anthropic-api-key")

model = AnthropicChatModel(
    api_key=anthropic_api_key,
    model_name="claude-sonnet-4-20250514",
    max_tokens=1024,
    stream=False
)

# Thêm tools cho AI (RAG Nội bộ, Web Internet, và Chụp màn hình Playwright)
my_toolkit = Toolkit()
my_toolkit.register_tool_function(execute_python_code)
my_toolkit.register_tool_function(search_documents)
my_toolkit.register_tool_function(search_internet)
my_toolkit.register_tool_function(take_screenshot)
my_toolkit.register_tool_function(browse_and_screenshot)  # <--- Duyệt web + Chụp Ảnh
my_toolkit.register_tool_function(list_files)             # <--- Quét folder MEGA KOREA
my_toolkit.register_tool_function(read_file)              # <--- Đọc file text
my_toolkit.register_tool_function(send_file)              # <--- Đính kèm file gửi qua Zalo
my_toolkit.register_tool_function(find_and_send_file)      # <--- Tìm + Gửi file trong 1 bước (tối ưu tốc độ)
my_toolkit.register_tool_function(cap_nhat_thong_tin_nhan_vien) # <--- Lưu hồ sơ nhân sự
my_toolkit.register_tool_function(giao_viec)                    # <--- Giao việc + thông báo Zalo
my_toolkit.register_tool_function(cap_nhat_trang_thai_task)      # <--- NV báo cáo tiến độ

agents = {}

def get_or_create_agent(uid: str):
    if uid not in agents:
        prompt_path = os.path.join(PROJECT_ROOT, "prompt", "system_prompt.txt")
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                sys_prompt_content = f.read()
        except:
            sys_prompt_content = "Bạn là một trợ lý AI thông minh tích hợp Zalo."

        agents[uid] = ReActAgent(
            name=f"Assistant_{uid}",
            sys_prompt=sys_prompt_content,
            model=model,
            formatter=AnthropicChatFormatter(),
            memory=InMemoryMemory(),
            toolkit=my_toolkit,
            max_iters=10
        )
        
        # Load memory từ file nếu có
        memory_file = os.path.join(MEMORY_DIR, f"{uid}.json")
        if os.path.exists(memory_file):
            try:
                with open(memory_file, "r", encoding="utf-8") as f:
                    state = json.load(f)
                    agents[uid].memory.load_state_dict(state)
            except Exception as e:
                print(f"Lỗi khi tải dữ liệu memory cho user {uid}: {e}")
                
    return agents[uid]

class ChatRequest(BaseModel):
    message: str
    user_id: str = "User"

class ChatResponse(BaseModel):
    response: str
    user_id: str
    image_paths: list = []

@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(req: ChatRequest):
    """
    Endpoint nhận tin nhắn từ user và trả về phản hồi từ AgentScope
    """
    # 1. Đọc hồ sơ từ Database để nhúng ngầm làm "Bộ Nhớ" cho AI
    profile = doc_thong_tin_nhan_vien(req.user_id)
    profile_text = ""
    if profile:
        profile_text = (
            f"\n\n[HỆ THỐNG GHI CHÚ ẨN - HỒ SƠ CỦA {req.user_id}:]\n"
            f"- Họ tên: {profile.get('ho_ten', '')}\n"
            f"- Điện thoại: {profile.get('loai_dien_thoai', '')}\n"
            f"- Máy tính: {profile.get('he_dieu_hanh_may_tinh', '')}\n"
            f"- Ghi chú / Tính cách: {profile.get('ghi_chu_khac', '')}\n"
            f"(LƯU Ý: AI hãy ưu tiên dùng thông tin này để hỗ trợ khách thay vì hỏi lại)"
        )
    else:
        profile_text = "\n\n[HỆ THỐNG GHI CHÚ ẨN: Khách mới, chưa có hồ sơ. Nếu có thể, AI hãy khéo léo hỏi thăm xem họ xài Điện Thoại / Máy Tính hệ điều hành gì và dùng công cụ `cap_nhat_thong_tin_nhan_vien` để lưu lại nhé.]"

    # Tạo message request theo chuẩn AgentScope
    final_content = req.message + profile_text
    user_msg = Msg(name=req.user_id, content=final_content, role="user")
    
    user_agent = get_or_create_agent(req.user_id)
    
    # 2. Gửi request đến Agent (ReactAgent)
    try:
        agent_msg = await user_agent(user_msg)
        
        # Lưu lại memory vào file JSON sau khi Agent trả lời
        memory_file = os.path.join(MEMORY_DIR, f"{req.user_id}.json")
        try:
            with open(memory_file, "w", encoding="utf-8") as f:
                json.dump(user_agent.memory.state_dict(), f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Lỗi khi lưu memory cho user {req.user_id}: {e}")
            
    except Exception as e:
        print(f"Lỗi AI Agent cho user {req.user_id}: {str(e)}")
        # Không bao giờ được xoá lịch sử chat (memory_file) nữa để AI không bị mất trí nhớ.
            
        return ChatResponse(
            response="Xin lỗi, hệ thống AI vừa được reset bộ nhớ cá nhân do quá tải logic. Bạn vui lòng hỏi lại nhé!",
            user_id=req.user_id
        )
    
    # 3. Lấy nội dung text từ response
    content = ""
    # Trích xuất an toàn dữ liệu từ list dictionary hoặc string
    if hasattr(agent_msg, "content"):
        if isinstance(agent_msg.content, list):
            for block in agent_msg.content:
                if isinstance(block, dict) and block.get("type") == "text":
                    content += block.get("text", "")
                elif hasattr(block, "text"):
                    content += block.text
        elif isinstance(agent_msg.content, str):
            content = agent_msg.content
        else:
            content = str(agent_msg.content)
    elif isinstance(agent_msg, dict):
        content = str(agent_msg.get("content", ""))
    
    if not content and hasattr(agent_msg, "get_text_content"):
        try:
            content = agent_msg.get_text_content()
        except:
            pass
            
    import re
    # Bóc tách TẤT CẢ đường dẫn file bắt đầu bằng /Users/
    # (Hỗ trợ đường dẫn chứa dấu cách, chữ hoa chữ thường)
    image_paths = re.findall(r'(/Users/thanhtoan/[a-zA-Z0-9_\-\s/\.\(\)]+?\.[a-zA-Z0-9]{2,5})', content)
    
    # Loại bỏ đường dẫn trùng lặp
    image_paths = list(dict.fromkeys(image_paths))
    
    # Giấu đường dẫn kỹ thuật dài ngoằng đi
    for path in image_paths:
        content = content.replace(path, "[Đã đính kèm File]")
        
    # Loại bỏ các ký tự Markdown làm rác tin nhắn Zalo
    content = content.replace("**", "")
    content = re.sub(r'(?m)^#{1,6}\s+', '', content)
    
    return ChatResponse(
        response=content,
        user_id=req.user_id,
        image_paths=image_paths
    )

@app.get("/")
def read_root():
    return {"message": "AgentScope API Server is running! Gửi POST request tới /api/chat"}

if __name__ == "__main__":
    print("========================================")
    print("Starting AgentScope FastAPI Server...")
    print("API endpoint: http://localhost:8000/api/chat")
    print("========================================")
    uvicorn.run("api_chatgpt:app", host="0.0.0.0", port=8000, reload=True, reload_excludes=["memory/*", "*.json"])
