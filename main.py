"""Render the deterministic Day News judging image using only Python stdlib.

On Make.fun/Linux the image is written to /output/entry.png. On Windows, where
/output is not the mounted judging directory, it is written to ./output/entry.png.
"""
from __future__ import annotations

import json
import os
import struct
import zlib
from pathlib import Path

WIDTH = HEIGHT = 960
ROOT = Path(__file__).resolve().parent
OUTPUT = Path("/output/entry.png") if os.name != "nt" else ROOT / "output" / "entry.png"

FONT = {
    " ":(0,0,0,0,0,0,0),"A":(14,17,17,31,17,17,17),"B":(30,17,17,30,17,17,30),
    "C":(14,17,16,16,16,17,14),"D":(30,17,17,17,17,17,30),"E":(31,16,16,30,16,16,31),
    "F":(31,16,16,30,16,16,16),"G":(14,17,16,23,17,17,15),"H":(17,17,17,31,17,17,17),
    "I":(31,4,4,4,4,4,31),"J":(7,2,2,2,18,18,12),"K":(17,18,20,24,20,18,17),
    "L":(16,16,16,16,16,16,31),"M":(17,27,21,21,17,17,17),"N":(17,25,21,19,17,17,17),
    "O":(14,17,17,17,17,17,14),"P":(30,17,17,30,16,16,16),"Q":(14,17,17,17,21,18,13),
    "R":(30,17,17,30,20,18,17),"S":(15,16,16,14,1,1,30),"T":(31,4,4,4,4,4,4),
    "U":(17,17,17,17,17,17,14),"V":(17,17,17,17,17,10,4),"W":(17,17,17,21,21,21,10),
    "X":(17,17,10,4,10,17,17),"Y":(17,17,10,4,4,4,4),"Z":(31,1,2,4,8,16,31),
    "0":(14,17,19,21,25,17,14),"1":(4,12,4,4,4,4,14),"2":(14,17,1,2,4,8,31),
    "3":(30,1,1,14,1,1,30),"4":(2,6,10,18,31,2,2),"5":(31,16,16,30,1,1,30),
    "6":(14,16,16,30,17,17,14),"7":(31,1,2,4,8,8,8),"8":(14,17,17,14,17,17,14),
    "9":(14,17,17,15,1,1,14),"-":(0,0,0,31,0,0,0),"/":(1,2,2,4,8,8,16),
    ".":(0,0,0,0,0,12,12),":":(0,12,12,0,12,12,0),"'":(4,4,0,0,0,0,0),
    ",":(0,0,0,0,4,4,8),"+":(0,4,4,31,4,4,0),"?":(14,17,1,2,4,0,4),
}


