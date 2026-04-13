# Hướng dẫn tổ chức hàng trăm file khoa học cho Bot Zalo

Dù công ty có 100 hay 1000 file tài liệu, AI vẫn CÓ THỂ ĐỌC ĐƯỢC HẾT nếu anh sắp xếp khoa học.
Lý do là trong phần lập trình `rag_tool.py`, em đã cài đặt thuật toán quét đệ quy `**/*.pdf`. Có nghĩa là AI sẽ tự động mọc "mắt" chui vào tận cùng tất cả các thư mục con trong `knowledge_base` để tự gom file.

=> **Cách làm cực kỳ đơn giản:** Anh HÃY TẠO CÁC THƯ MỤC CON bên trong thư mục `knowledge_base` để phân loại. 

Ví dụ, em đã tạo sẵn 4 thư mục mẫu cho anh:
📁 `01_Noi_Quy_Chinh_Sach/` -> Anh ném các file PDF như (Chế tài, Nội quy lao động, Chính sách lương thưởng) vào đây.
📁 `02_Quy_Trinh_Nghiep_Vu/` -> Đựng các file quy trình của lễ tân, thu ngân, tư vấn viên.
📁 `03_Tai_Lieu_Dao_Tao/` -> Đựng các tài liệu y khoa, định hướng marketing.
📁 `04_Kich_Ban_San_Pham/` -> Đựng kịch bản sale, bảng giá dịch vụ tiêm, nâng mũi, v.v.

### ⚠️ Ba nguyên tắc sống còn khi làm việc với AI:
1. **Không giới hạn độ sâu:** Anh có thể tạo thêm thư mục con bên trong thư mục con thoải mái (Ví dụ: `01_Noi_Quy... / Nam_2025 / Chi_Nhanh_HCM / noiquy.pdf`).
2. **Tên file văn minh:** Tránh viết tên file có các ký tự quá dị dạng. Viết tiếng Việt có dấu vẫn được, nhưng ghi rõ ràng như `Che_Tai_01.pdf` thì lúc AI lấy nguồn (trích xuất) nó in ra Zalo cho anh xem sẽ rất đẹp và uy tín.
3. **Cập nhật lại Não (bắt buộc):** Mỗi khi anh thay đổi vị trí file, thêm file mới vào thư mục con nào đó, BẮT BUỘC anh phải VÀO XÓA THƯ MỤC `chroma_db` (nếu có) để ép AI tự đi đọc lại tất cả các ngóc ngách thư mục nhé!
