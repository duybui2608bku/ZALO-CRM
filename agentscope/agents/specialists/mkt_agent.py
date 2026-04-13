# -*- coding: utf-8 -*-
"""
MKT Agent - Trưởng phòng Marketing
Xử lý: Quảng cáo, content, chiến lược, phân tích dữ liệu ads, copywriting
"""
from agents.base_agent import BaseAgent
from config.models import get_smart_router

# Shared tools
from tools.shared.zalo_tools import send_zalo_to_group
from tools.shared.rag_tools import search_documents
from tools.shared.rag_tools import search_internet_tool

# Private tools (chỉ MKT dùng)
from tools.private.mkt_tools import (
    phan_tich_quang_cao,
    len_lich_dang_bai,
    tao_bao_cao_mkt,
)


class MKTAgent(BaseAgent):
    """Agent chuyên trách Marketing"""
    
    def __init__(self, model=None):
        super().__init__(
            department="mkt",
            prompt_file="mkt_prompt.txt",
            model=model or get_smart_router(),
            shared_tools=[
                search_documents,
                send_zalo_to_group,
                search_internet_tool,
            ],
            private_tools=[
                phan_tich_quang_cao,
                len_lich_dang_bai,
                tao_bao_cao_mkt,
            ],
            max_iters=10,
        )
