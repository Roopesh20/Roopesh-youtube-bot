"""Original scene-specific animation batch. Fail closed when editorial supply ends."""
import math, json, subprocess, wave, sys
from pathlib import Path
from datetime import datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont
from bot import narrator, nursery_music, upload_private

# Each entry has independent narration, artwork and movement.
CONCEPTS=[
("The Sleepy Paper Boat","boat",["A paper boat floats on a quiet blue pond.","The wind becomes gentle, and the boat drifts past a lily pad.","The sky turns pink. Good night, little boat."]),
("The Apple and the Orange","fruit",["A red apple rolls into view.","An orange bounces beside it. Can you name their colors?","Red and orange are different, and both are beautiful."]),
("How a Seed Wakes Up","seed",["A tiny seed rests beneath the soil.","Rain falls and a little root grows down. A green shoot grows up.","Sunshine helps the plant grow. What a wonderful beginning!"]),
("The Lantern Fish Parade","ocean",["Deep under the sea, a little fish notices a distant glow.","A school of lantern fish swims through the dark water.","They pass a coral garden and make a dazzling parade."]),
("Penguin's Silly Slide","ice",["A penguin waddles across the snow.","Whoops! It slides down a snowy hill on its tummy.","It stands up and flaps its wings. What a funny little dance!"]),
("The Clockwork Train","train",["A little train waits at a station.","Its wheels turn as it travels through the hills.","It reaches a bridge, then arrives at a colorful station."]),
("The Rainbow Kite","kite",["A colorful kite waits on a grassy hill.","A gentle breeze lifts it high into the sky.","The kite dances above the clouds, and the day ends with a smile."])
]
def draw_scene(kind, w,h,t,p):
    im=Image.new("RGB",(w,h)); d=ImageDraw.Draw(im)
    palettes={"boat":("#E5B6C8","#78B7CE"),"fruit":("#FFF2CB","#E8B55B"),"seed":("#BEE7F1","#986648"),"ocean":("#174B84","#071E45"),"ice":("#BCE5FC","#F8FAFF"),"train":("#B6E1ED","#90BE78"),"kite":("#96CEF0","#C6E6B0")}
    top,bottom=palettes[kind]
    d.rectangle((0,0,w,h),fill=top);d.rectangle((0,int(h*.65),w,h),fill=bottom)
    def xy(x,y):return (int(w*x),int(h*y))
    def poly(pts,c):d.polygon([xy(x,y) for x,y in pts],fill=c)
    def ell(x,y,rx,ry,c):d.ellipse((*xy(x-rx,y-ry),*xy(x+rx,y+ry)),fill=c)
    def line(pts,c,th=5):d.line([xy(x,y) for x,y in pts],fill=c,width=th)
    def rect(x,y,a,b,c):d.rectangle((*xy(x,y),*xy(a,b)),fill=c)
    if kind=="boat":
        ell(.75,.23,.08,.06,"#FFF2B5")
        for j in range(7):
            x=(j*.19+t*.014)%1;line([(x,.76),(x+.09,.76)],"#C2E8F0",3)
        x=.15+.65*p;y=.69+.012*math.sin(t*2)
        poly([(x-.13,y),(x+.13,y),(x+.07,y+.08),(x-.08,y+.08)],"#FFF9E9")
        poly([(x-.07,y),(x,y-.17),(x+.08,y)],"#F9DC90")
        ell(.85,.85,.09,.024,"#4D9878")
    elif kind=="fruit":
        for x,c in [(.32,"#DC5350"),(.68,"#F7A436")]:
            y=.55-.07*abs(math.sin(t*2+x)) 
            ell(x,y,.16,.13,c);line([(x,y-.12),(x+.015,y-.17)],"#75513C",6);ell(x+.055,y-.15,.05,.02,"#59A36A")
            for a in [-.04,.04]:ell(x+a,y-.02,.012,.009,"#43323A")
            d.arc((*xy(x-.035,y+.005),*xy(x+.035,y+.045)),0,180,fill="#43323A",width=3)
    elif kind=="seed":
        rect(0,.65,1,1,"#9A6849");ell(.5,.76,.06,.027,"#C8A16A")
        if p<.35:
            for j in range(20):
                x=(j*.17)%1;y=(j*.11+t*.3)% .64;line([(x,y),(x-.015,y+.025)],"#639ECA",3)
        q=max(0,min(1,(p-.2)/.65));line([(.5,.76),(.49,.76+.17*q)],"#F3D7A0",7)
        line([(.5,.76),(.5,.76-.36*q)],"#36894D",9)
        if q>.2:
            ell(.44,.76-.29*q,.08*q,.035*q,"#58B766");ell(.56,.76-.35*q,.08*q,.035*q,"#73C975")
        ell(.82,.21,.08,.05,"#FFE282")
    elif kind=="ocean":
        for j in range(9):
            x=(j*.21)%1; y=.93
            line([(x,y),(x-.02,y-.10),(x+.02,y-.19)],["#F17F91","#AD85D8","#F8B77C"][j%3],9)
        for j in range(1+min(5,int(p*9))):
            x=(.15+t*.05+j*.23)%1;y=.36+.065*j+.025*math.sin(t+j)
            ell(x,y,.075,.038,"#FFD68A");poly([(x-.055,y),(x-.13,y-.05),(x-.13,y+.05)],"#F3A65B")
            ell(x+.035,y-.009,.008,.005,"#172A49")
            ell((x+.09)%1,y-.07,.008,.008,"#ACDFF4")
    elif kind=="ice":
        poly([(0,.7),(.25,.33),(.52,.62),(.74,.42),(1,.68),(1,1),(0,1)],"#F4F9FF")
        x=.18+.64*p;y=.48+.19*p
        ell(x,y,.10,.12,"#233B55");ell(x,y+.027,.071,.085,"#FFFFFF")
        ell(x-.034,y-.066,.013,.01,"#FFFFFF");ell(x+.034,y-.066,.013,.01,"#FFFFFF")
        poly([(x-.025,y-.045),(x+.025,y-.045),(x,y-.015)],"#FFB34A")
        ell(x-.055,y+.12,.045,.014,"#FFB34A");ell(x+.055,y+.12,.045,.014,"#FFB34A")
        line([(x-.07,y),(x-.15,y-.025*math.sin(t*5))],"#233B55",12)
        line([(x+.07,y),(x+.15,y+.025*math.sin(t*5))],"#233B55",12)
    elif kind=="train":
        for j in range(4):
            ell(j*.32,.65,.26,.16,"#82B58A")
        line([(0,.80),(1,.80)],"#6C5360",9)
        for j in range(13):line([(j/12,.79),(j/12,.83)],"#8D6C56",4)
        x=.12+.65*p
        rect(x-.12,.61,x+.13,.76,"#E36C5E");rect(x-.10,.51,x+.015,.65,"#396A87")
        rect(x-.08,.54,x-.015,.59,"#E5F6FF");rect(x+.07,.55,x+.10,.62,"#384B61")
        for a in [-.07,.07]:
            ell(x+a,.77,.04,.035,"#3A3A48")
            line([(x+a,.77),(x+a+.032*math.cos(t*5),.77+.025*math.sin(t*5))],"#D5D5DC",3)
        for j in range(3):ell(x+.08-j*.027,.50-j*.05,.025,.014,"#F2F7F9")
    elif kind=="kite":
        x=.5+.22*math.sin(t*.45);y=.52-.22*p
        line([(x,y+.15),(x-.05,y+.23),(x+.03,y+.30),(.5,.89)],"#74668C",4)
        for pts,c in [([(x,y-.15),(x-.13,y),(x,y)],"#F57876"),([(x,y-.15),(x+.13,y),(x,y)],"#FFD466"),([(x,y),(x-.13,y),(x,y+.15)],"#65BA9C"),([(x,y),(x+.13,y),(x,y+.15)],"#8E91DF")]:poly(pts,c)
        for j in range(3):ell((j*.36+t*.01)%1,.19,.09,.025,"#F7FAFF")
    return im
