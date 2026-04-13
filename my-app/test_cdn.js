const fs = require('fs');
async function run() {
    try {
        const fileBuffer = fs.readFileSync('/Users/thanhtoan/Documents/THANH-TEST/agentscope/screenshots/screenshot_1774771079.png');
        const formData = new FormData();
        formData.append("server", "server_1");
        formData.append("images[]", new Blob([fileBuffer]), "qr.png");
        
        console.log("Sending to cfig.ibytecdn.org...");
        const res = await fetch("https://cfig.ibytecdn.org/upload", {
            method: "POST",
            body: formData
        });
        
        const text = await res.text();
        console.log("HTTP Status:", res.status);
        console.log("Response Body:", text);
    } catch(e) {
        console.error("Fetch Exception:", e);
    }
}
run();
