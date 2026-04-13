# -*- coding: utf-8 -*-
"""
Admin Agent - Trưởng phòng Hành chính
Xử lý: Cơ sở vật chất, mua sắm, phòng họp, sự kiện nội bộ, tài sản công ty
"""
from agents.base_agent import BaseAgent
from config.models import get_smart_router

# Shared tools
from tools.shared.zalo_tools import send_zalo_to_group
from tools.shared.rag_tools import search_documents
from tools.shared.calendar_tools import get_calendar_events

# Private tools (chỉ Admin dùng)
from tools.private.admin_tools import (
    dat_phong_hop,
    yeu_cau_mua_sam,
    bao_cao_tai_san,
)


class AdminAgent(BaseAgent):
    """Agent chuyên trách Hành chính - Văn phòng"""
    
    def __init__(self, model=None):
        super().__init__(
            department="admin",
            prompt_file="admin_prompt.txt",
            model=model or get_smart_router(),
            shared_tools=[
                search_documents,
                send_zalo_to_group,
                get_calendar_events,
            ],
            private_tools=[
                dat_phong_hop,
                yeu_cau_mua_sam,
                bao_cao_tai_san,
            ],
            max_iters=10,
        )
