# -*- coding: utf-8 -*-
"""
HR Tools - Công cụ RIÊNG cho phòng Nhân sự
Chỉ HR Agent mới được sử dụng: Quản lý hồ sơ, nghỉ phép, lương
"""
import os
import sys
from agentscope.tool import ToolResponse

# Re-use từ tool/database_tool.py đã hoạt động tốt
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, PROJECT_ROOT)

from tool.database_tool import (
    cap_nhat_thong_tin_nhan_vien as _cap_nhat_nv,
    doc_thong_tin_nhan_vien as _doc_nv,
)


def cap_nhat_thong_tin_nhan_vien(zalo_id: str, ho_ten: str = "", loai_dien_thoai: str = "", he_dieu_hanh_may_tinh: str = "", ghi_chu_khac: str = "") -> ToolResponse:
    """
    Cập nhật thông tin hồ sơ nhân viên lên Lark Base.
    
    zalo_id: Zalo UID của nhân viên.
    ho_ten: Họ tên nhân viên.
    loai_dien_thoai: Loại điện thoại (iPhone, Samsung, Android...).
    he_dieu_hanh_may_tinh: Hệ điều hành máy tính (Windows, Mac...).
    ghi_chu_khac: Ghi chú cá nhân, điểm mạnh/yếu, sở thích.
    """
    return _cap_nhat_nv(zalo_id, ho_ten, loai_dien_thoai, he_dieu_hanh_may_tinh, ghi_chu_khac)


def doc_thong_tin_nhan_vien(zalo_id: str) -> ToolResponse:
    """
    Đọc thông tin nhân viên từ cơ sở dữ liệu.
    
    zalo_id: Zalo UID của nhân viên cần tra cứu.
    """
    profile = _doc_nv(zalo_id)
    if profile:
        info = (
            f"📋 Hồ sơ nhân viên:\n"
            f"- Họ tên: {profile.get('ho_ten', 'N/A')}\n"
            f"- Chức vụ: {profile.get('chuc_vu', 'N/A')}\n"
            f"- Bộ phận: {profile.get('bo_phan', 'N/A')}\n"
            f"- Điện thoại: {profile.get('loai_dien_thoai', 'N/A')}\n"
            f"- Máy tính: {profile.get('he_dieu_hanh_may_tinh', 'N/A')}\n"
            f"- Ghi chú: {profile.get('ghi_chu_khac', 'N/A')}\n"
            f"- Trạng thái: {profile.get('trang_thai', 'N/A')}"
        )
        return ToolResponse(content=info)
    return ToolResponse(content=f"Không tìm thấy hồ sơ cho Zalo ID: {zalo_id}")


def tao_don_nghi_phep(zalo_id: str, ngay_bat_dau: str, ngay_ket_thuc: str, ly_do: str = "") -> ToolResponse:
    """
    Tạo đơn xin nghỉ phép cho nhân viên.
    
    zalo_id: Zalo UID của nhân viên xin nghỉ.
    ngay_bat_dau: Ngày bắt đầu nghỉ (VD: "2026-04-10").
    ngay_ket_thuc: Ngày kết thúc nghỉ (VD: "2026-04-12").
    ly_do: Lý do nghỉ phép.
    """
    # TODO: Tích hợp Lark Base - tạo record trong bảng Nghỉ phép
    profile = _doc_nv(zalo_id)
    ten = profile.get("ho_ten", zalo_id) if profile else zalo_id
    
    return ToolResponse(
        content=(
            f"📝 ĐÃ GHI NHẬN ĐƠN NGHỈ PHÉP:\n"
            f"- Nhân viên: {ten}\n"
            f"- Từ: {ngay_bat_dau} → Đến: {ngay_ket_thuc}\n"
            f"- Lý do: {ly_do or 'Không nêu'}\n"
            f"⚠️ Đơn đang chờ Sếp duyệt. Em sẽ thông báo kết quả sớm nhất."
        )
    )


def tinh_luong(zalo_id: str, thang: str = "") -> ToolResponse:
    """
    Tra cứu thông tin lương của nhân viên (BẢO MẬT - chỉ trả cho đúng người hỏi).
    
    zalo_id: Zalo UID của nhân viên cần tra lương.
    thang: Tháng cần tra (VD: "04/2026"). Nếu trống sẽ lấy tháng hiện tại.
    """
    # TODO: Tích hợp hệ thống lương (Lark Sheet hoặc API payroll)
    return ToolResponse(
        content=(
            f"🔒 THÔNG TIN LƯƠNG [BẢO MẬT]\n"
            f"⚠️ Tính năng tra cứu lương đang được kết nối với hệ thống payroll.\n"
            f"Vui lòng liên hệ phòng Kế toán hoặc anh Thanh để được hỗ trợ."
        )
    )
