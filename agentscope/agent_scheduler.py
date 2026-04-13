import os
import time
import requests
import schedule
import json
import asyncio
from datetime import datetime

from tool.database_tool import _get_headers, LARK_APP_TOKEN, LARK_TASK_TABLE_ID, LARK_TABLE_ID, ZALO_NEXT_API
import openai
from openai import AsyncOpenAI

openai_api_key = os.environ.get("OPENAI_API_KEY", "your-openai-api-key")
client = AsyncOpenAI(api_key=openai_api_key)

MEMORY_FILE = os.path.join(os.path.dirname(__file__), "database", "task_memory.json")

def load_memory():
    if not os.path.exists(MEMORY_FILE):
        return {}
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_memory(data):
    os.makedirs(os.path.dirname(MEMORY_FILE), exist_ok=True)
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

async def generate_ai_message(prompt: str, is_new_employee: bool = False, push_count: int = 1) -> str:
    """Tạo thông điệp AI tùy biến theo Persona và Lịch sử nhắc nhở"""
    # Xây dựng System Prompt linh hoạt
    system_tone = "Bạn là người quản lý trực tiếp (xưng 'anh', gọi 'em'). "
    
    if is_new_employee:
        system_tone += "Giọng điệu: Dẫn dắt, tận tâm, thân thiện, hỏi han cặn kẽ vì nhân sự mới cần được hỗ trợ quy trình."
    else:
        system_tone += "Giọng điệu: Trực diện, chuyên nghiệp, bám sát mục tiêu và kết quả vì lượng công việc lớn."
        
    if push_count > 1:
        system_tone += f" Cảnh báo: Đây là lần thứ {push_count} nhắc nhở việc này. Cần thể hiện sự nghiêm túc, yêu cầu báo cáo kết quả gấp để giải quyết dứt điểm rủi ro."
    else:
        system_tone += " Đây là lần nhắc đầu tiên, mang tính đồng hành và tháo gỡ khó khăn."

    try:
        response = await client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_tone},
                {"role": "user", "content": prompt}
            ],
            max_tokens=300,
            temperature=0.7
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Lỗi gọi AI: {e}")
        return "Anh thấy công việc đang có chút rủi ro về tiến độ. Em kiểm tra và cập nhật lại sớm giúp anh nhé!"

def get_all_employees():
    headers = _get_headers()
    if not headers: return {}
    resp = requests.get(
        f"https://open.larksuite.com/open-apis/bitable/v1/apps/{LARK_APP_TOKEN}/tables/{LARK_TABLE_ID}/records",
        headers=headers, params={"page_size": 500}, timeout=10
    )
    data = resp.json()
    if data.get("code") != 0: return {}
    
    employees = {}
    for item in data.get("data", {}).get("items", []):
        fields = item.get("fields", {})
        ghi_chu = str(fields.get("ghi_chu", "")).lower()
        chuc_vu = str(fields.get("chuc_vu", "")).lower()
        
        # Nhận diện nhân sự mới hoặc thử việc
        is_new = "thử việc" in ghi_chu or "thử việc" in chuc_vu or "mới" in ghi_chu
        
        employees[item["record_id"]] = {
            "ho_ten": fields.get("ho_ten", "Nhân viên"),
            "uid_zalo": str(fields.get("uid_zalo", "")).strip(),
            "nick_name": fields.get("nick_name", fields.get("ho_ten", "Bạn")),
            "is_new": is_new,
            "chuc_vu": fields.get("chuc_vu", "Nhân viên")
        }
    return employees

def get_all_tasks():
    headers = _get_headers()
    if not headers: return []
    resp = requests.get(
        f"https://open.larksuite.com/open-apis/bitable/v1/apps/{LARK_APP_TOKEN}/tables/{LARK_TASK_TABLE_ID}/records",
        headers=headers, params={"page_size": 500}, timeout=10
    )
    data = resp.json()
    if data.get("code") != 0: return []
    return data.get("data", {}).get("items", [])

def send_zalo_message(uid_zalo, text):
    if not uid_zalo: return False
    try:
        resp = requests.post(ZALO_NEXT_API, json={"to": uid_zalo, "text": text}, timeout=10)
        return resp.json().get("success", False)
    except:
        return False

