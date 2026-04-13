# -*- coding: utf-8 -*-
"""
RAG Tools - Công cụ tra cứu tài liệu nội bộ (DÙNG CHUNG)
Bọc lại tool/rag_tool.py và tool/web_tool.py hiện có.
"""
import os
import sys

# Import từ tool/ gốc (code đã hoạt động tốt)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, PROJECT_ROOT)

from tool.rag_tool import search_documents  # Re-export nguyên hàm đã có
from tool.web_tool import search_internet


def search_internet_tool(tu_khoa: str):
    """
    Tìm kiếm thông tin trên Internet (Google/DuckDuckGo).
    Sử dụng khi cần thông tin thời sự, xu hướng thị trường, hoặc data bên ngoài công ty.
    
    tu_khoa: Từ khóa tìm kiếm.
    """
    return search_internet(tu_khoa)


# Re-export để các Agent import trực tiếp
__all__ = ["search_documents", "search_internet_tool"]