LONG_STORIES={
"ocean":[
"Deep beneath the waves, a little lantern fish named Luma wakes up. The water is blue and quiet. Luma sees a tiny flash in the distance. What could it be?",
"Another lantern fish swims closer. Its light shines like a little lamp. Lantern fish have special light producing organs. Luma follows the glowing fish through the water. More lights appear, one by one.",
"The fish swim above a coral garden. The coral has many wonderful shapes. Luma watches the fish move together, turning gently to avoid bumping into each other. The ocean is full of amazing living things.",
"Now the lantern fish swim into deeper water. Sunlight does not reach very far down here. Their little lights stand out in the darkness. Can you spot the glowing fish as they pass by?",
"At last Luma returns to the coral garden. The whole school of fish gathers for one last beautiful parade. What a wonderful ocean adventure. Remember, our oceans are home to many creatures, and we can help keep their home clean."
],
"train":[
"A little clockwork train named Tiko waits at the station. The sun is rising above the hills. Tiko has four bright wheels and a shiny blue window. Today is the day for a special trip.",
"The station bell rings. Tiko rolls slowly along the track. The wheels turn round and round. Watch how the wheels move. Round shapes help things roll, while flat shapes can stay still.",
"Outside the window, green hills pass by. Tiko notices clouds floating high in the sky. The track leads toward a bridge. Tiko slows down and follows the rails carefully.",
"Across the bridge, a new station appears in the distance. Tiko can see the colorful platform. The train keeps moving at a steady pace. Soon it reaches the station and gently comes to a stop.",
"What a lovely journey! Tiko rests beside the platform. Think about all the shapes you saw today. The wheels were circles, the windows were rectangles, and the hills were curved. Tomorrow there will be another adventure. Goodbye, little train."
]}
def render_concept(concept,index,out,long_form=False,smoke=False):
    title,kind,lines=concept
    if long_form: lines=LONG_STORIES[kind]
    w,h=(960,540) if long_form else (540,960)
    fps=18
    out.mkdir(exist_ok=True)
    audio=out/f"voice-{index}.wav";music=out/f"music-{index}.wav";dest=out/f"new-{index}.mp4"
    with wave.open(str(audio),"wb") as wav:narrator().synthesize_wav(" ".join(lines),wav)
    with wave.open(str(audio)) as wav: spoken=wav.getnframes()/wav.getframerate()
    duration=3 if smoke else max(22,math.ceil(spoken)+2)
    if long_form and not smoke:duration=max(60,duration)
    nursery_music(music,duration,index)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r",str(fps),"-i","-","-i",str(audio),"-i",str(music),"-filter_complex","[1:a]highpass=f=80,apad[v];[2:a]lowpass=f=2300,volume=0.12[m];[v][m]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.85:level=false[a]","-map","0:v","-map","[a]","-t",str(duration),"-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",str(dest)]
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",32 if long_form else 29)
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(duration*fps):
            t=i/fps;progress=i/max(1,duration*fps-1)
            im=draw_scene(kind,w,h,t,progress);d=ImageDraw.Draw(im)
            d.text((w/2,h*.09),title,font=font,anchor="mm",fill="white",stroke_width=2,stroke_fill="#28364A")
            p.stdin.write(im.tobytes())
    finally:p.stdin.close()
    if p.wait()!=0:raise RuntimeError("Encoding failed")
    audio.unlink();music.unlink()
    meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(dest)]))
    assert {s["codec_type"] for s in meta["streams"]}>={"video","audio"}
    assert float(meta["format"]["duration"])>=duration-1
    print("Verified media:",title,kind,w,h,duration,flush=True)
    return dest
