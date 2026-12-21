(function(){
"use strict";
function lines(ctx,text,width){
  const output=[];let line="";
  for(const word of String(text).split(/\s+/)){if(line&&ctx.measureText(line+" "+word).width>width){output.push(line);line="";}
    if(ctx.measureText(word).width>width){for(const c of word){if(ctx.measureText(line+c).width>width){output.push(line);line="";}line+=c;}}
    else line+=(line?" ":"")+word;
  }if(line)output.push(line);return output;
}
function render(row,labels){
  const c=document.createElement("canvas");c.width=2400;c.height=1697;const g=c.getContext("2d");
  g.fillStyle="#fff";g.fillRect(0,0,c.width,c.height);g.strokeStyle="#102a50";g.lineWidth=14;g.strokeRect(56,56,2288,1585);g.strokeStyle="#d6ad50";g.lineWidth=4;g.strokeRect(82,82,2236,1533);
  g.fillStyle="#102a50";g.textAlign="center";g.font="bold 52px Arial";g.fillText("CASPIAN DARYN",1200,205);
  g.fillStyle="#b18429";g.font="bold 94px Arial";g.fillText(labels[row.kind].toUpperCase(),1200,350);
  g.fillStyle="#102a50";
  function textBlock(text,y,size,maxHeight,bold=false,width=1900){let l;do{g.font=(bold?"bold ":"")+size+"px Arial";l=lines(g,text,width);if(l.length*size*1.26<=maxHeight)break;size-=3;}while(size>=25);
    for(const [i,t] of l.entries())g.fillText(t,1200,y+i*size*1.26);return y+l.length*size*1.26;
  }
  textBlock(row.recipient,500,88,245,true);textBlock(row.purpose,820,58,250);textBlock(row.achievement,1085,56,120,true);
  g.textAlign="left";const footer=[labels.issuer+": "+row.issuer,labels.number+": "+row.number,labels.issued_on+": "+row.issued_on];let font=37,footerLines;do{g.font=font+"px Arial";footerLines=footer.flatMap(t=>lines(g,t,1490));if(footerLines.length*font*1.28<=310)break;font-=2;}while(font>=22);let y=1280;for(const line of footerLines){g.fillText(line,180,y);y+=font*1.28;}
  const qr=CD.qrCanvas(row.code,10);g.imageSmoothingEnabled=false;g.drawImage(qr,1905,1200,320,320);g.textAlign="center";g.font="30px Arial";g.fillText(labels.verify,2065,1560);
  return c;
}
function pdfBlob(canvas){
  const jpg=Uint8Array.from(atob(canvas.toDataURL("image/jpeg",.95).split(",")[1]),c=>c.charCodeAt(0));
  const enc=new TextEncoder(),parts=[],offsets=[0];let len=0;function add(x){const b=typeof x==="string"?enc.encode(x):x;parts.push(b);len+=b.length;}
  function obj(n,s){offsets[n]=len;add(n+" 0 obj\n"+s+"\nendobj\n");}
  add("%PDF-1.4\n");obj(1,"<< /Type /Catalog /Pages 2 0 R >>");obj(2,"<< /Type /Pages /Kids [3 0 R] /Count 1 >>");
  obj(3,"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 841.89 595.28] /Resources << /XObject << /Im0 4 0 R >> >> /Contents 5 0 R >>");
  offsets[4]=len;add("4 0 obj\n<< /Type /XObject /Subtype /Image /Width "+canvas.width+" /Height "+canvas.height+" /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length "+jpg.length+" >>\nstream\n");add(jpg);add("\nendstream\nendobj\n");
  const content="q\n841.89 0 0 595.28 0 0 cm\n/Im0 Do\nQ\n";obj(5,"<< /Length "+content.length+" >>\nstream\n"+content+"endstream");
  const xref=len;add("xref\n0 6\n0000000000 65535 f \n");for(let i=1;i<=5;i++)add(String(offsets[i]).padStart(10,"0")+" 00000 n \n");add("trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n"+xref+"\n%%EOF\n");
  return new Blob(parts,{type:"application/pdf"});
}
window.CDPDF={render,pdfBlob,download:(row,labels)=>CD.download(pdfBlob(render(row,labels)),CD.safeName(row.number)+".pdf")};
})();

