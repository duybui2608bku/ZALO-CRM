# -*- coding: utf-8 -*-
"""
Master Agent - Bộ não trung tâm điều phối tất cả Agent phòng ban.

Luồng xử lý:
  1. Nhận tin nhắn từ Zalo (kèm group_id/user_id)
  2. Dùng SmartRouter (cheap model) để phân loại Intent
  3. Chuyển tới Agent chuyên môn phù hợp
  4. Tổng hợp kết quả và trả về
"""
import os
import json
from config.settings import PROMPTS_DIR, OPENAI_API_KEY
from config.models import get_cheap_model, get_smart_router
from agents.base_agent import BaseAgent


# ============================================================
# INTENT CLASSIFIER - Phân loại ý định bằng AI (cheap model)
# ============================================================
INTENT_CLASSIFIER_PROMPT = """Bạn là hệ thống phân loại tin nhắn nội bộ công ty.
Đọc tin nhắn và trả về ĐÚNG 1 chữ (không giải thích, không JSON, chỉ 1 từ):

- HR: Nếu hỏi về nghỉ phép, lương, chấm công, tuyển dụng, nội quy, hợp đồng, nhân sự
- MKT: Nếu hỏi về quảng cáo, content, chiến lược marketing, SEO, Facebook ads, Google ads
- MEDIA: Nếu hỏi về thiết kế, dựng phim, TikTok, chỉnh ảnh, video, banner, poster
- SALES: Nếu hỏi về doanh số, khách hàng, đơn hàng, telesale, chốt deal, CSKH
- ADMIN: Nếu hỏi về văn phòng phẩm, phòng họp, cơ sở vật chất, mua sắm, tài sản
- TASK: Nếu cần giao việc, theo dõi deadline, kiểm tra tiến độ, đốc thúc nhân viên
- COORDINATOR: Nếu liên quan NHIỀU phòng ban cùng lúc (sự kiện, chiến dịch lớn, dự án liên phòng)
- GENERAL: Nếu là chào hỏi, cảm ơn, tâm sự, hoặc câu hỏi chung

CHỈ TRẢ VỀ 1 TỪ VIẾT HOA!"""


