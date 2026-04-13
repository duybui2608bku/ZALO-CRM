---
description: how to start or restart the Zalo AI bot system (both services)
---

# Khởi động hệ thống Zalo AI Bot

Hệ thống gồm **2 dịch vụ** chạy song song. Cả 2 phải chạy đồng thời thì Bot mới hoạt động.

## Bước 1: Khởi động AI Server (FastAPI + AgentScope)

```bash
# Giết process cũ nếu có
// turbo
lsof -ti:8000 | xargs kill -9 2>/dev/null

# Chạy server AI
cd /Users/thanhtoan/Documents/THANH-TEST/agentscope
// turbo
./venv/bin/python API/api_chatgpt.py
```

Khi thấy dòng `Uvicorn running on http://0.0.0.0:8000` là OK.

**Kiểm tra nhanh:**
```bash
// turbo
curl -s http://127.0.0.1:8000/
```
Phải trả về: `{"message":"AgentScope API Server is running!..."}`

## Bước 2: Khởi động Zalo Connector (Next.js)

```bash
cd /Users/thanhtoan/Documents/THANH-TEST/my-app
// turbo
npm run dev
```

Khi thấy `Ready` là OK. Mở trình duyệt vào `http://localhost:3000` để quét QR đăng nhập Zalo.

## Bước 3: Kích hoạt Stream Listener

Sau khi đăng nhập Zalo xong, mở tab mới trên trình duyệt truy cập:
```
http://localhost:3000/api/stream
```
Tab này phải luôn mở để Bot lắng nghe tin nhắn Zalo.

---

## Xử lý sự cố thường gặp

### Bot không phản hồi tin nhắn
1. Kiểm tra AI Server còn sống không:
```bash
// turbo
curl -s -m 3 http://127.0.0.1:8000/ || echo "AI SERVER DEAD - Cần khởi động lại Bước 1"
```

2. Kiểm tra Next.js còn sống không:
```bash
// turbo
curl -s -m 3 http://localhost:3000/ || echo "NEXT.JS DEAD - Cần khởi động lại Bước 2"
```

3. Nếu cả 2 đều sống nhưng Bot vẫn không phản hồi → Tab `/api/stream` bị đóng → Mở lại Bước 3.

### Port bị chiếm (Address already in use)
```bash
# Giải phóng port 8000 (AI Server)
lsof -ti:8000 | xargs kill -9

# Giải phóng port 3000 (Next.js) 
lsof -ti:3000 | xargs kill -9
```

### Sau khi chạy `npm install` thì ảnh lại không gửi được
Bản vá zca-js bị ghi đè. Cần vá lại file:
`my-app/node_modules/zca-js/dist/cjs/apis/uploadAttachment.cjs`

Sửa 2 chỗ:
1. Dòng `source.data instanceof Buffer` → đổi thành `source.data`
2. Dòng `fs.existsSync(source)` → đổi thành `require('node:fs').existsSync(source)`

Hoặc nhờ AI Assistant vá lại.
