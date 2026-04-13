import { NextResponse } from "next/server";
import { getDb } from "@/app/lib/db";
import { isUserAuthenticated } from "@/app/lib/zalo";

export async function GET() {
  if (!isUserAuthenticated()) {
    // Nếu chưa đăng nhập Zalo thì cũng có thể xem DB local, nhưng 
    // tùy yêu cầu, ở đây có thể cho xem DB local luôn cũng được.
    // return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  try {
    const db = await getDb();
    
    // Get all threads
    const dbThreads = await db.all(`SELECT * FROM threads ORDER BY updatedAt DESC`);
    
    // Get all messages
    const dbMessages = await db.all(`SELECT * FROM messages ORDER BY timestamp ASC`);
    
    const formattedMessages: Record<string, any[]> = {};
    
    dbMessages.forEach((msg) => {
       if (!formattedMessages[msg.threadId]) {
           formattedMessages[msg.threadId] = [];
       }
       
       const date = new Date(msg.timestamp);
       const timestampStr = date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
       
       formattedMessages[msg.threadId].push({
           id: msg.id,
           senderId: msg.senderId,
           senderName: msg.senderName,
           text: msg.text,
           timestamp: timestampStr,
           isMe: msg.isMe === 1 || msg.isMe === true
       });
    });
    
    const formattedUsers = dbThreads.map((t) => {
        return {
           id: `u_${t.id}`,
           name: t.name || `Contact ${t.id}`,
           avatar: t.avatar || `https://ui-avatars.com/api/?name=${t.id}&background=random`,
           uid: t.id,
           status: "Online",
           lastActive: "Gần đây"
        };
    });

    return NextResponse.json({ success: true, users: formattedUsers, messages: formattedMessages });
  } catch (error) {
    const err = error as Error;
    console.error("Fetch DB Error:", err);
    return NextResponse.json({ error: err.message }, { status: 500 });
  }
}
