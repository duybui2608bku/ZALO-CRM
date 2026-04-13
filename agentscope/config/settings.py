# -*- coding: utf-8 -*-
"""
Settings - Cấu hình chung cho hệ thống Multi-Agent
Load biến môi trường, CONSTANTS, paths
"""
import os
from dotenv import load_dotenv

# Load .env file nếu có
load_dotenv()

# ============================================================
# ĐƯỜNG DẪN GỐC
# ============================================================
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEMORY_DIR = os.path.join(PROJECT_ROOT, "memory")
KNOWLEDGE_DIR = os.path.join(PROJECT_ROOT, "knowledge_base")
CHROMA_DIR = os.path.join(PROJECT_ROOT, "chroma_db")
DATABASE_DIR = os.path.join(PROJECT_ROOT, "database")
PROMPTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prompts")

# Tạo thư mục nếu chưa có
for d in [MEMORY_DIR, KNOWLEDGE_DIR, DATABASE_DIR]:
    os.makedirs(d, exist_ok=True)

# ============================================================
# API KEYS
# ============================================================
OPENAI_API_KEY = os.environ.get(
    "OPENAI_API_KEY",
    "your-openai-api-key"
)

# ============================================================
# LARK BASE CONFIG
# ============================================================
LARK_APP_ID = os.environ.get("LARK_APP_ID", "cli_a940bad015f85ed4")
LARK_APP_SECRET = os.environ.get("LARK_APP_SECRET", "YVab9i6X11t2EYKujvhqpgUZCAjSg6SD")
LARK_APP_TOKEN = os.environ.get("LARK_APP_TOKEN", "TL5YbyfLda1MgasSm7JlXpmjgyb")
LARK_TABLE_ID = os.environ.get("LARK_TABLE_ID", "tblaXQ7n1LH26Fit")
LARK_TASK_TABLE_ID = os.environ.get("LARK_TASK_TABLE_ID", "tbluWkgumAlxMjpD")

# ============================================================
# ZALO CONFIG - Group IDs cho từng phòng ban
# ============================================================
ZALO_NEXT_API = os.environ.get("ZALO_NEXT_API", "http://localhost:3000/api/messages")

# UID các nhóm Zalo phòng ban (sẽ cập nhật sau khi setup)
ZALO_GROUP_IDS = {
    "hr":       os.environ.get("ZALO_GROUP_HR", ""),
    "marketing": os.environ.get("ZALO_GROUP_MKT", ""),
    "media":    os.environ.get("ZALO_GROUP_MEDIA", ""),
    "telesale": os.environ.get("ZALO_GROUP_TELESALE", ""),
    "admin":    os.environ.get("ZALO_GROUP_ADMIN", ""),  # Hành chính
}

# UID Sếp Thanh (cho routing từ boss)
BOSS_UID = os.environ.get("BOSS_UID", "")

# ============================================================
# FILE TÀI LIỆU
# ============================================================
FILE_SHARE_DIR = os.environ.get(
    "FILE_SHARE_DIR",
    "/Users/thanhtoan/Documents/MEGA KOREA - TAILIEU-TEST/"
)

# ============================================================
# SYSTEM CONSTANTS
# ============================================================
MAX_AGENT_ITERS = 10          # Số vòng suy nghĩ tối đa của ReActAgent
RATE_LIMIT_MAX = 15           # Số request tối đa trong 1 cửa sổ
RATE_LIMIT_WINDOW = 600       # Cửa sổ giới hạn (giây)
SCHEDULER_INTERVAL_MINUTES = 15  # Tần suất quét Task Monitor
