const { Zalo } = require('zca-js');
const fs = require('fs');

async function test() {
  const credentialsText = fs.readFileSync('cookies.json', 'utf8');
  const credentials = JSON.parse(credentialsText);
  
  const client = new Zalo(credentials);
  await client.login();
  
  // Try to get my own ID or a random user ID
  // Wait, or we can just try a phone first to get UID:
  const phoneRes = await client.getMultiUsersByPhones(['0915124192']); // random phone
  const uid = Object.values(phoneRes)[0]?.uid || client.getOwnId()?.toString();
  
  console.log("Testing with UID:", uid);
  if (uid) {
    const info = await client.getUserInfo(uid);
    console.log(JSON.stringify(info, null, 2));
  }
}

test().catch(console.error);