class MasterAgent:
    """Bộ não trung tâm - Tiếp nhận mọi tin nhắn và phân phối tới Agent đúng."""
    
    def __init__(self):
        self.model = get_smart_router()
        self.cheap_model = get_cheap_model()
        
        # Load master prompt
        prompt_path = os.path.join(PROMPTS_DIR, "master_prompt.txt")
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                self.master_prompt = f.read()
        except:
            self.master_prompt = "Bạn là trợ lý AI tổng của CEO."
        
        # Lazy init cho các specialist agents (tránh import vòng)
        self._specialists = {}
        self._task_agent = None
        self._coordinator = None
        # BaseAgent cho trả lời trực tiếp (GENERAL)
        self._general_agent = BaseAgent(
            department="general",
            prompt_file="master_prompt.txt",
            model=self.model,
            shared_tools=[],
            private_tools=[],
            max_iters=10,
        )
    
    def _get_specialist(self, department: str):
        """Lazy load specialist agent theo phòng ban."""
        if department not in self._specialists:
            if department == "hr":
                from agents.specialists.hr_agent import HRAgent
                self._specialists["hr"] = HRAgent(model=self.model)
            elif department == "mkt":
                from agents.specialists.mkt_agent import MKTAgent
                self._specialists["mkt"] = MKTAgent(model=self.model)
            elif department == "media":
                from agents.specialists.media_agent import MediaAgent
                self._specialists["media"] = MediaAgent(model=self.model)
            elif department == "sales":
                from agents.specialists.sales_agent import SalesAgent
                self._specialists["sales"] = SalesAgent(model=self.model)
            elif department == "admin":
                from agents.specialists.admin_agent import AdminAgent
                self._specialists["admin"] = AdminAgent(model=self.model)
        
        return self._specialists.get(department)
    
    def _get_task_agent(self):
        """Lazy load Task/Deadline agent."""
        if self._task_agent is None:
            from agents.task_deadline_agent import TaskDeadlineAgent
            self._task_agent = TaskDeadlineAgent(model=self.model)
        return self._task_agent
    
    def _get_coordinator(self):
        """Lazy load Coordinator agent."""
        if self._coordinator is None:
            from agents.project_coordinator import ProjectCoordinator
            self._coordinator = ProjectCoordinator(
                master=self,
                model=self.model,
            )
        return self._coordinator
    
    async def classify_intent(self, message: str) -> str:
        """Phân loại ý định bằng cheap model (nhanh, rẻ).
        
        Returns: "HR", "MKT", "MEDIA", "SALES", "ADMIN", "TASK", "COORDINATOR", "GENERAL"
        """
        try:
            classify_messages = [
                {"role": "system", "content": INTENT_CLASSIFIER_PROMPT},
                {"role": "user", "content": message[:300]}
            ]
            result = await self.cheap_model(classify_messages, tools=None)
            
            # Trích xuất text từ response
            raw_text = ""
            if hasattr(result, 'content') and isinstance(result.content, list):
                for block in result.content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        raw_text += block.get("text", "")
            elif hasattr(result, 'text'):
                raw_text = result.text
            
            intent = raw_text.strip().upper()
            
            # Validate intent
            valid_intents = ["HR", "MKT", "MEDIA", "SALES", "ADMIN", "TASK", "COORDINATOR", "GENERAL"]
            if intent in valid_intents:
                return intent
            
            # Fuzzy match
            for vi in valid_intents:
                if vi in intent:
                    return vi
            
            return "GENERAL"
            
        except Exception as e:
            print(f"❌ Lỗi classify intent: {e}")
            return "GENERAL"
    
    async def process_message(
        self,
        user_id: str,
        message: str,
        group_id: str = "",
        context: str = "",
    ) -> dict:
        """Entry point chính - xử lý 1 tin nhắn.
        
        Args:
            user_id: Zalo UID người gửi
            message: Nội dung tin nhắn
            group_id: Zalo Group ID (nếu gửi từ nhóm)
            context: Metadata bổ sung (hồ sơ nhân viên...)
        
        Returns:
            dict: {
                "response": str,       # Nội dung phản hồi
                "intent": str,         # Intent đã phân loại
                "department": str,     # Phòng ban xử lý
                "user_id": str,
                "group_id": str,
                "image_paths": list,   # File đính kèm (nếu có)
            }
        """
        from config.settings import ZALO_GROUP_IDS
        
        # 1. Đảo ngược dict để map group_id -> department (VD: "5912384" -> "hr")
        group_to_dept = {str(v): k for k, v in ZALO_GROUP_IDS.items() if v}
        
        # 2. KIỂM TRA NHANH: Nếu tin nhắn đến từ một Group ID đã gán sẵn phòng ban
        if group_id and str(group_id) in group_to_dept:
            department = group_to_dept[str(group_id)]
            intent = department.upper()
            print(f"🎯 [MasterAgent] Tin nhắn từ Box {intent} -> Bỏ qua AI, gọi thẳng Trưởng phòng!")
            
            # Optional: Sếp vẫn có thể giao việc ở bất cứ group nào (có thể check keyword ở đây, 
            # nhưng theo yêu cầu của Sếp: cứ chung nhóm nào thì gọi Trưởng phòng đó!)
        else:
            # Nếu chat 1-1 hoặc vào nhóm rác -> Phân loại Intent bằng AI (cheap model - cực nhanh)
            intent = await self.classify_intent(message)
            print(f"🧠 [MasterAgent] Lễ Tân AI Phân Loại Intent: {intent} | User: {user_id} | Group: {group_id}")
            
            intent_to_dept = {
                "HR": "hr", "MKT": "mkt", "MEDIA": "media",
                "SALES": "sales", "ADMIN": "admin",
            }
            department = intent_to_dept.get(intent, "")
        
        # Thêm group_id context để Agent con biết gửi Zalo đúng nhóm
        enriched_context = context
        if group_id:
            enriched_context += f"\n[GROUP_ID: {group_id}]"
        
        # 3. Route tới Agent phù hợp
        response = ""
        
        if department in ["hr", "mkt", "media", "sales", "admin"]:
            specialist = self._get_specialist(department)
            if specialist:
                response = await specialist.process(user_id, message, enriched_context)
            else:
                response = f"Phòng {intent} đang được thiết lập. Vui lòng thử lại sau!"
        
        elif intent == "TASK":
            task_agent = self._get_task_agent()
            response = await task_agent.process(user_id, message, enriched_context)
        
        elif intent == "COORDINATOR":
            coordinator = self._get_coordinator()
            response = await coordinator.coordinate(user_id, message, enriched_context)
        
        else:  # GENERAL
            response = await self._general_agent.process(user_id, message, enriched_context)
        
        # BƯỚC 4: Post-processing (loại bỏ markdown, tách file path...)
        import re
        image_paths = re.findall(
            r'(/Users/thanhtoan/[a-zA-Z0-9_\-\s/\.\(\)]+?\.[a-zA-Z0-9]{2,5})',
            response
        )
        image_paths = list(dict.fromkeys(image_paths))
        
        for path in image_paths:
            response = response.replace(path, "[Đã đính kèm File]")
        
        response = response.replace("**", "")
        response = re.sub(r'(?m)^#{1,6}\s+', '', response)
        
        return {
            "response": response,
            "intent": intent,
            "department": department,
            "user_id": user_id,
            "group_id": group_id,
            "image_paths": image_paths,
        }