# ================================
# TÍNH NĂNG 1: QUÉT SỰ KIỆN LIÊN TỤC (THÔNG MINH)
# ================================
async def job_smart_task_monitor():
    """Kiểm tra thay đổi trạng thái và sự trì trệ của Task mỗi 15 phút"""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Đang quét Smart Task Monitor...")
    employees = get_all_employees()
    tasks = get_all_tasks()
    memory = load_memory()
    
    now_ts = time.time()
    memory_updated = False
    
    for item in tasks:
        task_id = item["record_id"]
        fields = item.get("fields", {})
        trang_thai = fields.get("Trạng thái", "")
        if trang_thai == "Hoàn thành":
            # Dọn dẹp mem nếu đã xong
            if task_id in memory:
                del memory[task_id]
                memory_updated = True
            continue
            
        ten_task = fields.get("Task", "Không tên")
        uu_tien = fields.get("Ưu tiên", "Ưu tiên 2")
        tien_do = fields.get("Tiến độ", 0)
        try:
            tien_do = float(tien_do)
        except:
            tien_do = 0.0
            
        task_mem = memory.get(task_id, {
            "old_trang_thai": trang_thai,
            "old_tien_do": tien_do,
            "last_pushed_time": 0,
            "push_count": 0,
            "first_seen_time": now_ts
        })
        
        # Lấy ngày bắt đầu (ms -> s)
        ngay_bat_dau_ms = fields.get("Ngày bắt đầu")
        if ngay_bat_dau_ms:
            ngay_bat_dau_ts = ngay_bat_dau_ms / 1000.0
        else:
            ngay_bat_dau_ts = task_mem.get("first_seen_time", now_ts)
            
        nguoi_pt_list = fields.get("Người phụ trách", [])
        if not nguoi_pt_list: continue
        
        # Tìm nhân viên phụ trách đầu tiên
        emp_id = None
        if isinstance(nguoi_pt_list, list) and isinstance(nguoi_pt_list[0], dict):
            rec_ids = nguoi_pt_list[0].get("record_ids", [])
            if rec_ids:
                emp_id = rec_ids[0]
                
        emp_info = employees.get(emp_id)
        if not emp_info or not emp_info.get("uid_zalo"):
            continue
        
        trigger_push = False
        push_reason = ""
        
        # 1. PHÁT HIỆN SỰ CỐ TỨC THỜI (Hỏi ngay khi chuyển trạng thái Cần trợ giúp)
        if trang_thai == "Cần trợ giúp" and task_mem["old_trang_thai"] != "Cần trợ giúp":
            trigger_push = True
            push_reason = f"Em vừa đổi trạng thái công việc '{ten_task}' sang 'Cần trợ giúp'. Em đang rớt nhịp ở khâu nào? Cần sếp đưa thêm nguồn lực hay duyệt chi phí không, nói anh gỡ rối ngay nhé!"
            
        # 2. PHÁT HIỆN SỰ TRÌ TRỆ (Adaptive Check)
        elif trang_thai != "Cần trợ giúp":
            hours_since_start = (now_ts - ngay_bat_dau_ts) / 3600.0
            hours_since_last_push = (now_ts - task_mem["last_pushed_time"]) / 3600.0 if task_mem["last_pushed_time"] else 999.0
            
            # Thời gian chịu đựng (Leeway) dựa theo mức độ ưu tiên
            leeway = 24 # Dành cho Ưu Tiên 2, 3
            if uu_tien == "Ưu tiên 1":
                leeway = 12 # Gắt gao hơn đối với việc quan trọng
                
            # Phát hiện dậm chân tại chỗ (tiến độ không đổi hoặc rất thấp)
            is_stuck = (tien_do == task_mem.get("old_tien_do", 0)) or (tien_do < 0.1)
            
            # Nếu trôi qua giới hạn thời gian leeway VÀ kẹt tiến độ VÀ chưa bị push trong 24h qua
            if is_stuck and (hours_since_start > leeway) and (hours_since_last_push > 24.0):
                trigger_push = True
                push_reason = f"Công việc '{ten_task}' (Độ ưu tiên: {uu_tien}) đã trôi qua được {int(hours_since_start)} giờ từ lúc bắt đầu nhưng tiến độ hiện tại vẫn dậm chân ở {tien_do*100}%. Em review lại xem kẹt ở luồng nào báo anh."
                
        # THỰC THI PUSH BẰNG AI
        if trigger_push:
            task_mem["push_count"] += 1
            
            prompt = (
                f"Hãy viết một tin nhắn nhắc việc Zalo cho {emp_info['nick_name']} (Chức vụ: {emp_info['chuc_vu']}).\n"
                f"Bối cảnh: {push_reason}\n"
                f"Yêu cầu: Không dùng ngôn ngữ robot. Ngắn gọn, súc tích, thúc đẩy hành động."
            )
            
            # Đẩy vào AI tạo câu tự nhiên
            ai_msg = await generate_ai_message(prompt, is_new_employee=emp_info["is_new"], push_count=task_mem["push_count"])
            
            # Gửi Zalo
            send_zalo_message(emp_info["uid_zalo"], ai_msg)
            print(f"--> [SMART PUSH] Đã gửi thông báo cho {emp_info['ho_ten']} về Task '{ten_task}'.")
            
            task_mem["last_pushed_time"] = now_ts
            
        # Lưu trữ trạng thái mới cho vòng lặp sau
        task_mem["old_trang_thai"] = trang_thai
        task_mem["old_tien_do"] = tien_do
        memory[task_id] = task_mem
        memory_updated = True

    if memory_updated:
        save_memory(memory)


