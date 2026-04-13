# -*- coding: utf-8 -*-
"""
Media Agent - Trưởng phòng Media
Xử lý: Thiết kế, dựng phim, TikTok, chỉnh ảnh/video, quản lý kho tư liệu
"""
from agents.base_agent import BaseAgent
from config.models import get_smart_router

# Shared tools
from tools.shared.zalo_tools import send_zalo_to_group
from tools.shared.rag_tools import search_documents

# Private tools (chỉ Media dùng)
from tools.private.media_tools import (
    kiem_tra_tien_do_media,
    cap_nhat_asset,
    tao_brief_sang_tao,
)


class MediaAgent(BaseAgent):
    """Agent chuyên trách Media & Creative"""
    
    def __init__(self, model=None):
        super().__init__(
            department="media",
            prompt_file="media_prompt.txt",
            model=model or get_smart_router(),
            shared_tools=[
                search_documents,
                send_zalo_to_group,
            ],
            private_tools=[
                kiem_tra_tien_do_media,
                cap_nhat_asset,
                tao_brief_sang_tao,
            ],
            max_iters=10,
        )
