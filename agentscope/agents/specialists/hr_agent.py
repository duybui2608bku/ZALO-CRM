# -*- coding: utf-8 -*-
"""
HR Agent - Trưởng phòng Nhân sự
Xử lý: Nghỉ phép, lương, chấm công, tuyển dụng, nội quy, hồ sơ nhân viên
"""
from agents.base_agent import BaseAgent
from config.models import get_smart_router

# Shared tools (sẽ import từ tools/shared/)
from tools.shared.zalo_tools import send_zalo_to_group
from tools.shared.rag_tools import search_documents
from tools.shared.calendar_tools import get_calendar_events

# Private tools (chỉ HR dùng)
from tools.private.hr_tools import (
    cap_nhat_thong_tin_nhan_vien,
    doc_thong_tin_nhan_vien,
    tao_don_nghi_phep,
    tinh_luong,
)


class HRAgent(BaseAgent):
    """Agent chuyên trách Nhân sự - HR"""
    
    def __init__(self, model=None):
        super().__init__(
            department="hr",
            prompt_file="hr_prompt.txt",
            model=model or get_smart_router(),
            shared_tools=[
                search_documents,
                send_zalo_to_group,
                get_calendar_events,
            ],
            private_tools=[
                cap_nhat_thong_tin_nhan_vien,
                doc_thong_tin_nhan_vien,
                tao_don_nghi_phep,
                tinh_luong,
            ],
            max_iters=10,
        )
