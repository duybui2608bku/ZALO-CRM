# -*- coding: utf-8 -*-
"""
Sales Agent - Trưởng phòng Telesale
Xử lý: Bán hàng, CSKH, doanh số, pipeline, đơn hàng, kịch bản tư vấn
"""
from agents.base_agent import BaseAgent
from config.models import get_smart_router

# Shared tools
from tools.shared.zalo_tools import send_zalo_to_group
from tools.shared.rag_tools import search_documents, search_internet_tool

# Private tools (chỉ Sale dùng)
from tools.private.sales_tools import (
    bao_cao_doanh_so,
    tra_cuu_don_hang,
    cap_nhat_lead,
)


class SalesAgent(BaseAgent):
    """Agent chuyên trách Telesale & CSKH"""
    
    def __init__(self, model=None):
        super().__init__(
            department="sales",
            prompt_file="sales_prompt.txt",
            model=model or get_smart_router(),
            shared_tools=[
                search_documents,
                send_zalo_to_group,
                search_internet_tool,
            ],
            private_tools=[
                bao_cao_doanh_so,
                tra_cuu_don_hang,
                cap_nhat_lead,
            ],
            max_iters=10,
        )
