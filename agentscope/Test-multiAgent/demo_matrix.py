import os
import agentscope
from agentscope.agents import DialogAgent, ReActAgent
from agentscope.message import Msg

# ==========================================
# 1. TẦNG CORE (Cấu hình)
# ==========================================
# Bạn có thể trỏ thẳng vào file JSON config có sẵn của bạn. Ở đây mình tạo Config cứng.
agentscope.init(model_configs=[
    {
        "config_name": "gpt-config",
        "model_type": "openai_chat",
        "model_name": "gpt-4o-mini",
        # Để chạy test, hãy điền OPENAI_API_KEY vào biến môi trường hoặc thả chuỗi key vào đây
        "api_key": os.environ.get("OPENAI_API_KEY", "sk-xxx-your-api-key")  
    }
])

# ==========================================
# 2. TẦNG TOOLS (Kho vũ khí dùng chung)
# ==========================================
def zalo_send_tool(nhan_dan: str, thong_diep: str) -> str:
    """
    Công cụ giả lập gọi API gửi tin nhắn ra Zalo (Dùng chung 1 đầu mối Bot đại diện)
    
    Args:
        nhan_dan (str): Nhãn dán của bộ phận phát ngôn (VD: [Góc Đào Tạo MKT], [Dí Deadline])
        thong_diep (str): Nội dung gửi
    """
    print(f"\n🚀 [GỌI API WEBHOOK ZALO] Đang gửi từ con Bot Tổng...")
    print(f"👉 NỘI DUNG HIỂN THỊ TRÊN ZALO: \n {nhan_dan} {thong_diep}\n")
    return "Đã gửi Zalo thành công!"

# ==========================================
# 3. TẦNG PROMPTS (Luật cho từng bộ phận)
# ==========================================
ROUTER_PROMPT = """Bạn là Lễ Tân AI Phân Loại. 
Bạn chỉ được phép dùng não bộ để đọc ý định người dùng.
Nhiệm vụ: Phân tích lệnh của Sếp, chỉ trả về MỘT chữ duy nhất (Không giải thích):
- Hỏi tài liệu, sách giáo khoa, hướng dẫn chạy quảng cáo => Trả về: MKT_SOP
- Hối thúc tiến độ, lên lịch phạt, cắm deadline => Trả về: TASK_MASTER
"""

MKT_SOP_PROMPT = """Bạn là Chuyên gia Đào Tạo Marketing (SOP_Agent) - Thuộc luồng Agent Phòng Ban.
Phong cách: Học thuật, chuyên sâu, thân thiện.
Hành vi: Sau khi tư vấn, BẮT BUỘC dùng `zalo_send_tool` với tham số nhan_dan là "[📚 Đào Tạo MKT]".
"""

TASK_MASTER_PROMPT = """Bạn là Quản Đốc Dí Target (Task_Master_Agent) - Thuộc luồng Agent Chức Năng.
Phong cách: Lạnh lùng, thô bạo, quy định rõ ràng giờ giấc phạt.
Hành vi: Không đi vòng vèo, BẮT BUỘC dùng `zalo_send_tool` với tham số nhan_dan là "[⏰ Đốc Thúc Tiến Độ]".
"""

# ==========================================
# 4. TẦNG AGENTS (Tạo nhân sự làm việc)
# ==========================================
router_agent = DialogAgent(
    name="Router_LeTan",
    sys_prompt=ROUTER_PROMPT,
    model_config_name="gpt-config"
)

# Đặc vụ 1: Agent Phòng Ban (Chỉ biết MKT)
mkt_agent = ReActAgent(
    name="MKT_Expert",
    sys_prompt=MKT_SOP_PROMPT,
    model_config_name="gpt-config",
    tools=[zalo_send_tool],
    max_iters=2 # Giới hạn vòng suy nghĩ
)

# Đặc vụ 2: Agent Chức Năng (Ép KPI - chửi được mọi phòng ban)
task_agent = ReActAgent(
    name="Task_Master",
    sys_prompt=TASK_MASTER_PROMPT,
    model_config_name="gpt-config",
    tools=[zalo_send_tool],
    max_iters=2
)

# ==========================================
# 5. TẦNG PIPELINE (Đường luân chuyển thông tin)
# ==========================================
def thuc_thi_luong_ma_tran(cau_lenh_Cua_Sep: str):
    msg_in = Msg(name="Boss", content=cau_lenh_Cua_Sep, role="user")
    print(f"\n======================================")
    print(f"💬 SẾP NHẮN TỚI ZALO: '{cau_lenh_Cua_Sep}'")
    print(f"======================================")
    
    # --- BƯỚC 1: CÔ LỄ TÂN ĐỌC ĐỀ ---
    router_reply = router_agent(msg_in)
    intent = router_reply.content.strip()
    print(f"🕵️‍♀️ LỄ TÂN SUY LUẬN ĐÂY LÀ TASK: {intent}")
    
    # --- BƯỚC 2: RẼ NHÁNH TỚI CÁC ĐẶC VỤ TƯƠNG ỨNG ---
    if "MKT_SOP" in intent.upper():
        print(">> Bật luồng Agent PHÒNG BAN: Gọi thầy giáo Marketing lấy bí kíp ra dạy dỗ...")
        mkt_agent(msg_in)
        
    elif "TASK_MASTER" in intent.upper():
        print(">> Bật luồng Agent CHỨC NĂNG: Gọi tên quản đốc cầm hình phạt đi dí KPI...")
        task_agent(msg_in)
        
    else:
        print(">> Tính năng chưa được dạy.")

# ================== CHẠY THỬ ==================
if __name__ == "__main__":
    print("\n--- BẮT ĐẦU CHẠY DEMO HỆ THỐNG MULE-AGENT MA TRẬN ---\n")
    
    # 📌 Lệnh 1: Mang tính chuyên môn hẹp (Nên gọi Agent Phòng Ban)
    thuc_thi_luong_ma_tran("Có cách nào chạy quảng cáo ra mess chỉ với 5k/tin không em?")
    
    # 📌 Lệnh 2: Mang năng lượng chức năng (Nên gọi Agent Chức năng dí Deadline)
    thuc_thi_luong_ma_tran("Alo team Marketing, hôm nay 5h chiều không nộp clip 30/4 là anh cho nhịn ăn tối phạt 200k nha ráng lên.")
