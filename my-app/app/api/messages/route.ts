import { NextResponse } from "next/server";
import { getZaloClient, isUserAuthenticated } from "@/app/lib/zalo";
import { createThreadIfNotExists, insertMessage } from "@/app/lib/db";

export async function POST(req: Request) {
  if (!isUserAuthenticated()) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const api = getZaloClient();
  if (!api || !api.sendMessage) {
    return NextResponse.json({ error: "Client not ready" }, { status: 404 });
  }

  try {
    const { to, text } = await req.json();
    if (!to || !text) {
      return NextResponse.json({ error: "Missing to or text" }, { status: 400 });
    }

    // Handing mock UIDs before hitting Zalo API
    const mockUids = ["MY_DOCS", "ZALO_SYSTEM", "0132849201", "0912233445", "0998877665"];
    if (mockUids.includes(to)) {
       return NextResponse.json({ success: false, error: `Tin nhắn bị chặn: '${to}' là dữ liệu ảo (Mock). Bạn phải tìm hoặc thay bằng SĐT liên kết Zalo có thật.` }, { status: 400 });
    }

    let threadId = to;

    // Auto convert phone numbers to UIDs (standard VN phone numbers)
    const isPhoneNumber = /^(84|0)(3|5|7|8|9)\d{8}$/.test(to);
    if (isPhoneNumber) {
       const users = await api.getMultiUsersByPhones([to]);
       const modifiedPhone = to.startsWith('0') ? '84' + to.slice(1) : to;
       const foundUser = users && (users[modifiedPhone] || users[to] || Object.values(users)[0]);
       
       if (foundUser && foundUser.uid) {
           threadId = foundUser.uid;
       } else {
           return NextResponse.json({ success: false, error: "Số điện thoại không tồn tại trên Zalo hoặc chặn tìm kiếm. Vui lòng nhập SĐT thật." }, { status: 400 });
       }
    }

    let isGroup = false;
    if (api.getGroupInfo) {
       try {
          const groupRes = await api.getGroupInfo(threadId);
          if (groupRes?.gridInfoMap && groupRes.gridInfoMap[threadId]) {
             isGroup = true;
          }
       } catch (e) {
          // Xảy ra lỗi nghĩa là có thể không phải group, bỏ qua
       }
    }

    // Hỗ trợ Mentions (Tag tên) bằng cú pháp @[UID] Tên_Người_Dùng
    let finalMsg = text;
    let mentionsList: any[] = [];
    
    const mentionRegex = /@\[(\d+)\]\s+([^\s]+(?:\s+[^\s]+){0,3})/g;
    let match;
    while ((match = mentionRegex.exec(text)) !== null) {
        const uid = match[1];
        const namePart = match[2];
        const replacement = `@${namePart}`;
        const matchIndex = finalMsg.indexOf(match[0]);
        if (matchIndex !== -1) {
            finalMsg = finalMsg.substring(0, matchIndex) + replacement + finalMsg.substring(matchIndex + match[0].length);
            mentionsList.push({
                uid: String(uid),
                pos: matchIndex,
                len: replacement.length
            });
        }
    }

    let msgPayload: any = { msg: finalMsg };
    if (mentionsList.length > 0) {
        msgPayload.mentions = mentionsList;
    }

    let res;
    try {
      if (isGroup) {
         console.log(`[Send Msg] Xác định ${threadId} là Nhóm. Gửi bằng Type 1. (Tags: ${mentionsList.length})`);
         res = await api.sendMessage(msgPayload, threadId, 1);
      } else {
         console.log(`[Send Msg] Xác định ${threadId} là User. Gửi bằng Type 0.`);
         res = await api.sendMessage(msgPayload, threadId, 0);
      }
    } catch (err: any) {
      console.error(`[Send Msg] Gửi tin thất bại: ${err.message}`);
      throw err;
    }

    // Try-catch cho database operations
    try {
      const msgId = res?.data?.msgId || "msg_sent_" + Date.now();
      
      // Validate tất cả params trước khi insert vào DB
      if (
         threadId && typeof threadId === 'string' &&
         text && typeof text === 'string' &&
         msgId && typeof msgId === 'string'
      ) {
         // Thứ tự: tạo thread TRƯỚC, insert message SAU
         await createThreadIfNotExists(threadId, "Gửi đến: " + threadId);
         await insertMessage({
             id: msgId,
             threadId: threadId,
             senderId: "me",
             text: finalMsg,
             isMe: true
         });
      } else {
         console.warn("Invalid params for POST message DB insert, skipping.");
      }
    } catch (dbErr: any) {
      console.error("POST Message DB Async Operation Error:", dbErr.message);
    }

    return NextResponse.json({ success: true, data: res, threadId });
  } catch (error: any) {
    console.error("Zalo SendMessage Error:", error);
    let errorMsg = error.message;
    if (errorMsg === "Tham số không hợp lệ") {
       errorMsg = "Tham số không hợp lệ. Khả năng cao bạn đã gõ chuỗi '09xxxxxxxx' thay vì một số điện thoại 10 số có thật, hoặc truyền vào UID sai định dạng.";
    }
    return NextResponse.json({ error: errorMsg }, { status: 500 });
  }
}

