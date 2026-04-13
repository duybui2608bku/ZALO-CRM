# -*- coding: utf-8 -*-
"""
Sales Tools - Công cụ RIÊNG cho phòng Telesale
Chỉ Sales Agent mới được sử dụng: Doanh số, đơn hàng, CRM lead
"""
from agentscope.tool import ToolResponse
from datetime import datetime


def bao_cao_doanh_so(thoi_gian: str = "hôm nay", nhan_vien: str = "") -> ToolResponse:
    """
    Lấy báo cáo doanh số bán hàng.
    
    thoi_gian: Khoảng thời gian: "hôm nay", "tuần này", "tháng này", "quý này".
    nhan_vien: Tên nhân viên cần xem (nếu trống sẽ lấy toàn bộ team).
    """
    # TODO: Tích hợp CRM / Lark Base bảng Doanh số
    return ToolResponse(
        content=(
            f"💰 BÁO CÁO DOANH SỐ - {thoi_gian.upper()}"
            + (f" | NV: {nhan_vien}" if nhan_vien else " | TOÀN TEAM") + "\n"
            f"⚠️ Tính năng auto-report doanh số đang được phát triển.\n"
            f"Vui lòng cập nhật doanh số trên Lark Base hoặc gửi file báo cáo hàng ngày."
        )
    )


def tra_cuu_don_hang(ma_don: str = "", ten_khach: str = "") -> ToolResponse:
    """
    Tra cứu trạng thái đơn hàng.
    
    ma_don: Mã đơn hàng (VD: "DH-20260408-001").
    ten_khach: Tên khách hàng (nếu không biết mã đơn).
    """
    # TODO: Tích hợp hệ thống đơn hàng (ERP / Lark Base)
    search_by = f"Mã đơn: {ma_don}" if ma_don else f"Khách: {ten_khach}"
    return ToolResponse(
        content=(
            f"📦 TRA CỨU ĐƠN HÀNG - {search_by}\n"
            f"⚠️ Tính năng tra cứu đơn hàng đang được kết nối.\n"
            f"Vui lòng kiểm tra trên hệ thống quản lý đơn hàng hoặc liên hệ kho."
        )
    )


def cap_nhat_lead(ten_khach: str, trang_thai: str = "Liên hệ lần 1", ghi_chu: str = "", nhan_vien_phu_trach: str = "") -> ToolResponse:
    """
    Cập nhật trạng thái lead trong CRM pipeline.
    
    ten_khach: Tên khách hàng / lead.
    trang_thai: Trạng thái mới: "Liên hệ lần 1", "Đã tư vấn", "Đang cân nhắc", "Chốt đơn", "Từ chối".
    ghi_chu: Ghi chú cuộc gọi / tương tác.
    nhan_vien_phu_trach: Tên NV phụ trách lead này.
    """
    # TODO: Tích hợp CRM (Lark Base bảng Leads)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    return ToolResponse(
        content=(
            f"📋 CẬP NHẬT LEAD:\n"
            f"- Khách: {ten_khach}\n"
            f"- Trạng thái: {trang_thai}\n"
            f"- Phụ trách: {nhan_vien_phu_trach or 'Chưa gán'}\n"
            f"- Ghi chú: {ghi_chu or 'Không'}\n"
            f"- Cập nhật: {now}\n"
            f"💡 Nhớ follow-up trong vòng 24h nhé!"
        )
    )
