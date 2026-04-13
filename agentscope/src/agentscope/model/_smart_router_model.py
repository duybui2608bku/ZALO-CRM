# -*- coding: utf-8 -*-
"""SmartRouter Model - Hybrid Rule-based + AI routing.

Kiến trúc thống nhất:
  Cơ chế 1: Rule-based keyword → tạo JSON → SmartRouter
  Cơ chế 2: GPT-4o-mini phân tích → tạo JSON → SmartRouter
  
  TẤT CẢ đều đi qua JSON chuẩn hoá → SmartRouter quyết định model/tool
  
  Các giá trị priority, confidence, route, use_tools... được cấu hình 
  MỀM trong CATEGORY_CONFIG → dễ dàng thay đổi theo yêu cầu người dùng
"""
import re
import time
import json
from typing import Any, AsyncGenerator
from collections import defaultdict

from ._model_base import ChatModelBase
from ._model_response import ChatResponse
from .._logging import logger


# ================================================================
# CẤU HÌNH MỀM: CATEGORY CONFIG
#
# Người dùng chỉnh sửa TẠI ĐÂY để thay đổi cách SmartRouter
# xử lý từng loại tin nhắn.
#
# - route:      "SIMPLE" | "COMPLEX"
# - priority:   "low" | "medium" | "high"  
# - confidence: 0.0 - 1.0 (Rule-based mặc định cao vì keyword chính xác)
# - use_tools:  true/false
# - target:     "fast" | "premium"
# ================================================================

CATEGORY_CONFIG = {
    # ── Công việc phức tạp, cần Tools ──
    "TIM_GUI_FILE": {
        "route": "COMPLEX",
        "priority": "high",
        "confidence": 0.95,
        "use_tools": True,
        "target": "premium",
    },
    "DOC_FILE": {
        "route": "COMPLEX",
        "priority": "high",
        "confidence": 0.95,
        "use_tools": True,
        "target": "premium",
    },
    "GIAO_VIEC": {
        "route": "COMPLEX",
        "priority": "high",
        "confidence": 0.95,
        "use_tools": True,
        "target": "premium",
    },
    "CAP_NHAT_TIEN_DO": {
        "route": "COMPLEX",
        "priority": "medium",
        "confidence": 0.90,
        "use_tools": True,
        "target": "premium",
    },
    "TRA_CUU_QUY_DINH": {
        "route": "COMPLEX",
        "priority": "high",
        "confidence": 0.95,
        "use_tools": True,
        "target": "premium",
    },
    "LUONG_THUONG": {
        "route": "COMPLEX",
        "priority": "high",
        "confidence": 0.90,
        "use_tools": True,
        "target": "premium",
    },
    "CHUP_MAN_HINH": {
        "route": "COMPLEX",
        "priority": "medium",
        "confidence": 0.95,
        "use_tools": True,
        "target": "premium",
    },
    "TIM_KIEM_WEB": {
        "route": "COMPLEX",
        "priority": "medium",
        "confidence": 0.90,
        "use_tools": True,
        "target": "premium",
    },
    "HOP_DONG": {
        "route": "COMPLEX",
        "priority": "high",
        "confidence": 0.90,
        "use_tools": True,
        "target": "premium",
    },
    "XIN_NGHI": {
        "route": "COMPLEX",
        "priority": "medium",
        "confidence": 0.75,
        "use_tools": True,
        "target": "premium",
    },
    "CHINH_SACH_CHUNG": {
        "route": "COMPLEX",
        "priority": "medium",
        "confidence": 0.70,
        "use_tools": True,
        "target": "premium",
    },

    # ── Tin nhắn đơn giản, không cần Tools ──
    "CHAO_HOI": {
        "route": "SIMPLE",
        "priority": "low",
        "confidence": 0.90,
        "use_tools": False,
        "target": "fast",
    },
    "CAM_ON": {
        "route": "SIMPLE",
        "priority": "low",
        "confidence": 0.90,
        "use_tools": False,
        "target": "fast",
    },
    "TAM_SU": {
        "route": "SIMPLE",
        "priority": "medium",
        "confidence": 0.80,
        "use_tools": False,
        "target": "fast",
    },
    "HOI_CHUNG": {
        "route": "COMPLEX",
        "priority": "medium",
        "confidence": 0.70,
        "use_tools": False,
        "target": "premium",
    },

    # ── Fallback mặc định cho category không xác định ──
    "_DEFAULT": {
        "route": "COMPLEX",
        "priority": "medium",
        "confidence": 0.50,
        "use_tools": True,
        "target": "premium",
    },
}


