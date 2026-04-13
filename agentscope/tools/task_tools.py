# -*- coding: utf-8 -*-
"""
Task Tools - Công cụ quản lý Task/Deadline
Bọc lại tool/database_tool.py cho Task & Deadline Agent sử dụng.
"""
import os
import sys
from agentscope.tool import ToolResponse

# Re-use từ tool/database_tool.py
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from tool.database_tool import (
    giao_viec as _giao_viec,
    cap_nhat_trang_thai_task as _cap_nhat_task,
    doc_thong_tin_nhan_vien as _doc_nv,
    _get_headers,
    LARK_APP_TOKEN,
    LARK_TASK_TABLE_ID,
    LARK_TABLE_ID,
)
import requests


# Re-export giao_viec nguyên bản
def giao_viec(ten_nhan_vien: str, tieu_de_cong_viec: str, chi_tiet: str = "", muc_uu_tien: str = "Ưu tiên 2", bo_phan: str = "", gui_zalo: bool = True) -> ToolResponse:
    """
    Giao việc cho nhân viên: Tạo Task mới trên Lark Base + thông báo Zalo.
    
    ten_nhan_vien: Tên/nickname nhân viên được giao việc.
    tieu_de_cong_viec: Tiêu đề công việc.
    chi_tiet: Mô tả chi tiết.
    muc_uu_tien: "Ưu tiên 1", "Ưu tiên 2", hoặc "Ưu tiên 3".
    bo_phan: Bộ phận (Marketing, Media, Telesales, HR). Tự lấy từ hồ sơ nếu trống.
    gui_zalo: Có gửi thông báo Zalo không. Mặc định True.
    """
    return _giao_viec(ten_nhan_vien, tieu_de_cong_viec, chi_tiet, muc_uu_tien, bo_phan, gui_zalo)


def cap_nhat_trang_thai_task(zalo_id_nguoi_bao_cao: str, tieu_de_task: str = "", trang_thai_moi: str = "Hoàn thành", tien_do: int = 100, ket_qua: str = "", ghi_chu: str = "", duong_dan_file: str = "") -> ToolResponse:
    """
    Cập nhật trạng thái + tiến độ của Task trên Lark Base.
    
    zalo_id_nguoi_bao_cao: Zalo ID người đang báo cáo.
    tieu_de_task: Tên task muốn cập nhật (trống = lấy task mới nhất).
    trang_thai_moi: "Hoàn thành", "Đang thực hiện", "Cần trợ giúp", "Thất bại".
    tien_do: % tiến độ (0-100).
    ket_qua: Mô tả kết quả.
    ghi_chu: Ghi chú thêm.
    duong_dan_file: Đường dẫn file đính kèm (nếu có).
    """
    return _cap_nhat_task(zalo_id_nguoi_bao_cao, tieu_de_task, trang_thai_moi, tien_do, ket_qua, ghi_chu, duong_dan_file)


def get_employee_tasks(zalo_id: str = "", ten_nhan_vien: str = "") -> ToolResponse:
    """
    Xem danh sách task đang được giao cho nhân viên.
    
    zalo_id: Zalo UID nhân viên. Ưu tiên dùng field này.
    ten_nhan_vien: Tên nhân viên (nếu không biết zalo_id).
    """
    headers = _get_headers()
    if not headers:
        return ToolResponse(content="❌ Lỗi kết nối Lark Base.")
    
    # Tìm nhân viên
    nv_profile = None
    if zalo_id:
        nv_profile = _doc_nv(zalo_id)
    
    if not nv_profile and ten_nhan_vien:
        from tool.database_tool import _tim_nhan_vien_theo_ten
        nv_info = _tim_nhan_vien_theo_ten(ten_nhan_vien)
        if nv_info:
            nv_profile = {
                "_record_id": nv_info["record_id"],
                "ho_ten": nv_info["ho_ten"],
            }
    
    if not nv_profile or not nv_profile.get("_record_id"):
        return ToolResponse(content=f"Không tìm thấy nhân viên '{ten_nhan_vien or zalo_id}'.")
    
    nv_record_id = nv_profile["_record_id"]
    nv_ten = nv_profile.get("ho_ten", "")
    
    try:
        resp = requests.get(
            f"https://open.larksuite.com/open-apis/bitable/v1/apps/{LARK_APP_TOKEN}/tables/{LARK_TASK_TABLE_ID}/records",
            headers=headers, params={"page_size": 500}, timeout=10
        )
        data = resp.json()
        if data.get("code") != 0:
            return ToolResponse(content=f"Lỗi đọc Tasks: {data.get('msg')}")
        
        tasks = []
        for item in data.get("data", {}).get("items", []):
            fields = item.get("fields", {})
            nguoi_pt = fields.get("Người phụ trách", [])
            
            is_owner = False
            if isinstance(nguoi_pt, list):
                for link in nguoi_pt:
                    if isinstance(link, dict):
                        if nv_record_id in link.get("record_ids", []):
                            is_owner = True
                            break
            
            if is_owner:
                trang_thai = fields.get("Trạng thái", "?")
                tien_do = fields.get("Tiến độ", 0)
                try:
                    tien_do = f"{float(tien_do)*100:.0f}%"
                except:
                    tien_do = "?"
                    
                tasks.append({
                    "task": fields.get("Task", "Không tên"),
                    "trang_thai": trang_thai,
                    "tien_do": tien_do,
                    "uu_tien": fields.get("Ưu tiên", "?"),
                })
        
        if not tasks:
            return ToolResponse(content=f"📋 {nv_ten} hiện không có task nào trên hệ thống.")
        
        result = f"📋 DANH SÁCH TASK CỦA {nv_ten} ({len(tasks)} task):\n\n"
        for i, t in enumerate(tasks, 1):
            icon = "✅" if t["trang_thai"] == "Hoàn thành" else "🔄" if t["trang_thai"] == "Đang thực hiện" else "⚠️"
            result += f"{i}. {icon} {t['task']}\n   Trạng thái: {t['trang_thai']} | Tiến độ: {t['tien_do']} | {t['uu_tien']}\n"
        
        return ToolResponse(content=result)
        
    except Exception as e:
        return ToolResponse(content=f"❌ Lỗi: {str(e)}")
