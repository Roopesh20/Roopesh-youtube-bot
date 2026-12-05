"""One-off original production for December 4 Ohio time only."""
import json, math, subprocess, wave
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont
from bot import narrator, nursery_music, upload_private

TITLE = "Milo Mouse and the Missing Triangle"
LINES = [
    "Oh no! Milo's little toy roof is missing. Can you spot a triangle?",
    "A circle rolls away. A square has four corners. Neither fits the roof!",
    "Here comes Tia with a triangle. Three sides, three corners! Together they finish the little house. Thank you, Tia!"
]
def allowed():
    return datetime.now(ZoneInfo("America/New_York")).date().isoformat() == "2026-12-04"

def main():
    if not allowed():
        raise SystemExit("One-off date expired; no upload")
    out=Path("output");out.mkdir(exist_ok=True)
    voice=narrator()
    pieces=[]; durations=[]
    for k,line in enumerate(LINES):
        path=out/f"milo-{k}.wav"
        with wave.open(str(path),"wb") as f: voice.synthesize_wav(line,f)
        with wave.open(str(path),"rb") as f:
            params=f.getparams(); data=f.readframes(f.getnframes())
            pause=b"\0"*(int(params.framerate*.7)*params.sampwidth*params.nchannels)
            pieces.append(data+pause);durations.append((len(data+pause)/params.sampwidth/params.nchannels)/params.framerate)
    audio=out/"milo-narration.wav"
    with wave.open(str(audio),"wb") as f:
        f.setparams(params);f.writeframes(b"".join(pieces))
    duration=math.ceil(sum(durations))+1
    assert 12<=duration<=55
    music=out/"milo-music.wav";nursery_music(music,duration,2)
    dest=out/"milo-original.mp4";w,h,fps=540,960,20
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r",str(fps),"-i","-","-i",str(audio),"-i",str(music),"-filter_complex","[1:a]highpass=f=80,apad[v];[2:a]volume=0.10[m];[v][m]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.85:level=false[a]","-map","0:v","-map","[a]","-t",str(duration),"-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",str(dest)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",34)
    small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",25)
    def mouse(d,x,y,c,scarf):
        d.ellipse((x-57,y-44,x+57,y+62),fill=c)
        d.ellipse((x-58,y-91,x-9,y-40),fill=c);d.ellipse((x+9,y-91,x+58,y-40),fill=c)
        d.ellipse((x-46,y-78,x-20,y-52),fill="#F6B5BC");d.ellipse((x+20,y-78,x+46,y-52),fill="#F6B5BC")
        d.ellipse((x-24,y-14,x-10,y),fill="#32334D");d.ellipse((x+10,y-14,x+24,y),fill="#32334D")
        d.ellipse((x-8,y+6,x+8,y+16),fill="#A45A74")
        d.arc((x-20,y+12,x+20,y+36),0,180,fill="#32334D",width=3)
        d.rounded_rectangle((x-38,y+46,x+38,y+60),radius=7,fill=scarf)
    try:
        for i in range(duration*fps):
            t=i/fps
            s=0 if t<durations[0] else (1 if t<sum(durations[:2]) else 2)
            local=t-sum(durations[:s])
            im=Image.new("RGB",(w,h),["#FFF0C6","#D8F3E7","#E1E1FF"][s]);d=ImageDraw.Draw(im)
            d.rounded_rectangle((22,45,518,160),radius=26,fill="#FFFFFF")
            d.text((270,82),["MISSING ROOF!","WHICH SHAPE FITS?","THREE SIDES!"][s],font=font,anchor="mm",fill="#353457")
            d.text((270,132),["Milo's little house","Circle or square?","A triangle!"][s],font=small,anchor="mm",fill="#65518A")
            d.rectangle((0,700,540,960),fill="#B9D99C")
            d.rounded_rectangle((190,390,370,615),radius=12,fill="#F2B36A",outline="#A8674C",width=4)
            d.rounded_rectangle((247,490,309,615),radius=8,fill="#87586B")
            d.rectangle((212,425,244,465),fill="#BDEEFF")
            d.rectangle((315,425,347,465),fill="#BDEEFF")
            if s<2:
                for a,b in [((175,390),(270,280)),((270,280),(385,390)),((385,390),(175,390))]:
                    d.line([a,b],fill="#AA8299",width=4)
            else:
                yoff=int(155*max(0,1-local/2))
                d.polygon([(175,390-yoff),(270,280-yoff),(385,390-yoff)],fill="#F47883",outline="#9F536B")
                for x,y in [(175,390-yoff),(270,280-yoff),(385,390-yoff)]:d.ellipse((x-6,y-6,x+6,y+6),fill="#FFF8E7")
            mouse(d,100,705+int(4*math.sin(t*4)),"#9B9BB6","#E46B62")
            if s==1:
                x=int(90+320*min(1,local/2.4));d.ellipse((x-35,205,x+35,275),fill="#65B5D9",outline="#346F9A",width=4)
                d.rounded_rectangle((60,320,120,380),radius=3,fill="#FFCF65",outline="#B78C3D",width=4)
            if s==2:mouse(d,440,705+int(4*math.sin(t*4+1)),"#D7AB9C","#6BA9AA")
            d.text((270,850),["Find the missing shape","Not a circle or square","Kind friends help!"][s],font=small,anchor="mm",fill="#34485A")
            p.stdin.write(im.tobytes())
    finally: p.stdin.close()
    if p.wait()!=0:raise RuntimeError("Video encoding failed")
    m=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(dest)]))
    assert {s["codec_type"] for s in m["streams"]}>={"audio","video"}
    assert 12<=float(m["format"]["duration"])<=56
    print("Verified original media duration:",m["format"]["duration"],flush=True)
    if not allowed():raise SystemExit("One-off date expired; no upload")
    upload_private(dest,(TITLE,),public_now=True)

if __name__=="__main__":main()
