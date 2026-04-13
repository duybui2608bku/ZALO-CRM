import { NextResponse } from "next/server";
import { getZaloClient, setZaloClient } from "@/app/lib/zalo";

export async function POST() {
  try {
    const api = getZaloClient();
    
    // Stop the listener if it exists to avoid memory leaks
    if (api && api.listener && typeof api.listener.stop === 'function') {
      try {
        api.listener.stop();
      } catch (err) {
        console.warn("Failed to stop Zalo listener on logout", err);
      }
    }
    
    // Clear global store
    setZaloClient(null, false);
    
    return NextResponse.json({ success: true, message: "Logged out successfully" });
  } catch (error: any) {
    return NextResponse.json({ success: false, error: error.message }, { status: 500 });
  }
}