# ================================================================
# KEYWORD → CATEGORY MAPPING (Chỉ map keyword → category)
# Mọi giá trị routing lấy từ CATEGORY_CONFIG ở trên
# ================================================================

KEYWORD_RULES = [
    # Tìm / Gửi file
    {
        "keywords": ["tìm file", "gửi file", "lấy file", "tìm tài liệu",
                     "gửi tài liệu", "send file", "lấy tài liệu", "kiếm file"],
        "category": "TIM_GUI_FILE",
    },
    # Đọc file
    {
        "keywords": ["đọc file", "đọc nội dung", "tóm tắt file", "xem file",
                     "mở file"],
        "category": "DOC_FILE",
    },
    # Giao việc
    {
        "keywords": ["giao việc", "giao cho", "giao task", "tạo task",
                     "phân công", "giao nhiệm vụ"],
        "category": "GIAO_VIEC",
    },
    # Cập nhật tiến độ
    {
        "keywords": ["làm xong", "hoàn thành", "xong rồi", "đã xong",
                     "cập nhật tiến độ", "báo cáo tiến độ"],
        "category": "CAP_NHAT_TIEN_DO",
    },
    # Nội quy / Quy định / Phạt
    {
        "keywords": ["quy định", "nội quy", "mức phạt", "bị phạt",
                     "phạt bao nhiêu", "quy chế"],
        "category": "TRA_CUU_QUY_DINH",
    },
    # Lương thưởng
    {
        "keywords": ["lương", "thưởng", "bảng lương", "tăng lương"],
        "category": "LUONG_THUONG",
    },
    # Chụp màn hình
    {
        "keywords": ["chụp màn hình", "screenshot", "chụp web"],
        "category": "CHUP_MAN_HINH",
    },
    # Tìm kiếm web
    {
        "keywords": ["tìm trên mạng", "search google", "google giúp",
                     "tra trên mạng"],
        "category": "TIM_KIEM_WEB",
    },
    # Hợp đồng / Cam kết
    {
        "keywords": ["hợp đồng", "cam kết", "giấy tờ"],
        "category": "HOP_DONG",
    },
    # Xin nghỉ
    {
        "keywords": ["xin nghỉ", "nghỉ phép", "xin off", "ngày nghỉ"],
        "category": "XIN_NGHI",
    },
    # Chính sách chung
    {
        "keywords": ["chế độ", "quyền lợi", "chính sách"],
        "category": "CHINH_SACH_CHUNG",
    },
]


# ================================================================
# TIN NHẮN RÁC
# ================================================================

GARBAGE_PATTERNS = [
    r'^\.+$',
    r'^[a-zA-Z]{1,3}$',
    r'^[\?\!\.\,\;\:]+$',
    r'^\s*$',
]


# ================================================================
# HELPER FUNCTIONS
# ================================================================

def _extract_real_text(user_text: str) -> str:
    return re.sub(r'\[HỆ THỐNG.*?\]', '', user_text, flags=re.DOTALL).strip()

def _is_garbage(text: str) -> bool:
    for pattern in GARBAGE_PATTERNS:
        if re.match(pattern, text, re.IGNORECASE):
            return True
    return False

def _match_keyword(text: str) -> str | None:
    """Khớp keyword → trả về category name. None nếu không khớp."""
    text_lower = text.lower()
    for rule in KEYWORD_RULES:
        for kw in rule["keywords"]:
            if kw in text_lower:
                return rule["category"]
    return None

