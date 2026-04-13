"use client";

import React, { useState } from "react";

// Types
type Message = {
  id: string;
  senderId: string;
  senderName?: string;
  text: string;
  timestamp: string;
  isMe: boolean;
};

type User = {
  id: string;
  name: string;
  avatar: string;
  uid: string;
  status: string;
  lastActive: string;
};

// Mock Data
const MOCK_USERS: User[] = [
  { id: "u1", name: "Nhựa Việt Tiến", avatar: "https://ui-avatars.com/api/?name=Nhựa+Việt+Tiến&background=random", uid: "0132849201", status: "Business", lastActive: "9 phút" },
  { id: "u2", name: "Zalo", avatar: "https://ui-avatars.com/api/?name=Zalo&background=0068ff&color=fff", uid: "ZALO_SYSTEM", status: "System", lastActive: "10 phút" },
  { id: "u3", name: "Nhật Duy", avatar: "https://ui-avatars.com/api/?name=Nhật+Duy&background=random", uid: "0912233445", status: "Offline", lastActive: "23 giờ" },
  { id: "u4", name: "My Documents", avatar: "https://ui-avatars.com/api/?name=My+Documents&background=random", uid: "MY_DOCS", status: "Offline", lastActive: "Hôm qua" },
  { id: "u5", name: "Diệu Nguyễn", avatar: "https://ui-avatars.com/api/?name=Diệu+Nguyễn&background=random", uid: "0998877665", status: "Offline", lastActive: "5 ngày" },
];

const INITIAL_MESSAGES: Record<string, Message[]> = {
  "u1": [
    { id: "m1", senderId: "u1", text: "Ngôn ngữ tự nhiên, các mô hình này được huấn luyện trên khối lượng dữ liệu lớn.", timestamp: "01:25", isMe: false },
    { id: "m2", senderId: "me", text: "Bạn có thể làm các tác nhân trên máy tính ko", timestamp: "01:26", isMe: true },
    { id: "m3", senderId: "u1", text: "Tôi không thể thực hiện các tác nhân trên máy tính của bạn.", timestamp: "01:26", isMe: false },
    { id: "m4", senderId: "me", text: "Bạn là model ai thông thường không có khả năng Agent phải ko", timestamp: "01:26", isMe: true },
    { id: "m5", senderId: "u1", text: "Tôi là trợ lý thông minh có khả năng xử lý nhiều tác vụ phức tạp.", timestamp: "01:27", isMe: false },
    { id: "m6", senderId: "u1", text: "Nếu bạn cần hỗ trợ hoặc có câu hỏi nào, hãy cho tôi biết!", timestamp: "01:28", isMe: false },
  ],
  "u2": [
    { id: "m7", senderId: "u2", text: "Đăng nhập Zalo trên máy tính thành công.", timestamp: "12:00", isMe: false },
  ],
};

