import os
import sys
import time

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from tool.rag_tool import khoi_tao_hoac_lay_bo_nho_tai_lieu

print("Lần 1: Gọi khoi_tao_hoac_lay_bo_nho_tai_lieu()")
db = khoi_tao_hoac_lay_bo_nho_tai_lieu()
print("Xong lần 1.")

state_file = os.path.join(PROJECT_ROOT, ".knowledge_state.json")
if os.path.exists(state_file):
    print("Tồn tại .knowledge_state.json")

print("\nLần 2: Chạm (touch) vào 1 file để thay đổi mtime...")
# Touch một file thử
kb_dir = os.path.join(PROJECT_ROOT, "knowledge_base")
test_file = os.path.join(kb_dir, "test_touch.txt")
with open(test_file, "w") as f:
    f.write("test content")

print("Đã tạo test_touch.txt. Đang gọi lại khoi_tao_hoac_lay_bo_nho_tai_lieu() ...")
db = khoi_tao_hoac_lay_bo_nho_tai_lieu()
print("Xong lần 2.")

# Xoá file
os.remove(test_file)
print("\nĐã xoá test_touch.txt. Đang gọi lại lần 3 ...")
db = khoi_tao_hoac_lay_bo_nho_tai_lieu()
print("Xong lần 3.")
