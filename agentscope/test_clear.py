import os
import chromadb
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document

api_key_openai = os.environ.get("OPENAI_API_KEY", "your-openai-api-key")
PERSIST_DIR = "/Users/thanhtoan/Documents/THANH-TEST/agentscope/chroma_db"

print("1. Tạo DB")
embeddings = OpenAIEmbeddings(api_key=api_key_openai)
docs1 = [Document(page_content="test 1", metadata={"source": "test1"})]
db1 = Chroma.from_documents(docs1, embeddings, persist_directory=PERSIST_DIR)
print("Thêm lần 1 xong")

print("2. Xoá dữ liệu (thay vì rm -rf)")
client = chromadb.PersistentClient(path=PERSIST_DIR)
for col in client.list_collections():
    client.delete_collection(col.name)
print("Xoá collection xong")

print("3. Thêm lại dữ liệu")
docs2 = [Document(page_content="test 2", metadata={"source": "test2"})]
db2 = Chroma.from_documents(docs2, embeddings, persist_directory=PERSIST_DIR)
print("Thêm lần 2 xong. Đã thành công!")