def _build_json(source: str, category: str, user_text: str = "",
                summary: str = "") -> dict:
    """Tạo JSON chuẩn hoá từ category + CATEGORY_CONFIG + ý định người dùng.
    
    Giá trị mặc định lấy từ CATEGORY_CONFIG, sau đó override
    bởi ngữ cảnh thực tế trong tin nhắn (gấp, từ từ, tức giận...).
    """
    config = CATEGORY_CONFIG.get(category, CATEGORY_CONFIG["_DEFAULT"])
    
    # Bắt đầu từ giá trị mặc định trong config
    priority = config["priority"]
    confidence = float(config["confidence"])
    emotion = "bình thường"
    
    # ── Phát hiện ý định người dùng từ tin nhắn thực tế ──
    text_lower = user_text.lower() if user_text else ""
    
    # Phát hiện MỨC ĐỘ GẤP → Nâng priority
    urgent_words = ["gấp", "khẩn cấp", "ngay", "liền", "nhanh", "asap",
                    "ngay lập tức", "cấp bách", "gấp gấp", "nhanh giúp",
                    "giúp em gấp", "cần gấp"]
    if any(w in text_lower for w in urgent_words):
        priority = "high"
    
    # Phát hiện KHÔNG GẤP → Hạ priority  
    relaxed_words = ["khi nào rảnh", "không gấp", "từ từ", "thong thả",
                     "khi nào cũng được", "lúc nào tiện", "rảnh thì",
                     "không cần gấp", "từ từ cũng được"]
    if any(w in text_lower for w in relaxed_words):
        priority = "low"
    
    # Phát hiện CẢM XÚC từ tin nhắn
    angry_words = ["tức", "bực", "giận", "điên", "chán", "ghét",
                   "khó chịu", "phiền", "sao lại", "tại sao lại"]
    sad_words = ["buồn", "mệt", "chán nản", "stress", "áp lực",
                 "kiệt sức", "nản", "thất vọng"]
    happy_words = ["vui", "tuyệt", "hay quá", "giỏi", "xuất sắc",
                   "cảm ơn nhiều", "yêu", "thích", "❤️", "😍", "🥰"]
    
    if any(w in text_lower for w in angry_words) or text_lower.count("!") >= 3:
        emotion = "tức giận"
    elif any(w in text_lower for w in sad_words):
        emotion = "buồn"
    elif any(w in text_lower for w in happy_words):
        emotion = "vui"
    
    # Dấu chấm than nhiều → user dứt khoát → tăng confidence
    if text_lower.count("!") >= 2:
        confidence = min(1.0, confidence + 0.05)
    
    # Từ khẳng định mạnh → user rất rõ ràng → tăng confidence
    certain_words = ["chắc chắn", "đúng rồi", "chính xác", "cần ngay",
                     "phải", "bắt buộc", "nhất định"]
    if any(w in text_lower for w in certain_words):
        confidence = min(1.0, confidence + 0.10)
    
    # Từ nghi ngờ / mơ hồ → user chưa chắc → hạ confidence
    doubt_words = ["hay là", "hoặc", "không biết", "hay sao", "nhỉ",
                   "chắc là", "hình như", "có lẽ", "hay không", "không chắc",
                   "thử xem", "chắc không", "đúng không"]
    if any(w in text_lower for w in doubt_words):
        confidence = max(0.3, confidence - 0.20)
    
    # Câu hỏi ngắn (<15 ký tự) + có dấu "?" → thiếu thông tin → hạ nhẹ
    if len(text_lower) < 15 and "?" in text_lower:
        confidence = max(0.3, confidence - 0.10)
    
    return {
        "source": source,
        "route": config["route"],
        "category": category,
        "priority": priority,
        "confidence": confidence,
        "emotion": emotion,
        "use_tools": config["use_tools"],
        "target": config["target"],
        "summary": summary,
    }


# ================================================================
# CHỐNG SPAM
# ================================================================

class RateLimiter:
    def __init__(self, max_requests: int = 15, window_seconds: int = 600):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, list[float]] = defaultdict(list)

    def is_rate_limited(self, user_id: str) -> bool:
        now = time.time()
        self._requests[user_id] = [
            t for t in self._requests[user_id]
            if now - t < self.window_seconds
        ]
        if len(self._requests[user_id]) >= self.max_requests:
            return True
        self._requests[user_id].append(now)
        return False


# ================================================================
# CƠ CHẾ 2: AI PHÂN TÍCH → JSON → SmartRouter
# ================================================================

