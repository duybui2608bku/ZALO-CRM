import { NextResponse } from "next/server";
import { getZaloClient } from "@/app/lib/zalo";

export async function GET() {
    const api = getZaloClient();
    if (!api) return NextResponse.json({ error: "No Zalo API initialized" });
    
    // Live patch imageMetadataGetter
    if (api.options) {
        const sizeOfFn = require('image-size');
        api.options.imageMetadataGetter = async (filePath: string) => {
            const fsLib = require('fs');
            const fData = await fsLib.promises.readFile(filePath);
            const dimensions = sizeOfFn(fData);
            return { height: dimensions.height, width: dimensions.width, size: fData.length };
        };
    }

    const realThreadId = "114228478228762083"; // Nhựa Việt Tiến
    const fs = require('fs');
    
    // Find newest screenshot
    const screenshotDir = "/Users/thanhtoan/Documents/THANH-TEST/agentscope/screenshots";
    let testFile = "";
    try {
        const files = fs.readdirSync(screenshotDir).filter((f: string) => f.endsWith('.png')).sort();
        if (files.length > 0) testFile = screenshotDir + "/" + files[files.length - 1];
    } catch(e) {}
    
    if (!testFile || !fs.existsSync(testFile)) {
        return NextResponse.json({ error: "No screenshot found to test", dir: screenshotDir });
    }

    try {
        console.log("🧪 Test: Sending image attachment directly:", testFile);
        const res = await api.sendMessage(
            { msg: "🧪 Test gửi ảnh trực tiếp", attachments: testFile },
            realThreadId,
            0 // ThreadType.User
        );
        console.log("🧪 Test result:", JSON.stringify(res));
        return NextResponse.json({ success: true, res, file: testFile });
    } catch(e: any) {
        console.error("🧪 Test error:", e);
        return NextResponse.json({ 
            success: false, 
            err: e.message, 
            code: e.code, 
            name: e.name,
            stack: e.stack?.split('\n').slice(0, 5)
        });
    }
}