export default function ChatUI() {
  const [users, setUsers] = useState<User[]>(MOCK_USERS);
  const [selectedUser, setSelectedUser] = useState<User>(MOCK_USERS[0]);
  const [messages, setMessages] = useState<Record<string, Message[]>>(INITIAL_MESSAGES);
  const [inputText, setInputText] = useState("");
  const messagesEndRef = React.useRef<HTMLDivElement>(null);

  // Scroll to bottom
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  React.useEffect(() => {
    scrollToBottom();
  }, [messages, selectedUser]);

  // Load chat history and contacts from DB
  React.useEffect(() => {
    fetch("/api/conversations")
      .then(res => res.json())
      .then(data => {
        if (data.success) {
          if (data.users && data.users.length > 0) {
            setUsers(data.users);
            setSelectedUser(data.users[0]);
            
            // Auto fetch real profiles for DB users with fallback avatars/names
            data.users.forEach((u: User) => {
              if (u.avatar.includes('ui-avatars.com') || u.name.startsWith('Contact') || u.name.startsWith('Gửi đến:')) {
                  fetch(`/api/users?id=${u.uid}`)
                    .then(r => r.json())
                    .then(profile => {
                       if (profile.success && profile.user) {
                           setUsers(prev => {
                               const newArr = [...prev];
                               const idx = newArr.findIndex(x => x.uid === u.uid);
                               if (idx !== -1) {
                                   newArr[idx] = { ...newArr[idx], name: profile.user.name, avatar: profile.user.avatar };
                               }
                               return newArr;
                           });
                           setSelectedUser(prevSel => 
                               prevSel?.uid === u.uid 
                                 ? { ...prevSel, name: profile.user.name, avatar: profile.user.avatar } 
                                 : prevSel
                           );
                       }
                    }).catch(console.error);
              }
            });
          }
          if (data.messages && Object.keys(data.messages).length > 0) {
            setMessages(prev => {
              const formattedMsgs: Record<string, Message[]> = {};
              for (const threadId in data.messages) {
                formattedMsgs[`u_${threadId}`] = data.messages[threadId];
              }
              // Override mock with DB ones where overlapping
              return { ...prev, ...formattedMsgs };
            });
          }
        }
      })
      .catch(console.error);
  }, []);

  const usersRef = React.useRef<User[]>(users);
  React.useEffect(() => {
    usersRef.current = users;
  }, [users]);

  // Real-time EventSource listener
  React.useEffect(() => {
    const eventSource = new EventSource("/api/stream");

    eventSource.onmessage = (event) => {
      try {
        const rawBody = JSON.parse(event.data);
        // Assuming rawBody matches UserMessage | GroupMessage from zca-js
        if (rawBody && rawBody.data && typeof rawBody.data.content === 'string') {
          const threadId = rawBody.threadId;
          const msgText = rawBody.data.content;
          const isSelf = rawBody.isSelf;
          const timestamp = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
          
          setMessages((prev) => {
            // Find user id by uid
            let user = usersRef.current.find(u => u.uid === threadId);
            
            // Nếu người nhắn chưa có trong danh sách mock, tự động thêm mới vào!
            if (!user) {
                const displayName = rawBody.data?.dName || `Khách (Đang tải...)`;
                user = {
                    id: `u_new_${Date.now()}`,
                    name: displayName,
                    avatar: `https://ui-avatars.com/api/?name=${encodeURIComponent(displayName)}&background=random`,
                    uid: threadId,
                    status: "Online",
                    lastActive: "Vừa xong"
                };
                
                // Cập nhật state list user
                setUsers(prevUsers => [user as User, ...prevUsers]);

                // Asynchronously fetch real user name
                fetch(`/api/users?id=${threadId}`)
                  .then(r => r.json())
                  .then(data => {
                     if (data.success && data.user) {
                         setUsers(prevUsers => {
                             const idx = prevUsers.findIndex(u => u.uid === threadId);
                             if (idx === -1) return prevUsers;
                             const newArray = [...prevUsers];
                             newArray[idx] = {
                                 ...newArray[idx],
                                 name: data.user.name,
                                 avatar: data.user.avatar,
                             };
                             return newArray;
                         });
                         // Update selectedUser if needed, using functional update avoids stale closure if possible,
                         // but here we can just update selectedUser if it matches
                         setSelectedUser(prevSelected => 
                             prevSelected?.uid === threadId 
                               ? { ...prevSelected, name: data.user.name, avatar: data.user.avatar } 
                               : prevSelected
                         );
                     }
                  }).catch(console.error);
            }

            const incomingMessage: Message = {
              id: Date.now().toString(),
              senderId: isSelf ? "me" : user.id,
              senderName: rawBody.data?.dName,
              text: msgText,
              timestamp,
              isMe: isSelf || false,
            };
            const userMsgs = prev[user.id] || [];
            
            // Avoid duplicate message if self by checking if the very last message is the exact same text
            // (Assuming we already added it synchronously)
            if (isSelf && userMsgs.length > 0 && userMsgs[userMsgs.length - 1].text === msgText) {
                return prev;
            }

            return {
              ...prev,
              [user.id]: [...userMsgs, incomingMessage],
            };
          });
        }
      } catch (err) {
        console.error("Parse stream error", err);
      }
    };

    return () => {
      eventSource.close();
    };
  }, []);

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputText.trim()) return;

    const currentText = inputText.trim();
    setInputText("");

    const newMessage: Message = {
      id: Date.now().toString(),
      senderId: "me",
      text: currentText,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      isMe: true,
    };

    setMessages((prev) => {
      const userMsgs = prev[selectedUser.id] || [];
      // Sắp xếp tin cũ lên trên, tin mới xuống dưới
      return {
        ...prev,
        [selectedUser.id]: [...userMsgs, newMessage],
      };
    });

    try {
      const res = await fetch('/api/messages', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          to: selectedUser.uid,
          text: currentText
        })
      });
      const data = await res.json();
      
      // Update the user's mock UID with their real Zalo UID if it was converted
      // so that incoming streaming messages recognize this chat!
      if (data.success && data.threadId && data.threadId !== selectedUser.uid) {
         setUsers(prevUsers => {
             const newArray = [...prevUsers];
             const uIndex = newArray.findIndex(u => u.uid === selectedUser.uid);
             if (uIndex !== -1) {
                 newArray[uIndex] = { ...newArray[uIndex], uid: data.threadId };
             }
             return newArray;
         });
         setSelectedUser(prev => ({ ...prev, uid: data.threadId }));
      }
      
      if (!data.success) {
         alert("Lỗi gửi tin nhắn (Zalo API): " + (data.error || "UID không hợp lệ"));
      }
      
    } catch (err: any) {
      console.error("Failed to send message", err);
      alert("Lỗi không thể gửi tin nhắn: " + err.message);
    }
  };

  const currentMessages = messages[selectedUser.id] || [];
  return (
    <div className="flex h-screen w-full bg-white text-gray-800 font-sans overflow-hidden">
      
      {/* 1. Left Sidebar (Chat List) */}
      <div className="w-[340px] flex-shrink-0 border-r border-gray-200 flex flex-col bg-white overflow-hidden z-10">
        
        {/* Sidebar Header */}
        <div className="h-16 px-4 flex items-center border-b border-gray-200">
          <form className="relative w-full" onSubmit={async (e) => {
              e.preventDefault();
              const target = e.target as HTMLFormElement;
              const term = (target.elements[0] as HTMLInputElement).value.trim();
              if (/^(84|0)(3|5|7|8|9)\d{8}$/.test(term) || /^\d{5,30}$/.test(term)) {
                  try {
                      const res = await fetch(`/api/users?id=${term}`);
                      const data = await res.json();
                      if (data.success && data.user) {
                          const newUser: User = {
                              id: `u_${data.user.uid}`,
                              name: data.user.name,
                              avatar: data.user.avatar,
                              uid: data.user.uid,
                              status: "Online",
                              lastActive: "Mới tìm"
                          };
                          
                          setUsers(prev => {
                              const existing = prev.find(u => u.uid === newUser.uid);
                              if (existing) {
                                  setSelectedUser(existing);
                                  return prev;
                              }
                              setSelectedUser(newUser);
                              return [newUser, ...prev];
                          });
                          (target.elements[0] as HTMLInputElement).value = '';
                      } else {
                          alert(`Lỗi tìm kiếm: ${data.error || 'UID/SĐT không có thực trên Zalo'}`);
                      }
                  } catch (err) {
                      console.error(err);
                      alert("Lỗi khi kết nối API để tìm UID/SĐT");
                  }
              } else {
                  alert("Vui lòng nhập UID Zalo hợp lệ hoặc SĐT!");
              }
          }}>
            <input 
              type="text" 
              placeholder="Nhập SĐT / UID + Enter để tạo Chat" 
              className="w-full bg-gray-100 text-[13px] py-1.5 pl-8 pr-3 rounded-md border-none focus:ring-1 focus:ring-blue-500 outline-none"
            />
            <svg className="w-4 h-4 text-gray-500 absolute left-2.5 top-2" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
            </svg>
          </form>
          <button className="ml-3 p-1 text-gray-500 hover:text-blue-500">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M18 9v3m0 0v3m0-3h3m-3 0h-3m-2-5a4 4 0 11-8 0 4 4 0 018 0zM3 20a6 6 0 0112 0v1H3v-1z"></path></svg>
          </button>
        </div>

        {/* Filter Tabs */}
        <div className="flex items-center space-x-4 px-4 py-2 border-b border-gray-100 text-[13px] font-medium text-gray-500">
          <button className="text-blue-600 border-b-2 border-blue-600 pb-1">Tất cả</button>
          <button className="hover:text-gray-800 pb-1">Chưa đọc</button>
        </div>

        {/* Chat List */}
        <div className="flex-1 overflow-y-auto">
          {users.map((user) => {
            const userMsgs = messages[user.id] || [];
            // Assuming index (length - 1) is the newest message
            const lastMsg = userMsgs[userMsgs.length - 1] ? (userMsgs[userMsgs.length - 1].isMe ? `Bạn: ${userMsgs[userMsgs.length - 1].text}` : userMsgs[userMsgs.length - 1].text) : "Chưa có tin nhắn";
            
            return (
              <div 
                key={user.id} 
                onClick={() => setSelectedUser(user)}
                className={`flex items-start p-3 cursor-pointer transition-colors ${selectedUser.id === user.id ? 'bg-[#e5efff]' : 'hover:bg-gray-50'}`}
              >
                <div className="relative">
                  <img src={user.avatar} alt={user.name} className="w-12 h-12 rounded-full object-cover" />
                  {user.status !== "Offline" && (
                    <div className="absolute bottom-0 right-0 w-3.5 h-3.5 bg-green-500 border-2 border-white rounded-full"></div>
                  )}
                </div>
                <div className="ml-3 flex-1 min-w-0">
                  <div className="flex justify-between items-baseline mb-0.5">
                    <h3 className="font-semibold text-[15px] truncate">{user.name}</h3>
                    <span className="text-xs text-gray-500 flex-shrink-0">{user.lastActive}</span>
                  </div>
                  <p className="text-sm text-gray-600 truncate">{lastMsg}</p>
                </div>
              </div>
            );
          })}
        </div>

        {/* User Account / Logout Button (Bottom Left) */}
        <div className="h-16 px-4 py-2 border-t border-gray-200 flex items-center justify-between bg-gray-50 flex-shrink-0">
          <div className="flex items-center truncate">
            <div className="w-9 h-9 rounded-full bg-[#e5efff] flex items-center justify-center text-[#0068ff] font-bold mr-3 shadow-sm ring-1 ring-blue-100">
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"></path></svg>
            </div>
            <div className="flex flex-col">
              <span className="text-sm font-semibold text-gray-800 truncate select-none leading-tight">Zalo Web</span>
              <span className="text-[11px] text-green-600 font-medium">Đang kết nối</span>
            </div>
          </div>
          <button 
            onClick={async () => {
              if (confirm("Bạn có chắc chắn muốn đăng xuất tài khoản Zalo?")) {
                try {
                  await fetch('/api/auth/logout', { method: 'POST' });
                  // Logout success, redirect to login page for new QR
                  window.location.href = '/login?auto=true';
                } catch (err) {
                  alert("Lỗi khi đăng xuất!");
                }
              }
            }}
            title="Đăng xuất khỏi hệ thống"
            className="p-2 text-gray-500 hover:text-[#ff4d4f] hover:bg-red-50 rounded-xl transition-all duration-200 group"
          >
            <svg className="w-[22px] h-[22px] group-hover:-translate-x-0.5 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"></path>
            </svg>
          </button>
        </div>

      </div>

      {/* 2. Main Chat Area */}
      <div className="flex-1 flex flex-col bg-[#eef0f6] h-full overflow-hidden">
        
        {/* Chat Header */}
        <div className="h-[68px] bg-white border-b border-gray-200 px-5 flex items-center justify-between shadow-sm z-10 shrink-0">
          <div className="flex items-center">
            <img src={selectedUser.avatar} alt={selectedUser.name} className="w-11 h-11 rounded-full object-cover mr-3" />
            <div>
              <h2 className="font-bold text-gray-800 text-[17px] leading-tight">{selectedUser.name}</h2>
              <div className="flex items-center space-x-2 mt-0.5">
                {selectedUser.status === "Business" && (
                  <span className="bg-blue-100 text-blue-600 text-[10px] px-2 py-0.5 rounded uppercase font-bold tracking-wide">Business</span>
                )}
                <span className="text-xs text-gray-500 bg-gray-100 px-1.5 py-0.5 rounded">UID: {selectedUser.uid}</span>
              </div>
            </div>
          </div>
          <div className="flex space-x-4 text-gray-500">
            <button className="hover:text-blue-500"><svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path></svg></button>
            <button className="hover:text-blue-500"><svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"></path></svg></button>
            <button className="hover:text-blue-500"><svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M4 6h16M4 12h16m-7 6h7"></path></svg></button>
          </div>
        </div>

        {/* Messages List - Sorted Oldest at Top, Newest at Bottom */}
        <div className="flex-1 overflow-y-auto px-5 py-6">
          <div className="flex flex-col space-y-4">
            
            {/* 
              Yêu cầu sắp xếp tin cũ hơn lên trên, tin mới xuống dưới.
              This means iterating through currentMessages naturally (since it's appended to end).
            */}

            {currentMessages.map((msg, index) => {
              const isFirstInGroup = index === 0 || currentMessages[index - 1].isMe !== msg.isMe;
              
              return (
                <div key={msg.id} className={`flex ${msg.isMe ? 'justify-end' : 'justify-start'} ${isFirstInGroup ? 'mt-4' : 'mt-1'}`}>
                  
                  {/* Sender Avatar (Only show on left, for received messages) */}
                  {!msg.isMe && (
                    <div className="w-9 h-9 rounded-full overflow-hidden mr-2 flex-shrink-0 self-end mb-1">
                      {isFirstInGroup ? <img src={selectedUser.avatar} alt="Avatar" className="w-full h-full object-cover" /> : null}
                    </div>
                  )}

                  <div className={`flex flex-col ${msg.isMe ? 'items-end' : 'items-start'} max-w-[65%]`}>
                    
                    {/* Message Bubble */}
                    <div className={`px-4 py-2.5 rounded-2xl shadow-sm text-[15px] ${
                      msg.isMe 
                        ? 'bg-blue-100 text-gray-800 rounded-br-sm' 
                        : 'bg-white text-gray-800 rounded-bl-sm border border-gray-100'
                    }`}>
                      <div className="font-semibold text-xs text-blue-600 mb-1">{msg.isMe ? "Bạn" : (msg.senderName || selectedUser.name)}</div>
                      <div className="whitespace-pre-wrap">{msg.text}</div>
                    </div>
                    
                    {/* Timestamp */}
                    <span className="text-[11px] text-gray-500 mt-1 pl-1 pr-1">{msg.timestamp}</span>
                    
                  </div>
                </div>
              );
            })}
            
            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* Input Area */}
        <div className="bg-white px-4 py-3 border-t border-gray-200">
          <form onSubmit={handleSendMessage} className="flex items-center items-end bg-gray-50 rounded-xl border border-gray-300 px-3 pl-4">
            <button type="button" className="text-gray-500 hover:text-blue-500 py-3 pr-2 shrink-0">
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M14.828 14.828a4 4 0 01-5.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>
            </button>
            <button type="button" className="text-gray-500 hover:text-blue-500 py-3 pr-2 shrink-0">
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13"></path></svg>
            </button>
            
            <input 
              type="text" 
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder={`Nhập @, tin nhắn tới ${selectedUser.name}`} 
              className="flex-1 bg-transparent border-none py-3 px-2 outline-none text-[15px] placeholder-gray-400"
            />
            
            <button type="submit" disabled={!inputText.trim()} className={`py-2 pr-2 shrink-0 transition-colors ${inputText.trim() ? 'text-blue-500' : 'text-gray-400'}`}>
              <svg className="w-6 h-6 transform rotate-90" fill="currentColor" viewBox="0 0 20 20"><path d="M10.894 2.553a1 1 0 00-1.788 0l-7 14a1 1 0 001.169 1.409l5-1.429A1 1 0 009 15.571V11a1 1 0 112 0v4.571a1 1 0 00.725.962l5 1.428a1 1 0 001.17-1.408l-7-14z"></path></svg>
            </button>
          </form>
        </div>

      </div>

    </div>
  );
}
