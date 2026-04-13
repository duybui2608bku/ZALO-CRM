import os
from agentscope.tool import ToolResponse
from agentscope.message import TextBlock
import docx
from langchain_community.document_loaders import PyPDFLoader

# ============================================================
# BẢO MẬT: Chỉ cho phép AI truy cập các thư mục trong whitelist
# ============================================================
ALLOWED_DIRS = [
    "/Users/thanhtoan/Documents/MEGA KOREA - TAILIEU-TEST/",
]

# Các đuôi file nhạy cảm AI KHÔNG ĐƯỢC đọc
BLOCKED_EXTENSIONS = {
    ".env", ".pem", ".key", ".p12", ".pfx", ".jks",
    ".password", ".secret", ".credentials",
}

# Các đuôi file ảnh (sẽ được gửi dưới dạng attachment qua Zalo)
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}

# Các đuôi file text mà AI có thể đọc nội dung
TEXT_EXTENSIONS = {
    ".txt", ".csv", ".json", ".md", ".log", ".xml", ".html",
    ".py", ".js", ".ts", ".css", ".yaml", ".yml", ".toml",
    ".ini", ".cfg", ".conf", ".sh", ".bat",".docx",".pdf"
}


def _is_path_allowed(path: str) -> bool:
    """Kiểm tra xem đường dẫn có nằm trong whitelist không."""
    abs_path = os.path.abspath(path)
    for allowed in ALLOWED_DIRS:
        allowed_normalized = os.path.abspath(allowed)
        if abs_path == allowed_normalized or abs_path.startswith(allowed_normalized + os.sep):
            return True
    return False


def _is_blocked(path: str) -> bool:
    """Kiểm tra xem file có bị chặn không."""
    _, ext = os.path.splitext(path.lower())
    return ext in BLOCKED_EXTENSIONS


def list_files(directory: str) -> ToolResponse:
    """
    LIỆT KÊ tất cả file và thư mục con trong một đường dẫn trên máy tính.
    CHỈ truy cập được các thư mục: Documents, Desktop, Downloads.
    Tham số directory là đường dẫn thư mục (ví dụ: /Users/thanhtoan/Documents).
    """
    abs_dir = os.path.abspath(directory)

    if not _is_path_allowed(abs_dir):
        return ToolResponse(content=[TextBlock(
            text=f"⛔ KHÔNG ĐƯỢC PHÉP truy cập thư mục: {abs_dir}\nChỉ được phép truy cập: {', '.join(ALLOWED_DIRS)}",
            type="text"
        )])

    if not os.path.isdir(abs_dir):
        return ToolResponse(content=[TextBlock(
            text=f"❌ Thư mục không tồn tại: {abs_dir}",
            type="text"
        )])

    try:
        entries = os.listdir(abs_dir)
        result_lines = [f"📁 Nội dung thư mục: {abs_dir}\n"]
        dirs = []
        files = []

        for entry in sorted(entries):
            full_path = os.path.join(abs_dir, entry)
            if entry.startswith("."):
                continue  # Bỏ qua file ẩn
            if os.path.isdir(full_path):
                dirs.append(f"  📂 {entry}/")
            else:
                size_bytes = os.path.getsize(full_path)
                if size_bytes < 1024:
                    size_str = f"{size_bytes} B"
                elif size_bytes < 1024 * 1024:
                    size_str = f"{size_bytes / 1024:.1f} KB"
                else:
                    size_str = f"{size_bytes / (1024 * 1024):.1f} MB"
                files.append(f"  📄 {entry} ({size_str})")

        if dirs:
            result_lines.append("Thư mục con:")
            result_lines.extend(dirs[:50])
        if files:
            result_lines.append("\nFile:")
            result_lines.extend(files[:50])

        if len(entries) > 100:
            result_lines.append(f"\n... và {len(entries) - 100} mục khác")

        return ToolResponse(content=[TextBlock(text="\n".join(result_lines), type="text")])
    except PermissionError:
        return ToolResponse(content=[TextBlock(text=f"⛔ Không có quyền đọc thư mục: {abs_dir}", type="text")])


