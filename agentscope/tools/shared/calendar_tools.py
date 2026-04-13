# -*- coding: utf-8 -*-
"""
Calendar Tools - Công cụ quản lý lịch (DÙNG CHUNG)
Tích hợp với Lark Calendar hoặc Google Calendar.
"""
from agentscope.tool import ToolResponse


def get_calendar_events(ngay: str = "", phong_ban: str = "") -> ToolResponse:
    """
    Xem lịch hẹn, phòng họp, lịch phỏng vấn theo ngày hoặc phòng ban.
    
    ngay: Ngày cần xem (VD: "2026-04-08", "hôm nay", "tuần này"). Nếu trống sẽ lấy hôm nay.
    phong_ban: Lọc theo phòng ban (VD: "hr", "mkt"). Nếu trống sẽ lấy tất cả.
    """
    # TODO: Tích hợp Lark Calendar API hoặc Google Calendar API
    # Hiện tại trả về placeholder
    return ToolResponse(
        content=(
            f"📅 Lịch ngày {ngay or 'hôm nay'}"
            + (f" - Phòng {phong_ban.upper()}" if phong_ban else "") + ":\n"
            "⚠️ Tính năng xem lịch đang được phát triển. "
            "Vui lòng liên hệ admin để thiết lập kết nối Lark Calendar."
        )
    )
