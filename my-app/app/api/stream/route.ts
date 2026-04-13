import { NextResponse } from "next/server";
import { getZaloClient, isUserAuthenticated } from "@/app/lib/zalo";
import { createThreadIfNotExists, insertMessage } from "@/app/lib/db";
import sizeOf from 'image-size';

export const dynamic = "force-dynamic";

export async function GET() {
  if (!isUserAuthenticated()) {
    return new NextResponse("Unauthorized", { status: 401 });
  }

  const api = getZaloClient();
  if (!api || !api.listener) {
    return new NextResponse("Client not ready", { status: 404 });
  }

  // Live patch imageMetadataGetter at runtime using image-size instead of sharp
  if (api.options) {
      const sizeOfFn = require('image-size');
      api.options.imageMetadataGetter = async (filePath: string) => {
          const fsLib = require('fs');
          let fData;
          if (filePath.startsWith('http')) {
              const res = await fetch(filePath);
              const { Buffer } = require('buffer');
              fData = Buffer.from(await res.arrayBuffer());
          } else {
              fData = await fsLib.promises.readFile(filePath);
          }
          const dimensions = sizeOfFn(fData);
          return {
              height: dimensions.height,
              width: dimensions.width,
              size: fData.length,
          };
      };
  }

  let intervalId: any;
  let handleMessage: any;

  const stream = new ReadableStream({
    start(controller) {
      handleMessage = async (message: any) => {
        try {
           const fs = require('fs');
           fs.appendFileSync('/tmp/zalo_events.log', JSON.stringify(message) + '\n');
        } catch (e) {
           console.error("FS append error:", e);
        }

        // Try-catch cho database operations
        try {
           if (message && message.data && typeof message.data.content === 'string') {
              const threadId = message.threadId;
              const msgId = message.data.msgId || "msg_recv_" + Date.now();
              const text = message.data.content;
              const isSelf = message.isSelf || false;
              const senderId = message.data.uidFrom || (isSelf ? "me" : threadId);
              const isGroup = message.type === 1;
              const explicitDname = message.data.dName;
              const dNameOrDefault = explicitDname || ('Contact ' + threadId);
              
              // Nếu là group thì dName là tên người gửi, nếu là User thì dName là tên user đó.
              const threadFallackName = isGroup ? `Nhóm ${threadId}` : dNameOrDefault;

              // Validate tất cả params trước khi insert vào DB
              if (
                 threadId && typeof threadId === 'string' &&
                 text && typeof text === 'string' &&
                 msgId && typeof msgId === 'string'
              ) {
                  // Thứ tự: tạo thread TRƯỚC, insert message SAU
                  try {
                      await createThreadIfNotExists(threadId, threadFallackName);
                      await insertMessage({
                          id: msgId,
                          threadId: threadId,
                          senderId: senderId,
                          senderName: isGroup ? explicitDname : '', // Chỉ cực kỳ quan trọng đối với Group
                          text: text,
                          isMe: isSelf
                      });
                  } catch (dbEx: any) {
                      console.error("Lỗi insert DB (có thể trùng ID), nhưng vẫn tiếp tục chạy AI:", dbEx.message);
                  }

                  // Tích hợp AI AgentScope (Webhook) - MỞ CHO TẤT CẢ NHÂN SỰ
                  try {
                      if (!isSelf) {
                          console.log(`🔥 [AI Webhook] Tin nhắn mới từ ${senderId} | ${isGroup ? 'Group: ' + threadId : 'Chat 1-1'} | Chuyển cho AI API...`);
                          
                          // Truyền group_id để Master Agent biết tin nhắn đến từ nhóm nào
                          const aiPayload: any = { 
                              message: text, 
                              user_id: senderId,
                              group_id: isGroup ? threadId : "",
                          };
                          
                          fetch("http://127.0.0.1:8000/api/chat", {
                              method: "POST",
                              headers: { "Content-Type": "application/json" },
                              body: JSON.stringify(aiPayload),
                              cache: "no-store"
                          })
                          .then(res => res.json())
                          .then(async data => {
                              // Kiểm tra nghiêm ngặt: Bỏ qua nếu bị chặn, rỗng, hoặc chứa code/lỗi
                              if (!data || !data.response || data.response.trim() === "") {
                                  console.log(`🚫 [AI] Response rỗng (UID ${senderId} có thể bị chặn). Không gửi Zalo.`);
                                  return;
                              }
                              if (data.intent === "BLOCKED") {
                                  console.log(`🚫 [AI] UID ${senderId} bị BLOCKED bởi Whitelist. Im lặng.`);
                                  return;
                              }
                              // Chặn gửi nếu response chứa stack trace / code lỗi
                              const isBugLeak = data.response.includes("Traceback") 
                                  || data.response.includes("ImportError") 
                                  || data.response.includes("ModuleNotFoundError")
                                  || data.response.includes("File \"/");
                              if (isBugLeak) {
                                  console.error(`🐛 [AI] Response chứa stack trace! KHÔNG gửi ra Zalo. Nội dung:`, data.response.substring(0, 200));
                                  return;
                              }
                              
                              console.log(`🤖 AI phản hồi (${data.department || 'general'}):`, data.response.substring(0, 100) + "...");
                              
                              // Hỗ trợ Mentions (Tag tên) bằng cú pháp @[UID:Tên_Người_Dùng]
                              let finalMsg = data.response;
                              let mentionsList: any[] = [];
                              
                              // Hỗ trợ cả format mới @[uid:name] và format cũ @[uid] name
                              const mentionRegexNew = /@\[(\d+):([^\]]+)\]/g;
                              const mentionRegexOld = /@\[(\d+)\]\s+(\S+(?:\s+\S+){0,3})/g;
                              
                              let matchNew;
                              while ((matchNew = mentionRegexNew.exec(data.response)) !== null) {
                                  const uid = matchNew[1];
                                  const namePart = matchNew[2].trim();
                                  const replacement = `@${namePart}`;
                                  const matchIndex = finalMsg.indexOf(matchNew[0]);
                                  if (matchIndex !== -1) {
                                      finalMsg = finalMsg.substring(0, matchIndex) + replacement + finalMsg.substring(matchIndex + matchNew[0].length);
                                      mentionsList.push({
                                          uid: String(uid),
                                          pos: matchIndex,
                                          len: replacement.length
                                      });
                                  }
                              }
                              
                              // Fallback: nếu không tìm thấy format mới, thử format cũ
                              if (mentionsList.length === 0) {
                                  let matchOld;
                                  let tempMsg = finalMsg;
                                  while ((matchOld = mentionRegexOld.exec(data.response)) !== null) {
                                      const uid = matchOld[1];
                                      // Chỉ lấy tên, dừng tại ký tự xuống dòng
                                      const namePart = matchOld[2].split('\n')[0].trim();
                                      const replacement = `@${namePart}`;
                                      const matchIndex = tempMsg.indexOf(matchOld[0]);
                                      if (matchIndex !== -1) {
                                          tempMsg = tempMsg.substring(0, matchIndex) + replacement + tempMsg.substring(matchIndex + matchOld[0].length);
                                          mentionsList.push({
                                              uid: String(uid),
                                              pos: matchIndex,
                                              len: replacement.length
                                          });
                                      }
                                  }
                                  if (mentionsList.length > 0) {
                                      finalMsg = tempMsg;
                                  }
                              }
                              
                              // DEBUG: Log chi tiết mentions để trace lỗi
                              if (mentionsList.length > 0) {
                                  console.log(`🏷️ [MENTIONS DEBUG] Parsed ${mentionsList.length} mention(s):`, JSON.stringify(mentionsList));
                                  console.log(`🏷️ [MENTIONS DEBUG] finalMsg (first 80 chars):`, JSON.stringify(finalMsg.substring(0, 80)));
                              } else {
                                  console.log(`⚠️ [MENTIONS DEBUG] Không parse được mention nào từ response:`, JSON.stringify(data.response.substring(0, 80)));
                              }

                              let msgPayload: any = { msg: finalMsg };
                              if (mentionsList.length > 0) {
                                  msgPayload.mentions = mentionsList;
                              }
                              
                              if (data.image_paths && data.image_paths.length > 0) {
                                  const fs = require('fs');
                                  let hasSentText = false;
                                  
                                  for (const imgPath of data.image_paths) {
                                      if (fs.existsSync(imgPath)) {
                                          console.log("📸 Đang gửi ảnh TRỰC TIẾP qua Zalo (native attachment):", imgPath);
                                          let finalPayloadForImage = { ...msgPayload };
                                          if (hasSentText) {
                                              finalPayloadForImage.msg = "";
                                              delete finalPayloadForImage.mentions; // Remove mentions if no text
                                          }
                                          finalPayloadForImage.attachments = imgPath;
                                          
                                          api.sendMessage(finalPayloadForImage, threadId, isGroup ? 1 : 0)
                                             .then((res: any) => console.log("✅ Gửi ảnh Zalo thành công:", JSON.stringify(res)))
                                             .catch((e: any) => console.error("❌ Zalo Send Image Error:", e));
                                          hasSentText = true;
                                      }
                                  }
                                  
                                  if (!hasSentText) {
                                      api.sendMessage(msgPayload, threadId, isGroup ? 1 : 0)
                                         .catch((e: any) => console.error("Zalo Send AI Reply Error:", e));
                                  }
                              } else {
                                  api.sendMessage(msgPayload, threadId, isGroup ? 1 : 0)
                                     .catch((e: any) => console.error("Zalo Send AI Reply Error:", e));
                              }
                          })
                          .catch(err => {
                              console.error("AI Webhook Error:", err.message || err);
                          });
                      }
                  } catch (aiEx: any) {
                      console.error("Lỗi đồng bộ chạy AI:", aiEx.message);
                  }
              } else {
                  console.warn("Invalid params for stream DB insert, skipping.");
              }
           }
        } catch (dbErr: any) {
           console.error("Stream DB Async Operation Error:", dbErr.message);
        }

        try {
           const data = `data: ${JSON.stringify(message)}\n\n`;
           controller.enqueue(new TextEncoder().encode(data));
        } catch (streamErr) {
           console.error("Stream enqueue error:", streamErr);
        }
      };

      // Xoá toàn bộ listener cũ bị treo (Gây ra hiện tượng nhân bản tin nhắn, 1 tin nhắn chạy 10 lần)
      api.listener.removeAllListeners("message");
      api.listener.on("message", handleMessage);

      intervalId = setInterval(() => {
        controller.enqueue(new TextEncoder().encode(": keep-alive\n\n"));
      }, 30000);
    },
    cancel() {
      if (handleMessage) {
        api.listener.removeListener("message", handleMessage);
      }
      clearInterval(intervalId);
    }
  });

  return new NextResponse(stream, {
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache, no-transform",
      "Connection": "keep-alive",
    },
  });
}
