# 🚀 Hướng Dẫn Kích Hoạt Hệ Thống AI Auto Push & Daily Task List

Hệ thống theo dõi công việc trên Lark Base, kết hợp AI của OpenAI và Zalo API để tự động thúc đẩy tiến độ nhân sự:

## Các Tính Năng Đã Tích Hợp
1. **Gửi Báo Cáo Sáng (08:00 mỗi ngày)**: Tự động gom các việc chưa hoàn thành của từng nhân viên, nhờ ChatGPT viết thông báo nhắc nhở chào buổi sáng năng động theo giọng điệu thân thiện.
2. **Auto Push - Nhắc việc tự động (15:00 mỗi ngày)**: Rà soát các nhân viên có Task kẹt ngang (ví dụ Tiến độ < 50% hoặc trạng thái 'Cần trợ giúp'). Tự động sinh tin nhắn đề xuất hỗ trợ để kéo dãn nút thắt (không trách móc).

## Cách Chạy Hệ Thống
Mở terminal và gõ các lệnh sau để khởi động Bot tự động hóa:
```bash
cd /Users/thanhtoan/Documents/THANH-TEST/agentscope
source venv/bin/activate
# Chạy hệ thống ngầm
python agent_scheduler.py
```
Hệ thống sẽ chạy liên tục và in log ra màn hình khi có sự kiện đẩy Zalo thực tế.

## Tùy Chỉnh Lịch Trình
Bạn có thể mở file `agent_scheduler.py` và tìm đoạn cuối sửa giờ chạy:
```python
# Ví dụ đổi giờ:
schedule.every().day.at("07:30").do(run_async_job, job_daily_morning_list)
schedule.every().day.at("16:00").do(run_async_job, job_auto_push_reminder)
```