# ================================
# TÍNH NĂNG 2: BÁO CÁO CÔNG VIỆC MỖI SÁNG
# ================================
async def job_daily_morning_list():
    """Gửi danh sách việc cần làm vào buổi sáng (8:00)"""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Đang chạy job: Gửi danh sách việc cần làm (Sáng)...")
    employees = get_all_employees()
    tasks = get_all_tasks()
    
    user_tasks = {uid: [] for uid in employees.keys()}
    for item in tasks:
        fields = item.get("fields", {})
        if fields.get("Trạng thái", "") == "Hoàn thành": continue
        nguoi_pt_list = fields.get("Người phụ trách", [])
        if not nguoi_pt_list: continue
        
        task_info = {
            "ten_task": fields.get("Task", "Không tên"),
            "uu_tien": fields.get("Ưu tiên", "Ưu tiên 2")
        }
        
        if isinstance(nguoi_pt_list, list):
            for link in nguoi_pt_list:
                if isinstance(link, dict):
                    rec_ids = link.get("record_ids", [])
                    for rid in rec_ids:
                        if rid in user_tasks:
                            user_tasks[rid].append(task_info)
    
    for emp_id, pending_tasks in user_tasks.items():
        emp_info = employees.get(emp_id)
        if not emp_info or not emp_info.get("uid_zalo") or len(pending_tasks) == 0:
            continue
            
        prompt = (
            f"Báo cáo sáng: Viết 1 lời chào buổi sáng tự nhiên gửi đến {emp_info['nick_name']}. "
            f"Họ đang có {len(pending_tasks)} công việc đang chờ. Kêu gọi họ cố gắng hoàn thành.\n"
        )
        task_list_str = "\n".join([f"- {t['ten_task']} ({t['uu_tien']})" for t in pending_tasks[:3]])
        prompt += f"Trích dẫn 3 việc ưu tiên:\n{task_list_str}"
        
        ai_msg = await generate_ai_message(prompt, is_new_employee=emp_info["is_new"], push_count=1)
        send_zalo_message(emp_info["uid_zalo"], ai_msg)
        print(f"--> [MORNING LIST] Đã gửi báo cáo sáng cho {emp_info['ho_ten']}")


def run_async_job(job_func):
    asyncio.run(job_func())

def start_scheduler():
    # 1. Báo cáo buổi sáng (Cố định 08:00)
    schedule.every().day.at("08:00").do(run_async_job, job_daily_morning_list)
    
    # 2. Smart Monitor: Thay vì 15:00, giờ sẽ Lặp lại quét mỗi 15 phút!
    schedule.every(15).minutes.do(run_async_job, job_smart_task_monitor)
    
    print("\n" + "="*50)
    print("🚀 HỆ THỐNG SMART AI SCHEDULER (V2) ĐÃ KHỞI ĐỘNG CÙNG LÝ VỚI LARK BASE")
    print("="*50)
    print("📡 Sự kiện đang chạy ngầm:")
    print(" ⏰ 08:00 hằng ngày: Tổng hợp Task Pending dọn dẹp buổi sáng.")
    print(" 🔎 Mỗi 15 phút: Rà soát Real-time sự cố (Trạng thái kẹt, Tiến độ chậm, Chống Spam).")
    print("Nhấn Ctrl+C để thoát...\n")
    
    # Chạy lần đầu ngay lập tức để lấy cache data (khởi tạo memory)
    run_async_job(job_smart_task_monitor)
    
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    start_scheduler()
