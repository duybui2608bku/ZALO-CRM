import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from tool.rag_tool import search_documents

print("TEST 1: Tìm kiếm từ khóa 'chế tài', 'phạt'")
query = "chế tài đi làm muộn là gì?"
print(f"Query: {query}")
result = search_documents(query)
print("Kết quả trả về cho AI:")
print("="*50)
print(result)
print("="*50)

print("Đọc thử văn bản gốc từ PyPDFLoader")
from langchain_community.document_loaders import PyPDFLoader
pdf_path = os.path.join(PROJECT_ROOT, "knowledge_base", "chế tài 01 - Test.docx.pdf")
if os.path.exists(pdf_path):
    loader = PyPDFLoader(pdf_path)
    docs = loader.load()
    print(f"Tổng số trang PDF: {len(docs)}")
    if docs:
        print("Trích xuất một đoạn trang 1:")
        print(docs[0].page_content[:1500])
else:
    print(f"Không tìm thấy file: {pdf_path}")
