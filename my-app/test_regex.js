const str = '@[114228478228762083] Bùi Duy Thanh\nDạ sếp.';
const mentionRegex = /@\[(\d+)\]\s+([^\s]+(?:\s+[^\s]+){0,3})/g;
let match = mentionRegex.exec(str);
console.log(match[1]);
console.log(match[2]);
