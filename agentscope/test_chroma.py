import os
import shutil
import chromadb

PERSIST_DIR = "/Users/thanhtoan/Documents/THANH-TEST/agentscope/chroma_db"
if os.path.exists(PERSIST_DIR):
    shutil.rmtree(PERSIST_DIR)

print("Đã xoá PERSIST_DIR. Chạy chroma_client...")
try:
    client = chromadb.PersistentClient(path=PERSIST_DIR)
    collection = client.create_collection("test_collection")
    collection.add(documents=["test doc"], ids=["id1"])
    print("Thêm thành công!")
except Exception as e:
    print("LOI:", e)
