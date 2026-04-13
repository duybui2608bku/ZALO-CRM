# -*- coding: utf-8 -*-
"""
Zalo Tools - Công cụ giao tiếp qua Zalo (DÙNG CHUNG)
Tất cả Agent đều có thể gửi tin nhắn Zalo thông qua Next.js connector.
"""
import requests
from agentscope.tool import ToolResponse
from config.settings import ZALO_NEXT_API, ZALO_GROUP_IDS


def send_zalo_to_group(group_id: str, message: str) -> ToolResponse:
    """
    Gửi tin nhắn tới một nhóm Zalo cụ thể thông qua hệ thống webhook.
    
    group_id: ID của nhóm Zalo muốn gửi. Có thể dùng tên phòng ban: "hr", "marketing", "media", "telesale", "admin" để hệ thống tự tìm group_id.
    message: Nội dung tin nhắn cần gửi.
    """
    # Hỗ trợ gửi bằng tên phòng ban thay vì group_id số
    resolved_id = ZALO_GROUP_IDS.get(group_id.lower(), group_id)
    
    if not resolved_id:
        return ToolResponse(
            content=f"⚠️ Chưa cấu hình Group ID cho phòng ban '{group_id}'. Vui lòng liên hệ admin để thiết lập."
        )
    
    try:
        resp = requests.post(
            ZALO_NEXT_API,
            json={"to": resolved_id, "text": message},
            timeout=10
        )
        data = resp.json()
        
        if data.get("success"):
            return ToolResponse(content=f"✅ Đã gửi tin nhắn tới nhóm Zalo [{group_id}] thành công.")
        else:
            return ToolResponse(content=f"❌ Lỗi gửi Zalo: {data.get('error', 'Không rõ nguyên nhân')}")
    except Exception as e:
        return ToolResponse(content=f"❌ Lỗi kết nối Zalo: {str(e)}")


def send_zalo_to_user(user_id: str, message: str) -> ToolResponse:
    """
    Gửi tin nhắn riêng tới một nhân viên qua Zalo.
    
    user_id: Zalo UID của nhân viên.
    message: Nội dung tin nhắn cần gửi.
    """
    if not user_id:
        return ToolResponse(content="⚠️ Thiếu user_id. Không thể gửi tin nhắn.")
    
    try:
        resp = requests.post(
            ZALO_NEXT_API,
            json={"to": user_id, "text": message},
            timeout=10
        )
        data = resp.json()
        
        if data.get("success"):
            return ToolResponse(content=f"✅ Đã gửi tin nhắn riêng cho UID {user_id}.")
        else:
            return ToolResponse(content=f"❌ Lỗi gửi Zalo: {data.get('error', 'Không rõ')}")
    except Exception as e:
        return ToolResponse(content=f"❌ Lỗi kết nối Zalo: {str(e)}")