def read_file(file_path: str) -> ToolResponse:
    """
    ĐỌC CHỮ / NỘI DUNG BÊN TRONG CỦA BẤT KỲ FILE TÀI LIỆU NÀO TRÊN MÁY TÍNH (bao gồm .txt, .csv, .json, .md, .docx, .pdf).
    Đặc biệt AI được yêu cầu đọc nội dung các văn bản docx và pdf để tóm tắt hoặc nắm thông tin.
    CHỈ truy cập được file trong: Documents, Desktop, Downloads.
    Tham số file_path là đường dẫn đầy đủ tới file.
    """
    # Nếu user/AI chỉ gõ tên file (không có / ở đầu), tự động ghép vào thư mục MEGA KOREA
    if not os.path.isabs(file_path) and os.sep not in file_path:
        abs_path = os.path.join(ALLOWED_DIRS[0], file_path)
    else:
        abs_path = os.path.abspath(file_path)

    if not _is_path_allowed(abs_path):
        return ToolResponse(content=[TextBlock(
            text=f"⛔ KHÔNG ĐƯỢC PHÉP truy cập: {abs_path}\nGỢI Ý: Bạn chỉ cần truyền ĐÚNG TÊN FILE (ví dụ: CAMKET.docx) hoặc đường dẫn nằm trong thư mục MEGA KOREA - TAILIEU-TEST.",
            type="text"
        )])

    if _is_blocked(abs_path):
        return ToolResponse(content=[TextBlock(
            text=f"⛔ File bị chặn vì lý do bảo mật: {os.path.basename(abs_path)}",
            type="text"
        )])

    if not os.path.isfile(abs_path):
        return ToolResponse(content=[TextBlock(
            text=f"❌ File không tồn tại: {abs_path}",
            type="text"
        )])

    _, ext = os.path.splitext(abs_path.lower())
    if ext not in TEXT_EXTENSIONS:
        return ToolResponse(content=[TextBlock(
            text=f"⚠️ Không thể đọc file loại '{ext}'. Chỉ hỗ trợ đọc: {', '.join(sorted(TEXT_EXTENSIONS))}",
            type="text"
        )])

    try:
        size = os.path.getsize(abs_path)
        if size > 5 * 1024 * 1024:  # Giới hạn 5MB cho đọc file
            return ToolResponse(content=[TextBlock(
                text=f"⚠️ File quá lớn ({size / (1024*1024):.1f} MB). Giới hạn đọc là 5MB.",
                type="text"
            )])

        if ext == ".docx":
            doc = docx.Document(abs_path)
            content = "\n".join([para.text for para in doc.paragraphs])
        elif ext == ".pdf":
            loader = PyPDFLoader(abs_path)
            docs = loader.load()
            content = "\n\n".join([doc.page_content for doc in docs])
        else:
            with open(abs_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()

        # Giới hạn ký tự trả về để tránh lỗi độ dài API (khoảng 30k ký tự)
        if len(content) > 30000:
            content = content[:30000] + "\n\n...[Nội dung đã bị cắt bớt phòng ngừa lỗi Token AI]..."

        return ToolResponse(content=[TextBlock(
            text=f"📄 Nội dung file: {abs_path}\n{'=' * 40}\n{content}",
            type="text"
        )])
    except Exception as e:
        return ToolResponse(content=[TextBlock(text=f"❌ Lỗi đọc file: {str(e)}", type="text")])


def send_file(file_path: str) -> ToolResponse:
    """
    GỬI MỘT FILE BẤT KỲ (Ảnh, Tài liệu PDF, DOCX, PPTX, XLSX...) từ máy tính qua Zalo cho người dùng.
    CHỈ truy cập được file trong: Documents, Desktop, Downloads.
    Tham số file_path là đường dẫn đầy đủ tới file cần gửi.
    """
    # Nếu user/AI chỉ gõ tên file (không có / ở đầu), tự động ghép vào thư mục MEGA KOREA
    if not os.path.isabs(file_path) and os.sep not in file_path:
        abs_path = os.path.join(ALLOWED_DIRS[0], file_path)
    else:
        abs_path = os.path.abspath(file_path)

    if not _is_path_allowed(abs_path):
        return ToolResponse(content=[TextBlock(
            text=f"⛔ KHÔNG ĐƯỢC PHÉP truy cập: {abs_path}\nGỢI Ý: Bạn chỉ cần truyền ĐÚNG TÊN FILE (ví dụ: CAMKET.docx) hoặc đường dẫn nằm trong thư mục MEGA KOREA - TAILIEU-TEST.",
            type="text"
        )])

    if _is_blocked(abs_path):
        return ToolResponse(content=[TextBlock(
            text=f"⛔ File bị chặn và không thể gửi: {os.path.basename(abs_path)}",
            type="text"
        )])

    if not os.path.isfile(abs_path):
        return ToolResponse(content=[TextBlock(
            text=f"❌ File không tồn tại: {abs_path}",
            type="text"
        )])

    return ToolResponse(content=[TextBlock(
        text=f"THÀNH CÔNG: File đã sẵn sàng gửi qua Zalo.\n\nLỆNH BẮT BUỘC: Bạn PHẢI in nguyên văn đường dẫn file sau vào cuối câu trả lời: {abs_path}",
        type="text"
    )])


def find_and_send_file(tu_khoa: str) -> ToolResponse:
    """
    TÌM KIẾM và GỬI FILE trong 1 bước. Dùng khi user yêu cầu gửi/tìm file tài liệu.
    Hàm này tự động quét tất cả thư mục được phép, tìm file có tên chứa từ khóa,
    và trả về đường dẫn file sẵn sàng gửi qua Zalo.
    Tham số tu_khoa: từ khóa tìm kiếm (ví dụ: "nội quy", "cam kết", "bảng lương", "hợp đồng").
    """
    tu_khoa_lower = tu_khoa.lower()
    found_files = []

    for allowed_dir in ALLOWED_DIRS:
        if not os.path.isdir(allowed_dir):
            continue
        for root, dirs, files in os.walk(allowed_dir):
            # Bỏ qua thư mục ẩn
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for file_name in files:
                if file_name.startswith("."):
                    continue
                # So khớp từ khóa với tên file (không phân biệt hoa thường)
                if tu_khoa_lower in file_name.lower():
                    full_path = os.path.join(root, file_name)
                    if not _is_blocked(full_path):
                        size_bytes = os.path.getsize(full_path)
                        if size_bytes < 1024:
                            size_str = f"{size_bytes} B"
                        elif size_bytes < 1024 * 1024:
                            size_str = f"{size_bytes / 1024:.1f} KB"
                        else:
                            size_str = f"{size_bytes / (1024 * 1024):.1f} MB"
                        found_files.append({
                            "name": file_name,
                            "path": full_path,
                            "size": size_str
                        })

    if not found_files:
        return ToolResponse(content=[TextBlock(
            text=f"❌ Không tìm thấy file nào chứa từ khóa '{tu_khoa}' trong thư mục tài liệu.\n"
                 f"Thư mục đã quét: {', '.join(ALLOWED_DIRS)}",
            type="text"
        )])

    if len(found_files) == 1:
        # Chỉ có 1 file → Gửi luôn
        f = found_files[0]
        return ToolResponse(content=[TextBlock(
            text=f"✅ TÌM THẤY VÀ SẴN SÀNG GỬI: {f['name']} ({f['size']})\n\n"
                 f"LỆNH BẮT BUỘC: Bạn PHẢI in nguyên văn đường dẫn file sau vào cuối câu trả lời: {f['path']}",
            type="text"
        )])

    # Nhiều file → Gửi file đầu tiên và liệt kê các file khác
    f = found_files[0]
    other_files = "\n".join([f"  📄 {item['name']} ({item['size']})" for item in found_files[1:5]])
    return ToolResponse(content=[TextBlock(
        text=f"✅ TÌM THẤY {len(found_files)} FILE chứa từ khóa '{tu_khoa}'.\n\n"
             f"📤 File được chọn gửi (phù hợp nhất): {f['name']} ({f['size']})\n\n"
             f"📋 Các file khác cũng khớp:\n{other_files}\n\n"
             f"LỆNH BẮT BUỘC: Bạn PHẢI in nguyên văn đường dẫn file sau vào cuối câu trả lời: {f['path']}\n"
             f"Nếu user muốn file khác, hãy hỏi lại.",
        type="text"
    )])
