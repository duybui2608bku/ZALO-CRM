import { NextResponse } from "next/server";
import { getZaloClient, isUserAuthenticated } from "@/app/lib/zalo";
import { getDb } from "@/app/lib/db";

export async function GET(req: Request) {
  if (!isUserAuthenticated()) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const api = getZaloClient();
  if (!api || !api.getUserInfo) {
    return NextResponse.json({ error: "Client not ready" }, { status: 404 });
  }

  const { searchParams } = new URL(req.url);
  const id = searchParams.get('id');

  if (!id) {
    return NextResponse.json({ error: "Missing id" }, { status: 400 });
  }

  try {
    let uid = id;
    let name = `User ${id}`;
    let avatar = `https://ui-avatars.com/api/?name=${id}&background=random`;

    const isPhoneNumber = /^(84|0)(3|5|7|8|9)\d{8}$/.test(id);
    if (isPhoneNumber) {
       const users = await api.getMultiUsersByPhones([id]);
       const modifiedPhone = id.startsWith('0') ? '84' + id.slice(1) : id;
       const foundUser = users && (users[modifiedPhone] || users[id] || Object.values(users)[0]);
       if (foundUser && foundUser.uid) {
           uid = foundUser.uid;
           name = foundUser.dpn || foundUser.zaloName || foundUser.displayName || foundUser.display_name || foundUser.name || name;
           avatar = foundUser.avatar || avatar;
       } else {
           return NextResponse.json({ success: false, error: "Số điện thoại không tồn tại trên Zalo." }, { status: 404 });
       }
    } else {
       // Assume it's a UID
       let infoResponse;
       let isUserFetchSuccess = false;
       try {
           infoResponse = await api.getUserInfo(id);
           isUserFetchSuccess = true;
       } catch (e: any) {
           // Lỗi 112 thường là do đây là Group ID, không phải User ID
           isUserFetchSuccess = false;
       }

       if (isUserFetchSuccess && infoResponse) {
           const profiles = infoResponse?.changed_profiles || {};
           const userProfile = profiles[id] || profiles[`${id}_0`] || Object.values(profiles)[0];
           
           if (userProfile) {
               name = userProfile.displayName || userProfile.zaloName || userProfile.name || name;
               avatar = userProfile.avatar || avatar;
           } else {
               const unchangedProfiles = infoResponse?.unchanged_profiles || {};
               const ucProfile = unchangedProfiles[id] || unchangedProfiles[`${id}_0`] || Object.values(unchangedProfiles)[0];
               if (ucProfile) {
                   const uc = ucProfile as Record<string, any>;
                   name = uc.displayName || uc.zaloName || uc.name || name;
                   avatar = uc.avatar || avatar;
               } else {
                   isUserFetchSuccess = false;
               }
           }
       }
       
       if (!isUserFetchSuccess) {
           // Thử tìm theo nhóm (Group)
           if (api.getGroupInfo) {
               try {
                   const groupRes = await api.getGroupInfo(id);
                   const groupInfo = groupRes?.gridInfoMap ? groupRes.gridInfoMap[id] : null;
                   if (groupInfo) {
                       name = groupInfo.name || groupInfo.groupName || `Nhóm ${id}`;
                       avatar = groupInfo.avatar || groupInfo.fullAvatar || avatar;
                   } else {
                       throw new Error("Not a group");
                   }
               } catch (groupInfoErr) {
                   return NextResponse.json({ success: false, error: "UID/Group ID không tồn tại trên Zalo." }, { status: 404 });
               }
           } else {
               return NextResponse.json({ success: false, error: "UID không tồn tại trên Zalo." }, { status: 404 });
           }
       }
    }

// Update DB threads table async if it exists
try {
  const db = await getDb();
  await db.run(
    "UPDATE threads SET name = ?, avatar = ? WHERE id = ?",
    [name, avatar, uid]
  );
} catch (dbErr) {
  console.error("Failed to update thread in db:", dbErr);
}

return NextResponse.json({ success: true, user: { uid, name, avatar } });
} catch (error) {
const err = error as Error;
console.error("Zalo GetUserInfo Error:", err);
return NextResponse.json({ error: err.message }, { status: 500 });
}
}
