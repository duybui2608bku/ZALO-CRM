# -*- coding: utf-8 -*-
"""
Admin Tools - Công cụ RIÊNG cho phòng Hành chính
Chỉ Admin Agent dùng: Đặt phòng họp, mua sắm, kiểm kê tài sản
"""
from agentscope.tool import ToolResponse
from datetime import datetime


def dat_phong_hop(phong: str, thoi_gian_bat_dau: str, thoi_gian_ket_thuc: str, chu_de: str = "", nguoi_tham_du: str = "") -> ToolResponse:
    """
    Đặt phòng họp cho cuộc họp nội bộ.
    
    phong: Tên/mã phòng họp (VD: "Phòng A1", "Phòng lớn tầng 3").
    thoi_gian_bat_dau: Giờ bắt đầu (VD: "2026-04-10 09:00").
    thoi_gian_ket_thuc: Giờ kết thúc (VD: "2026-04-10 10:30").
    chu_de: Chủ đề cuộc họp.
    nguoi_tham_du: Danh sách người tham dự (cách nhau bằng dấu phẩy).
    """
    # TODO: Tích hợp Lark Calendar - đặt phòng họp
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    return ToolResponse(
        content=(
            f"🏢 ĐÃ ĐẶT PHÒNG HỌP:\n"
            f"- Phòng: {phong}\n"
            f"- Thời gian: {thoi_gian_bat_dau} → {thoi_gian_ket_thuc}\n"
            f"- Chủ đề: {chu_de or 'Họp nội bộ'}\n"
            f"- Tham dự: {nguoi_tham_du or 'Chưa xác định'}\n"
            f"- Đặt lúc: {now}\n"
            f"📌 Nhớ chuẩn bị tài liệu + thiết bị trước 15 phút nhé!"
        )
    )


def yeu_cau_mua_sam(mat_hang: str, so_luong: int = 1, ngan_sach_du_kien: str = "", ghi_chu: str = "", bo_phan_yeu_cau: str = "") -> ToolResponse:
    """
    Tạo phiếu yêu cầu mua sắm văn phòng phẩm / trang thiết bị.
    
    mat_hang: Tên mặt hàng cần mua (VD: "Giấy A4", "Chuột không dây", "Máy in màu").
    so_luong: Số lượng cần mua.
    ngan_sach_du_kien: Ngân sách dự kiến (VD: "500.000đ", "2 triệu").
    ghi_chu: Ghi chú thêm (yêu cầu đặc biệt, brand preference...).
    bo_phan_yeu_cau: Bộ phận đề nghị mua (VD: "Marketing", "HR").
    """
    # TODO: Tích hợp Lark Base - bảng Mua sắm
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    return ToolResponse(
        content=(
            f"🛒 PHIẾU YÊU CẦU MUA SẮM:\n"
            f"- Mặt hàng: {mat_hang}\n"
            f"- Số lượng: {so_luong}\n"
            f"- Ngân sách: {ngan_sach_du_kien or 'Chưa xác định'}\n"
            f"- Bộ phận yêu cầu: {bo_phan_yeu_cau or 'Chung'}\n"
            f"- Ghi chú: {ghi_chu or 'Không'}\n"
            f"- Tạo lúc: {now}\n"
            f"⏳ Phiếu đang chờ Sếp duyệt. Em sẽ thông báo kết quả sớm nhất."
        )
    )


def bao_cao_tai_san(bo_phan: str = "", loai_tai_san: str = "") -> ToolResponse:
    """
    Kiểm kê và báo cáo tài sản công ty.
    
    bo_phan: Lọc theo bộ phận (VD: "Marketing", "HR"). Trống = tất cả.
    loai_tai_san: Lọc theo loại (VD: "máy tính", "bàn ghế", "điện thoại"). Trống = tất cả.
    """
    # TODO: Tích hợp Lark Base - bảng Tài sản
    return ToolResponse(
        content=(
            f"📊 BÁO CÁO TÀI SẢN"
            + (f" - Bộ phận: {bo_phan}" if bo_phan else "") 
            + (f" - Loại: {loai_tai_san}" if loai_tai_san else "") + "\n"
            f"⚠️ Tính năng kiểm kê tài sản đang được phát triển.\n"
            f"Vui lòng kiểm tra bảng Tài sản trên Lark Base hoặc liên hệ phòng Hành chính."
        )
    )
