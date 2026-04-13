# Kế Hoạch Nâng Cấp Tự Động Hóa Nhắc Việc Bằng AI (Smart Push)

Phát hiện những kịch bản push máy móc (chỉ lặp lại theo lịch cố định) và nâng cấp lên một hệ thống **Nhận thức Ngữ Cảnh (Context-aware System)**.

### Cơ Chế 1: Real-time Listener (Hỏi Ngay Lập Tức Khi Có Tín Hiệu)
- **Hoạt động**: Thay vì chạy cố định 15:00, script sẽ quét ngầm mỗi *10-15 phút/lần*. Nó sẽ so sánh phiên bản cũ của Task và bản mới vừa fetch.
- **Tín hiệu "Cần hỏi thăm"**:
  1. Nhân sự vừa bóp Status qua `"Cần trợ giúp"`. Lập tức bắn Zalo (AI tự viết lại lời tự nhiên): *"Chào {tên}, sếp thấy em vừa cập nhật cần hỗ trợ ở việc [Tên Task]. Em báo cụ thể để sếp và team tiện support nhé!"*
  2. Việc `'Ưu tiên 1'` nhưng đã quá 24h từ `"Ngày bắt đầu"` mà tiến độ vẫn đứng im (0%).

### Cơ Chế 2: Phân Tích Tính Cách / Thâm Niên Nhân Sự (Persona Checker)
Chúng ta lấy dữ liệu từ `Bộ phận`, `Chức vụ`, `Ghi chú` trên hồ sơ Lark của họ:
- **Nhân sự mới / Thử việc**: Tiến độ chậm sẽ kích hoạt giọng điệu **đào tạo**. 
  - *Ví dụ: "Hôm nay em làm quy trình A thế nào rồi? Có vướng mắc hay quên thao tác không cứ nhắn sếp hỗ trợ nhé."*
- **Nhân sự chốt sale / cứng cáp**: Dùng giọng điệu **bám đuổi mục tiêu**.
  - *Ví dụ: "Việc X ưu tiên 1 sếp thấy rề rà hơi lâu á nha. Có kẹt ở số liệu nào báo sếp lẹ để đẩy cho kịp deadline tuần này!"*

### Cơ Chế 3: Chống Spam (Anti-annoyance Filter)
- Hệ thống sẽ lưu 1 file `push_history.json`. 
- Cho dù task có chậm, thì đối với "Ưu Tiên 2", AI cũng chỉ Push tối đa **1 lần / 48 tiếng** cho một nhân sự. Tránh để nhân sự bực mình vì Zalo nổ liên tục.
