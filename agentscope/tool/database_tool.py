import os
import requests
from agentscope.tool import ToolResponse

# === CẤU HÌNH LARK BASE ===
LARK_APP_ID = "cli_a940bad015f85ed4"
LARK_APP_SECRET = "YVab9i6X11t2EYKujvhqpgUZCAjSg6SD"
LARK_APP_TOKEN = "TL5YbyfLda1MgasSm7JlXpmjgyb"
LARK_TABLE_ID = "tblaXQ7n1LH26Fit"

# File database cục bộ (Level 3)
LOCAL_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "database", "lark_profiles_replica.json")
os.makedirs(os.path.dirname(LOCAL_DB_PATH), exist_ok=True)

# Cache token để tránh gọi API quá nhiều
_token_cache = {"token": None, "expire_at": 0}

def _get_tenant_token():
    """Lấy Tenant Access Token từ Lark API (có caching)"""
    import time
    now = time.time()
    if _token_cache["token"] and now < _token_cache["expire_at"]:
        return _token_cache["token"]
    
    resp = requests.post(
        "https://open.larksuite.com/open-apis/auth/v3/tenant_access_token/internal",
        json={"app_id": LARK_APP_ID, "app_secret": LARK_APP_SECRET},
        timeout=10
    )
    data = resp.json()
    if data.get("code") != 0:
        print("Lỗi lấy Lark token:", data.get("msg"))
        return None
    
    _token_cache["token"] = data["tenant_access_token"]
    _token_cache["expire_at"] = now + data.get("expire", 7200) - 60  # Trừ 60s buffer
    return _token_cache["token"]

def _get_headers():
    """Header chuẩn cho mọi request Lark"""
    token = _get_tenant_token()
    if not token:
        return None
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=utf-8"
    }

def sync_lark_profiles_to_local() -> bool:
    """Tải toàn bộ hồ sơ từ Lark Base về lưu cục bộ (Replica)"""
    import json
    headers = _get_headers()
    if not headers:
        return False
        
    try:
        resp = requests.get(
            f"https://open.larksuite.com/open-apis/bitable/v1/apps/{LARK_APP_TOKEN}/tables/{LARK_TABLE_ID}/records",
            headers=headers,
            params={"page_size": 500},
            timeout=10
        )
        data = resp.json()
        if data.get("code") != 0:
            print("Lỗi đồng bộ Lark Base:", data.get("msg"))
            return False
            
        items = data.get("data", {}).get("items", [])
        profiles = {}
        
        for item in items:
            fields = item.get("fields", {})
            uid = str(fields.get("uid_zalo", "")).strip()
            if uid:
                profiles[uid] = {
                    "zalo_id": uid,
                    "ho_ten": fields.get("ho_ten", ""),
                    "loai_dien_thoai": fields.get("thiet_bi_di_dong", ""),
                    "he_dieu_hanh_may_tinh": fields.get("thiet_bi_may_tinh", ""),
                    "ghi_chu_khac": " | ".join(filter(None, [
                        fields.get("dac_tinh_ca_nhan", ""),
                        fields.get("diem_manh", "") and f"Điểm mạnh: {fields.get('diem_manh', '')}",
                        fields.get("diem_yeu", "") and f"Điểm yếu: {fields.get('diem_yeu', '')}",
                        fields.get("ghi_chu", ""),
                    ])),
                    "nick_name": fields.get("nick_name", ""),
                    "chuc_vu": fields.get("chuc_vu", ""),
                    "bo_phan": fields.get("bo_phan", ""),
                    "trang_thai": fields.get("trang_thai", ""),
                    "_record_id": item.get("record_id", ""),
                }
                
        with open(LOCAL_DB_PATH, "w", encoding="utf-8") as f:
            json.dump(profiles, f, ensure_ascii=False, indent=4)
        print(f"✅ Đã đồng bộ {len(profiles)} hồ sơ nhân sự xuống Local Database.")
        return True
    except Exception as e:
        print("Lỗi kết nối khi đồng bộ Lark:", e)
        return False

def doc_thong_tin_nhan_vien(zalo_id: str) -> dict:
    """
    Đọc thông tin nhân viên từ DATABASE CỤC BỘ (Tốc độ 0.001s).
    """
    import json
    
    # Nếu file local chưa có, bắt buộc đồng bộ lần đầu
    if not os.path.exists(LOCAL_DB_PATH):
        sync_lark_profiles_to_local()
        
    try:
        with open(LOCAL_DB_PATH, "r", encoding="utf-8") as f:
            profiles = json.load(f)
            return profiles.get(zalo_id.strip())
    except:
        return None


