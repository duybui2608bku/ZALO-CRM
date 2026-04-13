# -*- coding: utf-8 -*-
"""
API Multi-Agent Entry Point
Phiên bản nâng cấp của api_chatgpt.py - sử dụng Master Agent để phân luồng
tới các Agent chuyên môn từng phòng ban.

Tương thích ngược 100% với my-app (Next.js Zalo connector):
  - POST /api/chat: Giữ nguyên interface ChatRequest/ChatResponse
  - GET /: Health check
"""
import os
import sys

# Thêm thư mục gốc 'agentscope' vào PYTHONPATH
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))
sys.path.insert(0, PROJECT_ROOT)

from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn

from agents.master_agent import MasterAgent
from tool.database_tool import doc_thong_tin_nhan_vien

app = FastAPI(
    title="Multi-Agent AI API",
    description="API Server cho hệ thống Multi-Agent: HR, MKT, Media, Sales, Admin",
    version="2.0.0"
)

# Khởi tạo Master Agent (1 lần duy nhất)
master = MasterAgent()


class ChatRequest(BaseModel):
    message: str
    user_id: str = "User"
    group_id: str = ""  # Thêm group_id cho multi-group support


class ChatResponse(BaseModel):
    response: str
    user_id: str
    image_paths: list = []
    intent: str = ""       # Thêm: cho biết intent đã phân loại
    department: str = ""   # Thêm: phòng ban đã xử lý


@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(req: ChatRequest):
    """
    Endpoint nhận tin nhắn từ user và route tới Agent phù hợp.
    Tương thích ngược với my-app (Next.js).
    """
    # 1. Đọc hồ sơ nhân viên (context bổ sung)
    profile = doc_thong_tin_nhan_vien(req.user_id)
    context = ""
    if profile:
        context = (
            f"\n\n[HỆ THỐNG GHI CHÚ ẨN - HỒ SƠ CỦA {req.user_id}:]\n"
            f"- Họ tên: {profile.get('ho_ten', '')}\n"
            f"- Bộ phận: {profile.get('bo_phan', '')}\n"
            f"- Chức vụ: {profile.get('chuc_vu', '')}\n"
            f"- Điện thoại: {profile.get('loai_dien_thoai', '')}\n"
            f"- Máy tính: {profile.get('he_dieu_hanh_may_tinh', '')}\n"
            f"- Ghi chú / Tính cách: {profile.get('ghi_chu_khac', '')}\n"
            f"(LƯU Ý: AI hãy ưu tiên dùng thông tin này để hỗ trợ khách thay vì hỏi lại)"
        )
    else:
        context = (
            "\n\n[HỆ THỐNG GHI CHÚ ẨN: Khách mới, chưa có hồ sơ. "
            "Nếu có thể, AI hãy khéo léo hỏi thăm để lưu lại.]"
        )
    
    # 2. Gọi Master Agent xử lý (tự phân loại + route + trả kết quả)
    result = await master.process_message(
        user_id=req.user_id,
        message=req.message,
        group_id=req.group_id,
        context=context,
    )
    
    return ChatResponse(
        response=result["response"],
        user_id=req.user_id,
        image_paths=result.get("image_paths", []),
        intent=result.get("intent", ""),
        department=result.get("department", ""),
    )


@app.get("/")
def read_root():
    return {
        "message": "🤖 Multi-Agent AI Server v2.0 đang chạy!",
        "agents": ["HR", "Marketing", "Media", "Telesale", "Admin", "Task", "Coordinator"],
        "endpoint": "POST /api/chat"
    }


if __name__ == "__main__":
    print("=" * 60)
    print("🚀 MULTI-AGENT AI SERVER v2.0")
    print("=" * 60)
    print("📡 Agents: HR | MKT | Media | Sales | Admin | Task | Coordinator")
    print("🧠 SmartRouter: gpt-4o-mini (fast) ↔ gpt-4o (premium)")
    print("📌 API endpoint: http://localhost:8000/api/chat")
    print("=" * 60)
    uvicorn.run(
        "api_multi_agent:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_excludes=["memory/*", "*.json"]
    )
