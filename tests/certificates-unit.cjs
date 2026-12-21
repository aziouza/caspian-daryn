// Node smoke tests for dependency-free logic. Optional CANVAS_MODULE enables PNG/PDF rendering test.
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const code="12345678-1234-4234-8234-123456789abc";
global.window=global;
global.CD_CONFIG={url:"https://test.supabase.co",key:"sb_publishable_test",verificationUrl:"https://example.org/verify/"};
for(const f of ["qr-vendor","core","import","pdf"])vm.runInThisContext(fs.readFileSync("certificates/"+f+".js","utf8"),{filename:f});
(async()=>{
assert(CD.configured());assert.equal(CD.verificationLink(code),"https://example.org/verify/#code="+code);
assert.throws(()=>CD.verificationLink("bad"));
const row={number:"TEST-1",recipient:"Тест Оқушы",kind:"diploma",issuer:"Test",purpose:"Olympiad",achievement:"I",issued_on:"2026-12-21",code};
assert.equal(CD.normalize(row).number,"TEST-1");
assert.throws(()=>CD.normalize({...row,issued_on:"2026-02-30"}));
assert.throws(()=>CD.normalize({...row,kind:"invalid"}));
const input="number,recipient,kind,issuer,purpose,achievement,issued_on\nTEST-1,\"Test, Name\",diploma,Test,Event,I,2026-12-21\n";
const f={name:"test.csv",size:input.length,text:async()=>input};
assert.equal((await CDImport.readFile(f))[0].recipient,"Test, Name");
await assert.rejects(CDImport.readFile({...f,text:async()=>input+input.split("\n")[1]}),/Duplicate/);
global.fetch=async(url,opts)=>{assert.equal(opts.headers.Authorization,"Bearer token");assert.equal(opts.headers.apikey,CD_CONFIG.key);return new Response(null,{status:201})};
assert.equal(await CD.api("/rest/v1/test",{method:"POST",token:"token",body:[row]}),null);
const qr=new QRCode(-1,QRErrorCorrectLevel.M);qr.addData(CD.verificationLink(code));qr.make();assert(qr.getModuleCount()>21);assert(qr.isDark(0,0));
if(process.env.CANVAS_MODULE){
 const {createCanvas}=require(process.env.CANVAS_MODULE);
 global.document={createElement:()=>{let c=createCanvas(1,1);return c}};
 const canvas=CD.qrCanvas(code);assert(canvas.toBuffer("image/png").subarray(0,4).equals(Buffer.from([137,80,78,71])));
 const labels={diploma:"Диплом",issuer:"Берген мекеме",number:"Нөмір",issued_on:"Күні",verify:"Тексеру"};
 const pdf=CDPDF.pdfBlob(CDPDF.render(row,labels));const bytes=Buffer.from(await pdf.arrayBuffer());assert(bytes.subarray(0,8).toString()==="%PDF-1.4");if(process.env.PDF_TEST_PATH)fs.writeFileSync(process.env.PDF_TEST_PATH,bytes);
}
console.log("PASS: validation, CSV quoting and duplicates, REST empty 201, QR matrix"+(process.env.CANVAS_MODULE?", PNG/PDF generation":""));
})().catch(e=>{console.error(e);process.exit(1);});