def cap_nhat_thong_tin_nhan_vien(zalo_id: str, ho_ten: str = "", loai_dien_thoai: str = "", he_dieu_hanh_may_tinh: str = "", ghi_chu_khac: str = "") -> ToolResponse:
    """
    Công cụ để bạn (AI) cập nhật thông tin cá nhân hoặc thiết bị của người đang chat vào Hệ thống Hồ sơ Nhân sự trên Lark Base.
    zalo_id: Mã Zalo (ID) của người đang chat (BẠN BẮT BUỘC PHẢI HỎI HOẶC LẤY TỪ HỆ THỐNG).
    ho_ten: Tên của nhân viên nếu họ cung cấp.
    loai_dien_thoai: Ví dụ: iPhone, Android, Samsung...
    he_dieu_hanh_may_tinh: Ví dụ: Windows, Mac, Macbook...
    ghi_chu_khac: Sở thích, điểm yếu, điểm mạnh hoặc lưu ý riêng để tiện hỗ trợ sau này.
    """
    headers = _get_headers()
    if not headers:
        return ToolResponse(content="Lỗi: Không kết nối được Lark Base (token fail).")
    
    # Kiểm tra xem nhân viên đã tồn tại chưa
    existing = doc_thong_tin_nhan_vien(zalo_id)
    
    try:
        if existing and existing.get("_record_id"):
            # CẬP NHẬT record hiện có
            record_id = existing["_record_id"]
            update_fields = {}
            if ho_ten:
                update_fields["ho_ten"] = ho_ten
            if loai_dien_thoai:
                update_fields["thiet_bi_di_dong"] = loai_dien_thoai
            if he_dieu_hanh_may_tinh:
                update_fields["thiet_bi_may_tinh"] = he_dieu_hanh_may_tinh
            if ghi_chu_khac:
                update_fields["ghi_chu"] = ghi_chu_khac
            
            if not update_fields:
                return ToolResponse(content="Không có thông tin mới nào để cập nhật.")
            
            resp = requests.put(
                f"https://open.larksuite.com/open-apis/bitable/v1/apps/{LARK_APP_TOKEN}/tables/{LARK_TABLE_ID}/records/{record_id}",
                headers=headers,
                json={"fields": update_fields},
                timeout=10
            )
            data = resp.json()
            if data.get("code") != 0:
                return ToolResponse(content=f"Lỗi cập nhật Lark Base: {data.get('msg')}")
            
            return ToolResponse(content=f"ĐÃ CẬP NHẬT THÀNH CÔNG HỒ SƠ trên Lark Base cho {ho_ten or existing.get('ho_ten', zalo_id)}. Điện thoại: {loai_dien_thoai or existing.get('loai_dien_thoai', '')}, Máy tính: {he_dieu_hanh_may_tinh or existing.get('he_dieu_hanh_may_tinh', '')}.")
        else:
            # TẠO MỚI record
            new_fields = {"uid_zalo": zalo_id}
            if ho_ten:
                new_fields["ho_ten"] = ho_ten
            if loai_dien_thoai:
                new_fields["thiet_bi_di_dong"] = loai_dien_thoai
            if he_dieu_hanh_may_tinh:
                new_fields["thiet_bi_may_tinh"] = he_dieu_hanh_may_tinh
            if ghi_chu_khac:
                new_fields["ghi_chu"] = ghi_chu_khac
            
            resp = requests.post(
                f"https://open.larksuite.com/open-apis/bitable/v1/apps/{LARK_APP_TOKEN}/tables/{LARK_TABLE_ID}/records",
                headers=headers,
                json={"fields": new_fields},
                timeout=10
            )
            data = resp.json()
            if data.get("code") != 0:
                return ToolResponse(content=f"Lỗi tạo mới trên Lark Base: {data.get('msg')}")
            
            return ToolResponse(content=f"ĐÃ TẠO MỚI HỒ SƠ trên Lark Base cho {ho_ten or zalo_id}. Điện thoại: {loai_dien_thoai}, Máy tính: {he_dieu_hanh_may_tinh}.")
    
    except Exception as e:
        return ToolResponse(content=f"Lỗi kết nối Lark Base: {str(e)}")


