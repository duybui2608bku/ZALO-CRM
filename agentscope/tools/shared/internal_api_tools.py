# -*- coding: utf-8 -*-
"""
Internal API Tools - Công cụ gọi API nội bộ (DÙNG CHUNG)
Wrapper cho các API nội bộ công ty: Lark Base, CRM, ERP...
"""
import os
import sys
from agentscope.tool import ToolResponse

# Re-use Lark Base core functions từ tool/database_tool.py
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, PROJECT_ROOT)

from tool.database_tool import (
    _get_headers,
    _get_tenant_token,
    sync_lark_profiles_to_local,
)


def lark_api_request(endpoint: str, method: str = "GET", data: dict = None) -> ToolResponse:
    """
    Gọi một API endpoint trên Lark Base (Generic wrapper).
    
    endpoint: Đường dẫn API (VD: "/bitable/v1/apps/xxx/tables/yyy/records")
    method: HTTP method - "GET" hoặc "POST" hoặc "PUT"
    data: Dữ liệu JSON gửi kèm (chỉ dùng cho POST/PUT)
    """
    import requests
    headers = _get_headers()
    if not headers:
        return ToolResponse(content="❌ Lỗi kết nối Lark Base: Không lấy được token.")
    
    base_url = "https://open.larksuite.com/open-apis"
    url = f"{base_url}{endpoint}"
    
    try:
        if method.upper() == "GET":
            resp = requests.get(url, headers=headers, timeout=10)
        elif method.upper() == "POST":
            resp = requests.post(url, headers=headers, json=data or {}, timeout=10)
        elif method.upper() == "PUT":
            resp = requests.put(url, headers=headers, json=data or {}, timeout=10)
        else:
            return ToolResponse(content=f"❌ Method '{method}' không hợp lệ.")
        
        result = resp.json()
        if result.get("code") == 0:
            return ToolResponse(content=f"✅ API thành công: {str(result.get('data', ''))[:500]}")
        else:
            return ToolResponse(content=f"❌ Lark API lỗi: {result.get('msg', 'Không rõ')}")
            
    except Exception as e:
        return ToolResponse(content=f"❌ Lỗi kết nối API: {str(e)}")