ANALYZER_PROMPT = """Bạn là hệ thống phân loại tin nhắn nhân viên công ty.
Đọc tin nhắn và trả về ĐÚNG JSON (không markdown, không giải thích):
{
    "route": "SIMPLE" hoặc "COMPLEX",
    "category": "TAM_SU" | "CHAO_HOI" | "CAM_ON" | "HOI_CHUNG" | "YEU_CAU_KHAC",
    "priority": "low" | "medium" | "high",
    "confidence": 0.0 đến 1.0,
    "emotion": "bình thường" | "vui" | "buồn" | "tức giận",
    "use_tools": true hoặc false,
    "target": "fast" hoặc "premium",
    "summary": "Tóm tắt 1 câu ngắn"
}

Quy tắc phân loại:
- SIMPLE + use_tools=false + target=fast: Chào hỏi, cảm ơn, tạm biệt, tâm sự, ok/vâng/ừ, chuyện phiếm
- COMPLEX + use_tools=true + target=premium: Cần công cụ (tìm file, giao việc, tra cứu nội quy, chụp web...)
- COMPLEX + use_tools=false + target=premium: Câu hỏi phức tạp cần suy nghĩ sâu, không cần công cụ

Quy tắc priority:
- low: Chào hỏi, cảm ơn, tạm biệt, tán gẫu
- medium: Hỏi thông tin chung, tâm sự, yêu cầu không gấp
- high: Giao việc, tìm file, tra cứu nội quy, cập nhật tiến độ, yêu cầu cấp bách

Quy tắc confidence (0.0 - 1.0):
- 0.9 - 1.0: Rất chắc chắn (VD: "tìm file cam kết" rõ ràng là tìm file)
- 0.6 - 0.8: Khá chắc nhưng tin nhắn có thể hiểu nhiều cách
- 0.0 - 0.5: Không chắc chắn, tin nhắn mơ hồ hoặc quá ngắn

CHỈ TRẢ VỀ JSON!"""


# ================================================================
# SMART ROUTER MODEL
# ================================================================

