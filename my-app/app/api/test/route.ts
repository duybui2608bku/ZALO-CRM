import { NextResponse } from "next/server";
import { getZaloClient } from "@/app/lib/zalo";

export async function GET() {
  const api = getZaloClient();
  if (!api) return NextResponse.json({ error: "no api" });
  
  try {
     const uid = api.listener?.ctx?.uid || api.ctx?.uid;
     // Send a message to my friend to trigger selfListen
     const res = await api.sendMessage({ msg: "Trigger event!" }, "8261292570030130440");
     return NextResponse.json({ success: true, uid, res });
  } catch (err: any) {
     return NextResponse.json({ error: err.message, stack: err.stack });
  }
}
