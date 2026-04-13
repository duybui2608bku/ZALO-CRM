# -*- coding: utf-8 -*-
"""
Project Coordinator - Điều phối viên liên phòng ban.
Xử lý các yêu cầu cần phối hợp nhiều phòng ban cùng lúc.

Luồng:
  1. Nhận yêu cầu tổng hợp từ Master Agent
  2. Dùng cheap model phân tách thành sub-tasks theo phòng ban
  3. Gọi từng specialist agent xử lý phần của họ
  4. Tổng hợp kết quả thành báo cáo thống nhất
"""
import os
import json
from config.settings import PROMPTS_DIR
from config.models import get_cheap_model

# Prompt phân tách
DECOMPOSE_PROMPT = """Bạn là hệ thống phân tách công việc liên phòng ban.
Đọc yêu cầu tổng hợp và trả về JSON array, mỗi phần tử gồm:
{
    "department": "HR" hoặc "MKT" hoặc "MEDIA" hoặc "SALES" hoặc "ADMIN",
    "sub_task": "Mô tả ngắn gọn phần việc của phòng ban đó"
}

Ví dụ: Nếu yêu cầu "Tổ chức sự kiện 30/4" thì trả về:
[
    {"department": "MKT", "sub_task": "Thiết kế banner, kế hoạch quảng bá sự kiện 30/4"},
    {"department": "MEDIA", "sub_task": "Quay phim, dựng clip recap sự kiện 30/4"},
    {"department": "HR", "sub_task": "Tính lương OT cho nhân viên tham gia sự kiện 30/4"},
    {"department": "ADMIN", "sub_task": "Thuê địa điểm, chuẩn bị cơ sở vật chất cho sự kiện 30/4"}
]

CHỈ TRẢ VỀ JSON ARRAY, KHÔNG GIẢI THÍCH!"""


class ProjectCoordinator:
    """Điều phối viên - phối hợp nhiều Agent phòng ban cùng lúc."""
    
    def __init__(self, master, model=None):
        """
        Args:
            master: MasterAgent instance (để gọi specialist agents)
            model: Model dùng cho coordinator (mặc định cheap - tiết kiệm)
        """
        self.master = master
        self.cheap_model = get_cheap_model()
        
        # Load coordinator prompt
        prompt_path = os.path.join(PROMPTS_DIR, "coordinator_prompt.txt")
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                self.coordinator_prompt = f.read()
        except:
            self.coordinator_prompt = "Bạn là điều phối viên liên phòng ban."
    
    async def decompose_request(self, message: str) -> list[dict]:
        """Phân tách yêu cầu tổng hợp thành sub-tasks theo phòng ban.
        
        Sử dụng cheap model (nhanh, rẻ) vì đây là task phân loại đơn giản.
        """
        try:
            messages = [
                {"role": "system", "content": DECOMPOSE_PROMPT},
                {"role": "user", "content": message[:500]}
            ]
            result = await self.cheap_model(messages, tools=None)
            
            raw_text = ""
            if hasattr(result, 'content') and isinstance(result.content, list):
                for block in result.content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        raw_text += block.get("text", "")
            elif hasattr(result, 'text'):
                raw_text = result.text
            
            raw_text = raw_text.replace("```json", "").replace("```", "").strip()
            sub_tasks = json.loads(raw_text)
            
            if isinstance(sub_tasks, list):
                return sub_tasks
            return []
            
        except Exception as e:
            print(f"❌ Lỗi decompose: {e}")
            return []
    
    async def coordinate(self, user_id: str, message: str, context: str = "") -> str:
        """Luồng chính: Phân tách → Gọi từng Agent → Tổng hợp.
        
        Args:
            user_id: Zalo UID
            message: Yêu cầu tổng hợp
            context: Metadata bổ sung
            
        Returns:
            Báo cáo tổng hợp từ tất cả phòng ban
        """
        # Bước 1: Phân tách yêu cầu
        sub_tasks = await self.decompose_request(message)
        
        if not sub_tasks:
            # Nếu không phân tách được, để Master xử lý chung
            return "Dạ em chưa hiểu rõ cần phối hợp những phòng ban nào. Anh/Chị mô tả cụ thể hơn giúp em nhé! ✨"
        
        print(f"📋 [Coordinator] Phân tách thành {len(sub_tasks)} sub-tasks:")
        for st in sub_tasks:
            print(f"   → [{st.get('department', '?')}] {st.get('sub_task', '')}")
        
        # Bước 2: Gọi từng Agent chuyên môn
        results = {}
        dept_map = {
            "HR": "hr", "MKT": "mkt", "MEDIA": "media",
            "SALES": "sales", "ADMIN": "admin",
        }
        
        for sub_task in sub_tasks:
            dept_code = sub_task.get("department", "").upper()
            dept_key = dept_map.get(dept_code)
            task_desc = sub_task.get("sub_task", "")
            
            if dept_key:
                specialist = self.master._get_specialist(dept_key)
                if specialist:
                    try:
                        dept_response = await specialist.process(
                            user_id,
                            task_desc,
                            context
                        )
                        results[dept_code] = dept_response
                        print(f"   ✅ [{dept_code}] Đã xử lý xong")
                    except Exception as e:
                        results[dept_code] = f"⚠️ Phòng {dept_code} gặp lỗi: {e}"
                        print(f"   ❌ [{dept_code}] Lỗi: {e}")
        
        # Bước 3: Tổng hợp kết quả
        if not results:
            return "Dạ em không tìm thấy phòng ban nào phù hợp để xử lý yêu cầu này 🥺"
        
        report = "📊 BÁO CÁO PHỐI HỢP LIÊN PHÒNG BAN\n"
        report += "=" * 40 + "\n\n"
        
        for dept, response in results.items():
            dept_names = {
                "HR": "🧑‍💼 Phòng Nhân sự",
                "MKT": "📢 Phòng Marketing",
                "MEDIA": "🎬 Phòng Media",
                "SALES": "💰 Phòng Telesale",
                "ADMIN": "🏢 Phòng Hành chính",
            }
            report += f"{'─' * 30}\n"
            report += f"{dept_names.get(dept, dept)}\n"
            report += f"{'─' * 30}\n"
            report += f"{response}\n\n"
        
        report += "=" * 40 + "\n"
        report += "✨ Trên đây là tổng hợp từ các phòng ban. Anh/Chị cần em điều chỉnh phần nào không ạ?"
        
        return report
