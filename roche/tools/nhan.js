const path=require('path');const N=require(path.join(__dirname,'..','tags.js'));const fs=require('fs');
const inp=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const out={};
for(const k in inp)out[k]=N.nhan(inp[k]);
fs.writeFileSync(process.argv[3],JSON.stringify(out));
