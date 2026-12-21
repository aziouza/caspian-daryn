import io
from pathlib import Path
from PIL import Image, ImageDraw
from reportlab.graphics.barcode.qrencoder import QRCode,QRErrorCorrectLevel
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4,landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor

def qr_image(url):
    qr=QRCode(None,QRErrorCorrectLevel.M)
    qr.addData(url)
    qr.make()
    cells=qr.modules
    n=len(cells); scale=8; quiet=4
    im=Image.new('RGB',((n+quiet*2)*scale,)*2,'white')
    draw=ImageDraw.Draw(im)
    for y,row in enumerate(cells):
        for x,dark in enumerate(row):
            if dark:
                a=(x+quiet)*scale; b=(y+quiet)*scale
                draw.rectangle((a,b,a+scale-1,b+scale-1),fill='black')
    out=io.BytesIO(); im.save(out,format='PNG'); return out.getvalue()

def pdf_document(row,url,font_dir):
    font_dir=Path(font_dir)
    pdfmetrics.registerFont(TTFont('Plex',str(font_dir/'IBM-Plex-Sans-Regular.ttf')))
    pdfmetrics.registerFont(TTFont('PlexBold',str(font_dir/'IBM-Plex-Sans-Bold.ttf')))
    out=io.BytesIO(); w,h=landscape(A4); c=canvas.Canvas(out,pagesize=(w,h))
    c.setTitle('Caspian Daryn certificate')
    c.setFillColor(HexColor('#f7f8fc')); c.rect(0,0,w,h,fill=1,stroke=0)
    c.setStrokeColor(HexColor('#b18a45')); c.setLineWidth(2); c.rect(24,24,w-48,h-48)
    c.setFillColor(HexColor('#19354e'))
    def line(value,y,maxsize=22,font='Plex',width=650):
        text=str(value); size=maxsize
        while size>10 and pdfmetrics.stringWidth(text,font,size)>width: size-=1
        c.setFont(font,size)
        # Wrap unusually long content; never extend outside certificate.
        words=text.split(); lines=[]; current=''
        for word in words:
            if pdfmetrics.stringWidth(word,font,size)>width:
                raise ValueError('Individual word too long for PDF')
            trial=(current+' '+word).strip()
            if current and pdfmetrics.stringWidth(trial,font,size)>width:
                lines.append(current); current=word
            else: current=trial
        if current: lines.append(current)
        for i,x in enumerate(lines): c.drawCentredString(w/2,y-i*(size+3),x)
        return y-len(lines)*(size+3)
    line(row['issuer'],h-75,24,'PlexBold')
    line('ДИПЛОМ' if row['kind']=='diploma' else 'СЕРТИФИКАТ',h-132,44,'PlexBold')
    line(row['recipient'],h-215,31,'PlexBold')
    y=line(row['purpose'],h-276,19)
    if row['achievement']:line(row['achievement'],y-12,17)
    c.setFont('Plex',12); c.drawString(55,95,'№ '+row['number']); c.drawString(55,75,row['issued_on'])
    c.drawImage(ImageReader(io.BytesIO(qr_image(url))),w-160,42,110,110)
    c.showPage();c.save();return out.getvalue()
