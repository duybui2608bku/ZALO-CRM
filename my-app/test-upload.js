import fs from 'fs';
async function test() {
  if (!fs.existsSync('public/qr.png')) {
     console.log("No qr.png found. Taking a dummy buffer...");
     const dummy = new Uint8Array(200);
     const blob = new Blob([dummy], { type: "image/png" });
     const formData = new FormData();
     formData.append("server", "1");
     formData.append("images[]", blob, "test.png");
     const res = await fetch("https://cfig.ibytecdn.org/upload", { method: "POST", body: formData });
     console.log("Response:", await res.text());
     return;
  }
  const fileBuffer = fs.readFileSync('public/qr.png');
  const blob = new Blob([new Uint8Array(fileBuffer)], { type: "image/png" });
  const formData = new FormData();
  formData.append("server", "1");
  formData.append("images[]", blob, "test.png");
  try {
    const res = await fetch("https://cfig.ibytecdn.org/upload", { method: "POST", body: formData });
    const text = await res.text();
    console.log("Response:", text);
  } catch(e) { console.log("Error:", e); }
}
test();
