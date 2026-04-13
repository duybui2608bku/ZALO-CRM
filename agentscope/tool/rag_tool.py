import os
import json
import shutil
from langchain_community.document_loaders import TextLoader, PyPDFLoader, DirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from agentscope.tool import ToolResponse
from agentscope.message import TextBlock

# Định nghĩa đường dẫn lùi 1 cấp về thư mục gốc agentscope (thay vì nằm trong thư mục tool)
TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(TOOL_DIR)
KNOWLEDGE_DIR = os.path.join(BASE_DIR, "knowledge_base")
PERSIST_DIR = os.path.join(BASE_DIR, "chroma_db") # Nơi lưu trữ bộ nhớ file đã học của DB

# Lấy API Key OpenAI
api_key_openai = os.environ.get("OPENAI_API_KEY", "your-openai-api-key")

def _get_knowledge_state():
    """Lấy trạng thái hiện tại của tất cả file trong knowledge_base"""
    state = {}
    if not os.path.exists(KNOWLEDGE_DIR):
        return state
    for root, dirs, files in os.walk(KNOWLEDGE_DIR):
        for file in files:
            if file.endswith('.txt') or file.endswith('.pdf') or file.endswith('.md'):
                full_path = os.path.join(root, file)
                state[full_path] = os.path.getmtime(full_path)
    return state

def khoi_tao_hoac_lay_bo_nho_tai_lieu():
    """Hàm này lo việc lấy toàn bộ file PDF, TXT trong knowledge_base ra và học (nhúng)"""
    embeddings = OpenAIEmbeddings(api_key=api_key_openai)
    
    state_file = os.path.join(BASE_DIR, ".knowledge_state.json")
    current_state = _get_knowledge_state()
    need_rebuild = True
    
    # Bước 1: Kiểm tra xem Database cũ đã có và tài liệu có ai sửa chưa
    if os.path.exists(PERSIST_DIR) and len(os.listdir(PERSIST_DIR)) > 0:
        if os.path.exists(state_file):
            try:
                with open(state_file, "r", encoding="utf-8") as f:
                    last_state = json.load(f)
                if current_state == last_state:
                    need_rebuild = False # Không có gì thay đổi, cứ lấy DB cũ xài
            except Exception:
                pass
                
    if not need_rebuild:
        return Chroma(persist_directory=PERSIST_DIR, embedding_function=embeddings)
        
    # Bước 2: Bị thay đổi tài liệu -> Xoá sạch dữ liệu DB cũ để quét lại từ đầu
    if os.path.exists(PERSIST_DIR):
        try:
            import chromadb
            client = chromadb.PersistentClient(path=PERSIST_DIR)
            for collection in client.list_collections():
                client.delete_collection(name=collection.name)
        except Exception as e:
            print("Lỗi khi xóa data chroma_db cũ:", e)
            
    documents = []
    
    # Nạp file TEXT (.txt, .md)
    if os.path.exists(KNOWLEDGE_DIR):
        txt_loader = DirectoryLoader(KNOWLEDGE_DIR, glob="**/*.txt", loader_cls=TextLoader, show_progress=False)
        documents.extend(txt_loader.load())
        
        # Nạp file PDF (.pdf)
        pdf_loader = DirectoryLoader(KNOWLEDGE_DIR, glob="**/*.pdf", loader_cls=PyPDFLoader, show_progress=False)
        documents.extend(pdf_loader.load())

    # Nếu thư mục trống trơn, trả về None
    if not documents:
        return None
        
    # Băm nhỏ tài liệu (chia thành từng đoạn nhỏ 4000 ký tự để không bị cắt đôi một trang văn bản hay bảng biểu)
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=4000, chunk_overlap=800)
    docs = text_splitter.split_documents(documents)
    
    # Nhúng AI (Học) -> Lưu vào máy tính thành thư mục chroma_db
    vector_db = Chroma.from_documents(docs, embeddings, persist_directory=PERSIST_DIR)
    
    # Đã học xong -> Lưu lại file trạng thái để lần sau không phải học lại
    try:
        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(current_state, f)
    except Exception:
        pass
        
    return vector_db


def search_documents(cau_hoi: str) -> ToolResponse:
    """
    Hãy gọi công cụ này khi user hỏi bất kỳ điều gì về: chính sách, nội quy, kinh doanh, hoặc thông tin công ty Mega Korea và Ana Academy.
    Hàm này sẽ tra cứu tài liệu nội bộ và nạp cho bạn kiến thức.
    """
    db = khoi_tao_hoac_lay_bo_nho_tai_lieu()
    if db is None:
        return ToolResponse(content=[TextBlock(text="THÔNG BÁO TỪ HỆ THỐNG: Hiện tại phòng tài liệu trống. Xin lỗi hãy nhắc anh Thanh CEO thêm các file nội quy (PDF/TXT) vào thư mục knowledge_base nhé.", type="text")])
        
    # Truy vấn xem trong hàng ngàn trang tài liệu, lấy 6 đoạn văn rộng nhất liên quan nhất:
    results = db.similarity_search(cau_hoi, k=6)
    if not results:
        return ToolResponse(content=[TextBlock(text="THÔNG BÁO: Trong tài liệu anh Thanh cung cấp không hề có đề cập đến chuyện này. Hãy thông báo từ chối khéo léo.", type="text")])
        
    # Gom 6 đoạn văn bắt được ghim lại với nhau
    context = "\n\n---\n\n".join([doc.page_content for doc in results])
    
    prompt_instruction = (
        "-> HƯỚNG DẪN ĐẶC BIỆT KHI ĐỌC BẢNG PHẠT:\n"
        "Nếu bạn thấy các con số nằm cạnh nhau liên tiếp (VD: 50.000  100.000  150.000 hoặc Nhắc nhở  50.000  100.000), "
        "hãy TỰ ĐỘNG HIỂU MẶC ĐỊNH rằng đó là mức phạt tịnh tiến tương ứng xếp theo thứ tự cho: [Lần 1], [Lần 2], [Từ Lần 3 trở lên].\n\n"
        "-> Hãy đọc kỹ các thông tin này và dùng văn phong của bạn để tổng hợp trả lời lại cho người hỏi nhé."
    )
    
    return ToolResponse(content=[TextBlock(text=f"THÔNG TIN BÍ MẬT TRÍCH LỤC TỪ CÔNG TY:\n{context}\n\n{prompt_instruction}", type="text")])