class SmartRouterModel(ChatModelBase):
    """SmartRouter: TẤT CẢ đều tạo JSON → Router quyết định.

    Luồng thống nhất:
    1. Chống spam → Lọc rác
    2. Cơ chế 1: Rule-based keyword → tạo JSON (từ CATEGORY_CONFIG) → Router
    3. Cơ chế 2: AI phân tích        → tạo JSON                    → Router
    4. Router đọc JSON → chọn model + tool
    """

    def __init__(
        self,
        fast_model: ChatModelBase,
        premium_model: ChatModelBase,
        rate_limit_max: int = 15,
        rate_limit_window: int = 600,
        verbose: bool = False,
    ):
        super().__init__(
            model_name=f"smart-router({fast_model.model_name}+{premium_model.model_name})",
            stream=premium_model.stream,
        )
        self.fast_model = fast_model
        self.premium_model = premium_model
        self.rate_limiter = RateLimiter(rate_limit_max, rate_limit_window)
        self.verbose = verbose

    def _extract_user_text(self, messages: list[dict]) -> str:
        for msg in reversed(messages):
            if msg.get("role") == "user":
                content = msg.get("content", "")
                if isinstance(content, list):
                    texts = [b.get("text", "") for b in content
                             if isinstance(b, dict) and b.get("type") == "text"]
                    return " ".join(texts)
                return str(content)
        return ""

    def _extract_user_id(self, messages: list[dict]) -> str:
        for msg in reversed(messages):
            if msg.get("role") == "user":
                return msg.get("name", "unknown")
        return "unknown"

    def _log(self, tag: str, msg: str):
        if self.verbose:
            print(f"🧠 [SmartRouter/{tag}] {msg}")

    def _select_model(self, target: str):
        if target == "fast":
            return self.fast_model
        return self.premium_model

    # ==========================================================
    # TRUNG TÂM ĐIỀU PHỐI: Đọc JSON → Chọn model + tool
    # ==========================================================
    async def _route_by_json(
        self,
        routing_json: dict,
        messages: list[dict],
        tools: list[dict] | None,
        **kwargs: Any,
    ) -> ChatResponse | AsyncGenerator[ChatResponse, None]:

        route = routing_json.get("route", "COMPLEX")
        category = routing_json.get("category", "")
        priority = routing_json.get("priority", "medium")
        confidence = routing_json.get("confidence", 0.5)
        emotion = routing_json.get("emotion", "bình thường")
        use_tools = routing_json.get("use_tools", True)
        target = routing_json.get("target", "premium")
        source = routing_json.get("source", "?")
        summary = routing_json.get("summary", "")

        self._log("ROUTER",
                  f"📋 JSON [{source}] "
                  f"route={route}, category={category}, "
                  f"priority={priority}, confidence={confidence}, "
                  f"emotion={emotion}, use_tools={use_tools}, target={target}")

        # Nếu confidence quá thấp → an toàn fallback premium + Tools
        if confidence < 0.5:
            self._log("ROUTER",
                      f"⚠️ Confidence thấp ({confidence}) → fallback premium + Tools")
            return await self.premium_model(messages, tools=tools, **kwargs)

        # Chọn model theo target trong JSON
        selected_model = self._select_model(target)
        selected_tools = tools if use_tools else None

        self._log("ROUTER",
                  f"→ {target}_model"
                  f"{'  + Tools' if selected_tools else ''}"
                  f" [priority={priority}, confidence={confidence}]")

        return await selected_model(messages, tools=selected_tools, **kwargs)

    # ==========================================================
    # ENTRY POINT
    # ==========================================================
    async def __call__(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        **kwargs: Any,
    ) -> ChatResponse | AsyncGenerator[ChatResponse, None]:

        user_text = self._extract_user_text(messages)
        user_id = self._extract_user_id(messages)
        clean_text = _extract_real_text(user_text)

        # ========== CHỐNG SPAM ==========
        if self.rate_limiter.is_rate_limited(user_id):
            self._log("SPAM", f"User {user_id} bị giới hạn!")
            from ..message import TextBlock
            return ChatResponse(
                content=[TextBlock(
                    type="text",
                    text="Dạ Anh/Chị ơi, em vừa hỗ trợ liên tục nhiều quá rồi 😅 "
                         "Anh/Chị cho em nghỉ xíu, khoảng 10 phút nữa em sẵn sàng nha! ✨"
                )],
                usage=None,
            )

        # ========== LỌC TIN RÁC ==========
        if _is_garbage(clean_text):
            self._log("GARBAGE", f"Bỏ qua: '{clean_text[:30]}'")
            from ..message import TextBlock
            return ChatResponse(
                content=[TextBlock(type="text", text="")],
                usage=None,
            )

        # ========== CƠ CHẾ 1: RULE-BASED → JSON → ROUTER ==========
        matched_category = _match_keyword(clean_text)

        if matched_category is not None:
            routing_json = _build_json(
                source="RULE",
                category=matched_category,
                user_text=clean_text,
                summary=f"Keyword khớp → {matched_category}",
            )
            self._log("RULE",
                      f"✅ Keyword khớp [{matched_category}] → JSON → Router")
            return await self._route_by_json(routing_json, messages, tools, **kwargs)

        # ========== CƠ CHẾ 2: AI PHÂN TÍCH → JSON → ROUTER ==========
        self._log("AI", f"❓ Không khớp keyword → GPT-4o-mini phân tích...")

        try:
            classify_messages = [
                {"role": "system", "content": ANALYZER_PROMPT},
                {"role": "user", "content": clean_text[:300]}
            ]
            classify_result = await self.fast_model(classify_messages, tools=None)

            raw_text = ""
            if hasattr(classify_result, 'content') and isinstance(classify_result.content, list):
                for block in classify_result.content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        raw_text += block.get("text", "")
            elif hasattr(classify_result, 'text'):
                raw_text = classify_result.text

            raw_text = raw_text.replace("```json", "").replace("```", "").strip()

            try:
                routing_json = json.loads(raw_text)
                routing_json["source"] = "AI"
            except json.JSONDecodeError:
                routing_json = _build_json(
                    source="AI_FALLBACK",
                    category="_DEFAULT",
                    user_text=clean_text,
                    summary=clean_text[:50],
                )
                routing_json["confidence"] = 0.3

            return await self._route_by_json(routing_json, messages, tools, **kwargs)

        except Exception as e:
            self._log("ERROR", f"Lỗi phân loại, fallback premium: {e}")
            return await self.premium_model(messages, tools=tools, **kwargs)
