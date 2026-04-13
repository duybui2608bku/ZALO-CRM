# -*- coding: utf-8 -*-
"""
Media Tools - Công cụ RIÊNG cho phòng Media
Chỉ Media Agent mới được sử dụng: Quản lý project, asset, brief sáng tạo
"""
from agentscope.tool import ToolResponse
from datetime import datetime


def kiem_tra_tien_do_media(project_name: str = "") -> ToolResponse:
    """
    Kiểm tra tiến độ các project Media đang thực hiện.
    
    project_name: Tên project cần kiểm tra. Nếu trống sẽ liệt kê tất cả project đang chạy.
    """
    # TODO: Tích hợp Lark Base - bảng Project Media
    return ToolResponse(
        content=(
            f"🎬 TIẾN ĐỘ MEDIA {f'- Project: {project_name}' if project_name else '- Tổng quan'}:\n"
            f"⚠️ Tính năng tracking project Media đang được phát triển.\n"
            f"Vui lòng cập nhật tiến độ trực tiếp trên Lark Base hoặc báo cáo qua nhóm."
        )
    )


def cap_nhat_asset(ten_asset: str, loai: str = "image", duong_dan: str = "", ghi_chu: str = "") -> ToolResponse:
    """
    Cập nhật kho tài nguyên hình ảnh/video của công ty.
    
    ten_asset: Tên file hoặc mô tả tài nguyên (VD: "Banner KM tháng 4").
    loai: Loại tài nguyên: "image", "video", "psd", "ai", "other".
    duong_dan: Đường dẫn file (nếu có).
    ghi_chu: Ghi chú thêm (kích thước, định dạng, mục đích sử dụng...).
    """
    # TODO: Tích hợp Lark Drive hoặc Google Drive API
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    return ToolResponse(
        content=(
            f"📁 ĐÃ GHI NHẬN ASSET MỚI:\n"
            f"- Tên: {ten_asset}\n"
            f"- Loại: {loai.upper()}\n"
            f"- Đường dẫn: {duong_dan or 'Chưa upload'}\n"
            f"- Ghi chú: {ghi_chu or 'Không'}\n"
            f"- Thời gian: {now}"
        )
    )


def tao_brief_sang_tao(tieu_de: str, mo_ta: str = "", target_audience: str = "", tone_mood: str = "", kich_thuoc: str = "") -> ToolResponse:
    """
    Tạo brief sáng tạo cho team Media (thiết kế, quay phim, edit video).
    
    tieu_de: Tiêu đề dự án sáng tạo (VD: "Banner Facebook KM 30/4").
    mo_ta: Mô tả chi tiết yêu cầu sáng tạo.
    target_audience: Đối tượng mục tiêu (VD: "Nữ 25-35, quan tâm mỹ phẩm").
    tone_mood: Tone & Mood mong muốn (VD: "Trẻ trung, năng động, màu pastel").
    kich_thuoc: Kích thước output (VD: "1080x1080", "16:9", "9:16 Reels").
    """
    # TODO: Lưu vào Lark Base bảng Creative Brief
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    return ToolResponse(
        content=(
            f"🎨 CREATIVE BRIEF MỚI:\n"
            f"{'='*35}\n"
            f"📌 Tiêu đề: {tieu_de}\n"
            f"📝 Mô tả: {mo_ta or 'Chưa có'}\n"
            f"👥 Target: {target_audience or 'Chưa xác định'}\n"
            f"🎭 Tone/Mood: {tone_mood or 'Tùy ý sáng tạo'}\n"
            f"📐 Kích thước: {kich_thuoc or 'Chưa xác định'}\n"
            f"⏰ Tạo lúc: {now}\n"
            f"{'='*35}\n"
            f"💡 Team Media vui lòng bắt đầu Phase 1: Concept & Sketch!"
        )
    )
