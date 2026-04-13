import os
import shutil
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document

api_key_openai = os.environ.get("OPENAI_API_KEY", "your-openai-api-key")

PERSIST_DIR = "/Users/thanhtoan/Documents/THANH-TEST/agentscope/chroma_db"
if os.path.exists(PERSIST_DIR):
    shutil.rmtree(PERSIST_DIR)

print("Đã xoá PERSIST_DIR. Chạy Chroma.from_documents...")
try:
    embeddings = OpenAIEmbeddings(api_key=api_key_openai)
    docs = [Document(page_content="test", metadata={"source": "test"})]
    vector_db = Chroma.from_documents(docs, embeddings, persist_directory=PERSIST_DIR)
    print("Thành công!")
except Exception as e:
    import traceback
    traceback.print_exc()
