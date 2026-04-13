import { NextResponse } from 'next/server';
import { Zalo } from 'zca-js';
import path from 'path';
import fs from 'fs';
import { getZaloClient, setZaloClient, isUserAuthenticated } from '@/app/lib/zalo';
import sharp from 'sharp';
import sizeOf from 'image-size';

async function imageMetadataGetter(filePath: string) {
    let data;
    if (filePath.startsWith('http://') || filePath.startsWith('https://')) {
        const res = await fetch(filePath);
        const arrayBuffer = await res.arrayBuffer();
        data = Buffer.from(arrayBuffer);
    } else {
        data = await fs.promises.readFile(filePath);
    }
    const dimensions = sizeOf(data);
    return {
        height: dimensions.height,
        width: dimensions.width,
        size: data.length,
    };
}

export async function POST() {
  if (isUserAuthenticated()) {
     return NextResponse.json({ success: true, message: 'Already logged in' });
  }
  
  if (getZaloClient()) {
     // A login attempt is already in progress.
     // Instead of returning immediate success, we wait for the authentication to complete.
     let checks = 0;
     while (!isUserAuthenticated() && checks < 60) {
        await new Promise(r => setTimeout(r, 1000));
        checks++;
     }
     if (isUserAuthenticated()) {
         return NextResponse.json({ success: true, message: 'Login successful' });
     } else {
         return NextResponse.json({ success: false, error: 'Hết thời gian chờ đăng nhập (hoặc phiên đăng nhập trước đó bị kẹt).' }, { status: 408 });
     }
  }
  
  try {
    const zalo = new Zalo({ selfListen: true, checkUpdate: true, logging: true, imageMetadataGetter });
    
    // Store the initializing client
    setZaloClient(zalo, false);
    
    const publicDir = path.join(process.cwd(), 'public');
    if (!fs.existsSync(publicDir)) {
      fs.mkdirSync(publicDir, { recursive: true });
    }
    const qrPath = path.join(publicDir, 'qr.png');
    
    const api = await zalo.loginQR({
      qrPath: qrPath
    });
    
    // Login completes upon user QR scan
    setZaloClient(api, true);
    api.listener.start();
    
    return NextResponse.json({ success: true, message: 'Login successful' });
  } catch (error: any) {
    setZaloClient(null, false);
    return NextResponse.json({ success: false, error: error.message }, { status: 500 });
  }
}
