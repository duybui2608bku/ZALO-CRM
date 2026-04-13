import { NextResponse } from "next/server";
import { getZaloClient } from "@/app/lib/zalo";

export async function POST(req: Request) {
  const api = getZaloClient();
  const { to, text } = await req.json();
  let res0, res1;
  try { res0 = await api.sendMessage({ msg: text }, to, 0); } catch(e:any) { res0 = {error: e.message}; }
  try { res1 = await api.sendMessage({ msg: text }, to, 1); } catch(e:any) { res1 = {error: e.message}; }
  return NextResponse.json({ testTarget: to, asUser: res0, asGroup: res1 });
}
