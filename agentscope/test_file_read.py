import os
import sys

# Thêm thư mục root vào đường dẫn
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from tool.file_tool import read_file

doc_dir = "/Users/thanhtoan/Documents/MEGA KOREA - TAILIEU-TEST/"

try:
    d_files = os.listdir(doc_dir)
    print("Files found:", d_files)
    for f in d_files:
        if f.endswith(".docx") or f.endswith(".pdf"):
            print(f"Testing {f}...")
            res = read_file(os.path.join(doc_dir, f))
            # res là ToolResponse
            try:
                content = res.content[0].get('text', str(res.content[0])) if isinstance(res.content[0], dict) else res.content[0].text
                print("CONTENT EXTRACTED (first 200 chars):")
                print(content[:200] if len(content)>200 else content)
                print("-" * 50)
            except Exception as e:
                print("Error extracting content from response:", e, type(res))
except Exception as a:
    print("Script Error:", a)