class Image:
    def __init__(self, width: int, height: int, color: tuple[int, int, int]) -> None:
        self.w, self.h = width, height
        self.p = bytearray(color * (width * height))

    def pixel(self, x: int, y: int, c: tuple[int, int, int]) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.p[i:i+3] = bytes(c)

    def rect(self, x: int, y: int, w: int, h: int, c: tuple[int, int, int]) -> None:
        for yy in range(max(0,y), min(self.h,y+h)):
            start=(yy*self.w+max(0,x))*3; end=(yy*self.w+min(self.w,x+w))*3
            self.p[start:end] = bytes(c) * ((end-start)//3)

    def line(self, x0:int,y0:int,x1:int,y1:int,c:tuple[int,int,int],thick:int=1) -> None:
        dx=abs(x1-x0); sx=1 if x0<x1 else -1; dy=-abs(y1-y0); sy=1 if y0<y1 else -1; err=dx+dy
        while True:
            self.rect(x0-thick//2,y0-thick//2,thick,thick,c)
            if x0==x1 and y0==y1: break
            e2=2*err
            if e2>=dy: err+=dy; x0+=sx
            if e2<=dx: err+=dx; y0+=sy

    def circle(self,cx:int,cy:int,r:int,c:tuple[int,int,int],fill:bool=True) -> None:
        for y in range(-r,r+1):
            span=int((r*r-y*y)**.5)
            if fill:self.rect(cx-span,cy+y,span*2+1,1,c)
            else:
                self.pixel(cx-span,cy+y,c);self.pixel(cx+span,cy+y,c)

    def text(self, text:str, x:int, y:int, scale:int, c:tuple[int,int,int], spacing:int=1) -> int:
        cursor=x
        for ch in text.upper():
            glyph=FONT.get(ch,FONT["?"])
            for row,bits in enumerate(glyph):
                for col in range(5):
                    if bits & (1 << (4-col)): self.rect(cursor+col*scale,y+row*scale,scale,scale,c)
            cursor += (5+spacing)*scale
        return cursor

    def png(self,path:Path) -> None:
        path.parent.mkdir(parents=True,exist_ok=True)
        raw=b"".join(b"\0"+bytes(self.p[y*self.w*3:(y+1)*self.w*3]) for y in range(self.h))
        def chunk(kind:bytes,data:bytes)->bytes:
            return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
        payload=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",self.w,self.h,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw,9))+chunk(b"IEND",b"")
        path.write_bytes(payload)


def wrap(text: str, width: int) -> list[str]:
    words=text.upper().split(); lines=[]; current=""
    for word in words:
        if current and len(current)+len(word)+1>width: lines.append(current); current=word
        else: current=f"{current} {word}".strip()
    if current:lines.append(current)
    return lines


def draw_globe(im:Image,cx:int,cy:int,r:int) -> None:
    im.circle(cx,cy,r,(180,204,193)); im.circle(cx,cy,r-3,(220,232,225))
    for dy in (-r//2,0,r//2):
        span=int((r*r-dy*dy)**.5); im.line(cx-span,cy+dy,cx+span,cy+dy,(179,202,192))
    for dx in (-r//2,0,r//2):
        span=int((r*r-dx*dx)**.5); im.line(cx+dx,cy-span,cx+dx,cy+span,(179,202,192))
    # Abstract, original block land masses; no copied news graphic.
    land=(181,126,46)
    for x,y,w,h in [(-118,-72,68,32),(-92,-38,42,68),(-18,-68,52,30),(-4,-31,43,73),(36,-70,92,42),(96,46,46,30)]:
        im.rect(cx+x,cy+y,w,h,land)
    for x,y,c in [(-80,-48,(76,201,240)),(-90,22,(255,138,91)),(2,-46,(199,166,255)),(-17,-4,(242,202,82)),(52,-18,(255,95,115)),(99,-26,(102,209,158)),(112,62,(83,167,255))]:
        im.circle(cx+x,cy+y,6,c); im.circle(cx+x,cy+y,2,(255,254,249))


def main() -> None:
    with (ROOT/"data/news/2026-12-06.json").open(encoding="utf-8") as stream: news=json.load(stream)
    im=Image(WIDTH,HEIGHT,(245,243,237)); ink=(24,43,40); muted=(86,105,100); cyan=(166,62,45); red=(182,79,58)
    im.rect(0,0,WIDTH,8,red); im.text("DAY NEWS",48,42,4,ink); im.text("06 DEC 2026 / UTC",650,52,2,muted)
    im.text("GLOBAL",48,116,8,ink); im.text("PULSE",48,182,8,ink)
    im.text("NINE STORIES. SEVEN REGIONS.",52,256,2,cyan)
    draw_globe(im,690,210,150)
    im.line(48,310,912,310,(200,208,198))
    im.text("LEAD",48,346,2,red)
    im.text("TANKER STRUCK",48,382,6,ink); im.text("EAST OF FUJAIRAH",48,434,6,ink)
    for i,line in enumerate(wrap("UKMTO CONFIRMS A PROJECTILE HIT AN ANCHORED TANKER. THE ATTACKER REMAINS UNIDENTIFIED.",55)):
        im.text(line,52,500+i*24,2,muted)
    im.text("SOURCE: UK MARITIME TRADE OPERATIONS",52,578,2,cyan)
    im.line(48,622,912,622,(200,208,198))
    cards=[
        ("NORTH AMERICA","SCHUMER TO LEAVE SENATE",(76,201,240)),
        ("SOUTH AMERICA","MACHADO OIL WARNING REPORTED",(255,138,91)),
        ("EUROPE","MI6 WARNS ON AI RISKS",(199,166,255)),
        ("AFRICA","GAMBIA COUNT PRELIMINARY",(242,202,82)),
        ("ASIA","FUJIAN FIRE KILLS 26",(102,209,158)),
        ("OCEANIA","META REPORTS 1.5M REMOVALS",(83,167,255)),
    ]
    for i,(region,title,color) in enumerate(cards):
        col=i%2; row=i//2; x=48+col*444; y=654+row*82
        im.rect(x,y,418,64,(234,238,230)); im.rect(x,y,6,64,color); im.text(region,x+20,y+10,1,color); im.text(title,x+20,y+32,2,ink)
    im.text("ASSOCIATED PRESS / AXIOS / UKMTO / REUTERS / DAILY NEWS EGYPT",48,915,1,muted)
    im.png(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