def main():
    smoke="--smoke" in sys.argv
    verify="--verify" in sys.argv
    zone=ZoneInfo("Asia/Kolkata")
    now=datetime.now(zone)
    target=now.date()+timedelta(days=1)
    # Explicit recovery of this batch only, on its own publication date.
    if ('--recover-dec06' in sys.argv or '--recover-missed-dec06' in sys.argv) and now.date().isoformat()=='2026-12-06':
        target=now.date()
    # One genuinely new editorial batch only. Never recycle it on subsequent dates.
    if not (smoke or verify) and target.isoformat()!="2026-12-06":
        raise SystemExit("Fresh editorial batch required for "+target.isoformat())
    assert len({c[0] for c in CONCEPTS})==len({c[1] for c in CONCEPTS})==7
    for index,(hour,concept) in enumerate(zip((0,6,9,12,15,18,21),CONCEPTS),1):
        if '--recover-missed-dec06' in sys.argv and index!=1: continue
        long_form=hour in (12,18)
        dest=render_concept(concept,index,Path("output"),long_form,smoke)
        if not (smoke or verify):
            publish=datetime.combine(target,time(hour),zone).astimezone(timezone.utc)
            if '--recover-missed-dec06' in sys.argv:
                if index==1 and target.isoformat()=='2026-12-06' and publish<datetime.now(timezone.utc):
                    upload_private(dest,(concept[0],),long_form=long_form,public_now=True)
            else:
                upload_private(dest,(concept[0],),publish,long_form=long_form)
        dest.unlink()
if __name__=="__main__":main()
