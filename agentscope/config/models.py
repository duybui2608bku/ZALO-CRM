# -*- coding: utf-8 -*-
"""
Models - Cấu hình Multi-Model cho SmartRouter
Phân loại model theo:
  - cheap_model (gpt-4o-mini): Nhanh, rẻ → Tạo task, xử lý tài liệu, phân loại
  - strong_model (gpt-4o):     Mạnh, đắt → Trò chuyện tự nhiên, xử lý phức tạp
  - analyzer_model:             Dùng cho SmartRouter phân loại intent
"""
from agentscope.model import OpenAIChatModel, SmartRouterModel
from config.settings import OPENAI_API_KEY


def create_cheap_model() -> OpenAIChatModel:
    """Model giá rẻ - dùng cho: tạo task, xử lý tài liệu, phân loại, 
    tóm tắt, các thao tác tool đơn giản."""
    return OpenAIChatModel(
        api_key=OPENAI_API_KEY,
        model_name="gpt-4o-mini",
        stream=False
    )


def create_strong_model() -> OpenAIChatModel:
    """Model cao cấp - dùng cho: trò chuyện tự nhiên, tư vấn chuyên sâu, 
    xử lý logic phức tạp, EQ cao."""
    return OpenAIChatModel(
        api_key=OPENAI_API_KEY,
        model_name="gpt-4o",
        stream=False
    )


def create_smart_router(verbose: bool = True) -> SmartRouterModel:
    """SmartRouter - Tự động chuyển đổi giữa cheap/strong model
    dựa trên độ phức tạp của tin nhắn.
    
    - Chào hỏi, cảm ơn, OK → cheap_model (tiết kiệm chi phí)
    - Giao việc, tìm file, tư vấn → strong_model (chất lượng cao)
    """
    fast = create_cheap_model()
    premium = create_strong_model()
    return SmartRouterModel(
        fast_model=fast,
        premium_model=premium,
        verbose=verbose
    )


# ============================================================
# PRE-BUILT INSTANCES (Singleton pattern để tái sử dụng)
# ============================================================
_cheap_model = None
_strong_model = None
_smart_router = None


def get_cheap_model() -> OpenAIChatModel:
    """Lấy instance cheap model (singleton)"""
    global _cheap_model
    if _cheap_model is None:
        _cheap_model = create_cheap_model()
    return _cheap_model


def get_strong_model() -> OpenAIChatModel:
    """Lấy instance strong model (singleton)"""
    global _strong_model
    if _strong_model is None:
        _strong_model = create_strong_model()
    return _strong_model


def get_smart_router(verbose: bool = True) -> SmartRouterModel:
    """Lấy instance SmartRouter (singleton)"""
    global _smart_router
    if _smart_router is None:
        _smart_router = create_smart_router(verbose=verbose)
    return _smart_router