# =====================================================================
# PHẦN 2: QUẢN LÝ GIAO VIỆC (TASKS) - Liên kết bảng Tasks trên Lark
# =====================================================================
LARK_TASK_TABLE_ID = "tbluWkgumAlxMjpD"
ZALO_NEXT_API = "http://localhost:3000/api/messages"  # Next.js Zalo connector


def _tim_nhan_vien_theo_ten(ten: str) -> dict:
    """Tìm nhân viên trong Lark Base theo tên (gần đúng)"""
    headers = _get_headers()
    if not headers:
        return None
    try:
        resp = requests.get(
            f"https://open.larksuite.com/open-apis/bitable/v1/apps/{LARK_APP_TOKEN}/tables/{LARK_TABLE_ID}/records",
            headers=headers, params={"page_size": 500}, timeout=10
        )
        data = resp.json()
        if data.get("code") != 0:
            return None
        
        ten_lower = ten.lower().strip()
        for item in data.get("data", {}).get("items", []):
            fields = item.get("fields", {})
            ho_ten = str(fields.get("ho_ten", "")).lower().strip()
            nick = str(fields.get("nick_name", "")).lower().strip()
            if ten_lower in ho_ten or ten_lower in nick or ho_ten in ten_lower:
                return {
                    "record_id": item["record_id"],
                    "ho_ten": fields.get("ho_ten", ""),
                    "nick_name": fields.get("nick_name", ""),
                    "uid_zalo": str(fields.get("uid_zalo", "")).strip(),
                    "bo_phan": fields.get("bo_phan", ""),
                    "chuc_vu": fields.get("chuc_vu", ""),
                }
        return None
    except Exception as e:
        print("Lỗi tìm nhân viên:", e)
        return None


def giao_viec(ten_nhan_vien: str, tieu_de_cong_viec: str, chi_tiet: str = "", muc_uu_tien: str = "Ưu tiên 2", bo_phan: str = "", gui_zalo: bool = True) -> ToolResponse:
    """
    Công cụ để bạn (AI) giao việc cho nhân viên. Hệ thống sẽ:
    1. Tạo Task mới trên Lark Base (bảng quản lý công việc).
    2. Tự động liên kết (link) Task với hồ sơ nhân viên.
    3. Gửi tin nhắn Zalo thông báo cho nhân viên đó.

    ten_nhan_vien: Tên hoặc nickname của nhân viên được giao việc (VD: "Thành", "Tony", "Khôi").
    tieu_de_cong_viec: Tiêu đề ngắn gọn của công việc (VD: "Chạy ads Facebook tháng 4").
    chi_tiet: Mô tả chi tiết những việc cần làm.
    muc_uu_tien: Mức độ ưu tiên, chọn một trong: "Ưu tiên 1", "Ưu tiên 2", "Ưu tiên 3". Mặc định là "Ưu tiên 2".
    bo_phan: Bộ phận (Marketing, Media, Telesales, HR). Nếu để trống sẽ tự lấy từ hồ sơ.
    gui_zalo: Có gửi tin nhắn Zalo thông báo cho nhân viên không. Mặc định là True.
    """
    headers = _get_headers()
    if not headers:
        return ToolResponse(content="Lỗi: Không kết nối được Lark Base.")

    # Bước 1: Tìm nhân viên
    nv = _tim_nhan_vien_theo_ten(ten_nhan_vien)
    if not nv:
        return ToolResponse(content=f"KHÔNG TÌM THẤY nhân viên tên '{ten_nhan_vien}' trong hệ thống Lark Base. Vui lòng kiểm tra lại tên hoặc nickname.")

    # Bước 2: Tạo Task trên Lark Base
    task_fields = {
        "Task": tieu_de_cong_viec,
        "Người phụ trách": [nv["record_id"]],
        "Trạng thái": "Đang thực hiện",
        "Ưu tiên": muc_uu_tien if muc_uu_tien in ["Ưu tiên 1", "Ưu tiên 2", "Ưu tiên 3"] else "Ưu tiên 2",
        "Tiến độ": 0,
    }
    if chi_tiet:
        task_fields["Những việc cần làm"] = chi_tiet
    if bo_phan:
        task_fields["Bộ phận"] = bo_phan
    elif nv.get("bo_phan"):
        task_fields["Bộ phận"] = nv["bo_phan"]

    try:
        resp = requests.post(
            f"https://open.larksuite.com/open-apis/bitable/v1/apps/{LARK_APP_TOKEN}/tables/{LARK_TASK_TABLE_ID}/records",
            headers=headers,
            json={"fields": task_fields},
            timeout=10
        )
        data = resp.json()
        if data.get("code") != 0:
            return ToolResponse(content=f"Lỗi tạo Task trên Lark: {data.get('msg')}")
    except Exception as e:
        return ToolResponse(content=f"Lỗi kết nối khi tạo Task: {str(e)}")

    result_msg = f"ĐÃ TẠO TASK '{tieu_de_cong_viec}' cho {nv['ho_ten']} ({muc_uu_tien}) trên Lark Base."

    # Bước 3: Gửi tin nhắn Zalo thông báo
    if gui_zalo and nv.get("uid_zalo"):
        zalo_msg = (
            f"Chào {nv.get('nick_name') or nv['ho_ten']}, sếp Thanh vừa giao việc mới cho bạn:\n\n"
            f"Công việc: {tieu_de_cong_viec}\n"
            f"Mức ưu tiên: {muc_uu_tien}\n"
        )
        if chi_tiet:
            zalo_msg += f"Chi tiết:\n{chi_tiet}\n"
        zalo_msg += "\nBạn hãy cập nhật tiến độ thường xuyên nhé!"

        try:
            zalo_resp = requests.post(
                ZALO_NEXT_API,
                json={"to": nv["uid_zalo"], "text": zalo_msg},
                timeout=10
            )
            zalo_data = zalo_resp.json()
            if zalo_data.get("success"):
                result_msg += f" Đã gửi thông báo Zalo cho {nv['ho_ten']}."
            else:
                result_msg += f" Nhưng KHÔNG GỬI ĐƯỢC Zalo: {zalo_data.get('error', 'Lỗi không xác định')}."
        except Exception as e:
            result_msg += f" Nhưng KHÔNG GỬI ĐƯỢC Zalo: {str(e)}."
    elif gui_zalo and not nv.get("uid_zalo"):
        result_msg += f" Nhưng {nv['ho_ten']} chưa có Zalo ID trong hồ sơ nên không gửi được thông báo."

    return ToolResponse(content=result_msg)


def upload_file_to_lark(file_path: str) -> str:
    """Uploads a local file to Lark Base and returns the file_token."""
    import os
    headers = _get_headers()
    if not headers or not os.path.exists(file_path):
        return ""
    
    file_size = os.path.getsize(file_path)
    file_name = os.path.basename(file_path)
    
    url = "https://open.larksuite.com/open-apis/drive/v1/medias/upload_all"
    data = {
        "file_name": file_name,
        "parent_type": "bitable_file",
        "parent_node": LARK_APP_TOKEN,
        "size": str(file_size)
    }
    
    auth_header = {"Authorization": headers["Authorization"]}
    
    try:
        with open(file_path, "rb") as f:
            files = {"file": f}
            resp = requests.post(url, headers=auth_header, data=data, files=files, timeout=15)
        
        result = resp.json()
        if result.get("code") == 0:
            return result["data"]["file_token"]
    except Exception as e:
        print(f"Lỗi upload file: {e}")
    return ""


def cap_nhat_trang_thai_task(zalo_id_nguoi_bao_cao: str, tieu_de_task: str = "", trang_thai_moi: str = "Hoàn thành", tien_do: int = 100, ket_qua: str = "", ghi_chu: str = "", duong_dan_file: str = "") -> ToolResponse:
    """
    Công cụ để cập nhật trạng thái công việc (Task) trên Lark Base.
    Nhân viên nhắn Zalo báo cáo hoàn thành → AI dùng tool này để đổi trạng thái Task. Có thể đính kèm file nếu có.

    zalo_id_nguoi_bao_cao: Zalo ID của người đang báo cáo.
    tieu_de_task: Tên/tiêu đề của task muốn cập nhật (nếu trống sẽ tìm task mới nhất của người đó).
    trang_thai_moi: "Hoàn thành", "Đang thực hiện", "Cần trợ giúp", "Thất bại".
    tien_do: Phần trăm tiến độ (0-100).
    ket_qua: Mô tả kết quả công việc.
    ghi_chu: Ghi chú thêm.
    duong_dan_file: Đường dẫn (path) cục bộ của file để upload lên cột "Đính kèm (KQ)" trên Lark Base (nếu có).
    """
    headers = _get_headers()
    if not headers:
        return ToolResponse(content="Lỗi: Không kết nối được Lark Base.")

    try:
        # Bước 1: Tìm tất cả Tasks trên Lark Base
        resp = requests.get(
            f"https://open.larksuite.com/open-apis/bitable/v1/apps/{LARK_APP_TOKEN}/tables/{LARK_TASK_TABLE_ID}/records",
            headers=headers, params={"page_size": 500}, timeout=10
        )
        data = resp.json()
        if data.get("code") != 0:
            return ToolResponse(content=f"Lỗi đọc Tasks: {data.get('msg')}")

        # Bước 2: Tìm task phù hợp với người báo cáo
        # Đọc hồ sơ nhân viên để biết record_id trong bảng Hồ sơ
        nv_profile = doc_thong_tin_nhan_vien(zalo_id_nguoi_bao_cao)
        if not nv_profile or not nv_profile.get("_record_id"):
            return ToolResponse(content=f"Không tìm thấy nhân viên với Zalo ID '{zalo_id_nguoi_bao_cao}' trong hệ thống.")

        nv_record_id = nv_profile["_record_id"]
        nv_ten = nv_profile.get("ho_ten", "")

        # Lọc tasks thuộc về nhân viên này
        matching_tasks = []
        for item in data.get("data", {}).get("items", []):
            fields = item.get("fields", {})
            nguoi_pt = fields.get("Người phụ trách", [])

            # Kiểm tra link Người phụ trách có chứa record_id của nhân viên không
            is_owner = False
            if isinstance(nguoi_pt, list):
                for link in nguoi_pt:
                    if isinstance(link, dict):
                        rec_ids = link.get("record_ids", [])
                        if nv_record_id in rec_ids:
                            is_owner = True
                            break

            if is_owner:
                task_name = str(fields.get("Task", ""))
                task_status = str(fields.get("Trạng thái", ""))
                matching_tasks.append({
                    "record_id": item["record_id"],
                    "task": task_name,
                    "trang_thai": task_status,
                })

        if not matching_tasks:
            return ToolResponse(content=f"Không tìm thấy Task nào được giao cho {nv_ten}.")

        # Bước 3: Xác định task cần cập nhật
        target_task = None
        if tieu_de_task:
            # Tìm theo tên
            tieu_de_lower = tieu_de_task.lower()
            for t in matching_tasks:
                if tieu_de_lower in t["task"].lower():
                    target_task = t
                    break
        
        if not target_task:
            # Lấy task CHƯA hoàn thành đầu tiên (mới nhất)
            for t in matching_tasks:
                if t["trang_thai"] != "Hoàn thành":
                    target_task = t
                    break
        
        if not target_task:
            # Nếu tất cả đã hoàn thành, lấy cái cuối cùng
            target_task = matching_tasks[-1]

        # Bước 4: Cập nhật trạng thái
        valid_statuses = ["Hoàn thành", "Đang thực hiện", "Cần trợ giúp", "Thất bại"]
        if trang_thai_moi not in valid_statuses:
            trang_thai_moi = "Hoàn thành"

        update_fields = {"Trạng thái": trang_thai_moi}
        if tien_do is not None:
            update_fields["Tiến độ"] = min(max(tien_do / 100, 0), 1)  # Convert 0-100 to 0-1
        if ket_qua:
            update_fields["Kết quả"] = ket_qua
        if ghi_chu:
            update_fields["Ghi chú"] = ghi_chu

        # Xử lý upload file đính kèm nếu có
        file_msg = ""
        if duong_dan_file:
            file_token = upload_file_to_lark(duong_dan_file)
            if file_token:
                update_fields["Đính kèm (KQ)"] = [{"file_token": file_token}]
                file_msg = f" (Đã đính kèm file)"
            else:
                file_msg = f" (Lỗi: Không thể tải file đính kèm lên Lark)"

        resp = requests.put(
            f"https://open.larksuite.com/open-apis/bitable/v1/apps/{LARK_APP_TOKEN}/tables/{LARK_TASK_TABLE_ID}/records/{target_task['record_id']}",
            headers=headers,
            json={"fields": update_fields},
            timeout=10
        )
        result = resp.json()
        if result.get("code") != 0:
            return ToolResponse(content=f"Lỗi cập nhật Task: {result.get('msg')}")

        return ToolResponse(
            content=f"ĐÃ CẬP NHẬT TASK '{target_task['task']}' của {nv_ten}: Trạng thái → {trang_thai_moi}, Tiến độ → {tien_do}%.{file_msg}"
            + (f" Kết quả: {ket_qua}" if ket_qua else "")
        )

    except Exception as e:
        return ToolResponse(content=f"Lỗi hệ thống: {str(e)}")
