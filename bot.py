import argparse, json, math, os, subprocess, wave
from pathlib import Path
from google.auth.transport.requests import Request
from google.auth.exceptions import RefreshError
from googleapiclient.errors import HttpError
from PIL import Image, ImageDraw, ImageFont
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

CHANNEL = "UCWnz2wL4C4fr0H7gcNBaHzg"
W,H,FPS = 720,1280,24
STORIES = [
 ("Ellie Shares a Leaf", "elephant", "rabbit", "A little rabbit gets caught in the rain.", "Ellie holds a giant leaf above both friends.", "Kindness makes rainy days brighter.", "rain"),
 ("Milo Finds a Friend", "monkey", "bird", "A little bird cannot reach a berry.", "Milo bends a branch so the bird can reach.", "Helping is a wonderful way to make friends.", "berry"),
 ("Leo Helps a Turtle", "lion", "turtle", "A turtle stops beside a little stream.", "Leo rolls a flat stone into a safe crossing.", "Good friends help each other.", "stream"),
]
def font(n):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",n)
def animal(d,x,y,kind,scale=1):
    def e(a,b,c,f,col): d.ellipse((x+a*scale,y+b*scale,x+c*scale,y+f*scale),fill=col)
    def p(points,col): d.polygon([(x+a*scale,y+b*scale) for a,b in points],fill=col)
    colors={"elephant":"#93b8d5","rabbit":"#fff2e3","monkey":"#a76c46","bird":"#ffe276","lion":"#e9a34d","turtle":"#77bd83"}
    c=colors[kind]
    e(-58,-12,58,90,c)
    e(-44,65,-9,105,c);e(9,65,44,105,c)
    if kind=="rabbit":
        e(-37,-132,-8,-42,c);e(8,-132,37,-42,c)
        e(-29,-121,-15,-55,"#f3a9bc");e(15,-121,29,-55,"#f3a9bc")
    elif kind=="elephant":
        e(-85,-74,-17,12,c);e(17,-74,85,12,c)
        e(-71,-60,-29,-2,"#e3b1c8");e(29,-60,71,-2,"#e3b1c8")
    elif kind=="lion": e(-73,-99,73,44,"#b86c39")
    elif kind=="monkey": e(-65,-68,-27,-22,c);e(27,-68,65,-22,c)
    elif kind=="turtle": e(-65,2,65,86,"#427b53")
    e(-49,-83,49,20,c)
    if kind=="monkey":e(-35,-56,35,13,"#f1c99d")
    for a in (-19,19):
        e(a-7,-45,a+7,-29,"#253b40");e(a-3,-43,a+1,-38,"white")
    if kind=="elephant":e(-12,-16,12,58,c);e(0,33,30,55,c)
    elif kind=="bird":p([(-10,-17),(19,-12),(-8,0)],"#e59345")
    else:
        e(-6,-20,6,-10,"#804c50")
        d.arc((x-16*scale,y-15*scale,x+16*scale,y+7*scale),0,180,fill="#804c50",width=max(1,int(3*scale)))
def caption(d,s,y,size):
    f=font(size)
    words=s.split(); lines=[]; line=""
    for word in words:
        test=(line+" "+word).strip()
        if d.textlength(test,font=f)>630 and line:lines.append(line);line=word
        else:line=test
    lines.append(line)
    for i,l in enumerate(lines):
        d.text((W/2,y+i*(size+12)),l,font=f,anchor="mt",fill="#fff",stroke_width=3,stroke_fill="#264c47")
def nursery_music(path,duration,index):
    # Public-domain melodies, synthesized locally; no third-party recordings.
    import numpy as np
    melodies = [
        [60,60,67,67,69,69,67,None,65,65,64,64,62,62,60,None],
        [64,62,60,62,64,64,64,None,62,62,62,None,64,67,67,None],
        [60,62,64,60,60,62,64,60,64,65,67,None,64,65,67,None],
    ]
    rate=22050
    beat=.43
    notes=melodies[(index-1)%len(melodies)]
    samples=np.zeros(int(duration*rate),dtype=np.float64)
    for k in range(math.ceil(duration/beat)):
        start=int(k*beat*rate)
        note=notes[k%len(notes)]
        if note is None: continue
        count=min(int(beat*rate),len(samples)-start)
        if count<=0: break
        t=np.arange(count)/rate
        f=440*2**((note-69)/12)
        env=np.minimum(t/.018,1)*np.exp(-4*t)*np.minimum((count/rate-t)/.04,1)
        samples[start:start+count]+=.48*env*(np.sin(2*np.pi*f*t)+.23*np.sin(4*np.pi*f*t)+.09*np.sin(6*np.pi*f*t))
    fade=min(int(.35*rate),len(samples)//2)
    if fade: samples[-fade:]*=np.linspace(1,0,fade)
    with wave.open(str(path),"wb") as wav:
        wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(rate)
        wav.writeframes((np.clip(samples,-1,1)*32767).astype("<i2").tobytes())
def render(story,index,out):
    title,hero,friend,a,b,c,prop=story
    out.mkdir(exist_ok=True)
    dest=out/f"story-{index}.mp4"
    audio=out/f"voice-{index}.wav"
    subprocess.run(["espeak","-s","140","-w",str(audio),f"{title}. {a} {b} {c}"],check=True)
    with wave.open(str(audio)) as wav: duration=max(17,math.ceil(wav.getnframes()/wav.getframerate())+1)
    music=out/f"music-{index}.wav"
    nursery_music(music,duration,index)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(audio),"-i",str(music),"-filter_complex","[1:a]highpass=f=85,lowpass=f=7000,volume=0.85,apad[voice];[2:a]volume=0.32[bg];[voice][bg]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.9[mix]","-map","0:v","-map","[mix]","-t",str(duration),"-c:v","libx264","-preset","ultrafast","-crf","23","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",str(dest)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(duration*FPS):
            t=i/FPS; beat=min(2,int(t/(duration/3))); q=min(1,max(0,(t-duration/3)/(duration/3)))
            im=Image.new("RGB",(W,H),"#9bd9ed");d=ImageDraw.Draw(im)
            d.ellipse((510,100,660,250),fill="#fff3ae")
            for j in range(5):
                x=j*165-50
                d.rectangle((x+65,410,x+90,970),fill="#977356")
                d.ellipse((x-35,230,x+185,620),fill=["#68b695","#80c5a0"][j%2])
            d.ellipse((-270,690,1000,1600),fill="#b6dc85")
            if prop=="stream":d.ellipse((-100,960,850,1170),fill="#81c8e3")
            x=round(165+125*q); y=830+round(5*math.sin(t*4))
            animal(d,x,y,hero,1.3);animal(d,490,865,friend,0.95)
            if prop=="rain":
                if beat<2:
                    for j in range(48):
                        rx=(j*97+int(t*110))%W;ry=(j*137+int(t*220))%930
                        d.line((rx,ry,rx-8,ry+22),fill="#c3eafa",width=3)
                if beat>=1:d.ellipse((x-75,550,570,665),fill="#3b9b5b");d.line((x+50,630,x+45,748),fill="#377b44",width=10)
            elif prop=="berry":
                d.line((405,650,555,595+100*q),fill="#78583c",width=14)
                d.ellipse((525,580+100*q,550,605+100*q),fill="#df4a68")
            elif beat>=1:d.ellipse((300,970,490,1030),fill="#b6a497")
            caption(d,title,65,48);caption(d,[a,b,c][beat],1080,38)
            proc.stdin.write(im.tobytes())
    finally: proc.stdin.close()
    if proc.wait()!=0:raise RuntimeError("Video encoding failed")
    audio.unlink()
    music.unlink()
    return dest
def upload_private(path,story):
    raw=os.environ.get("YOUTUBE_TOKEN_JSON")
    if not raw:raise RuntimeError("Missing encrypted OAuth token")
    try:
        creds=Credentials.from_authorized_user_info(json.loads(raw), scopes=["https://www.googleapis.com/auth/youtube.upload","https://www.googleapis.com/auth/youtube.readonly"])
        creds.refresh(Request())
    except RefreshError as exc:
        allowed = {"invalid_grant", "invalid_client", "unauthorized_client", "invalid_scope", "access_denied"}
        code = next((v.get("error") for v in exc.args if isinstance(v, dict) and v.get("error") in allowed), "unknown")
        raise RuntimeError("OAuth refresh failed: " + code) from None
    except Exception:
        raise RuntimeError("OAuth credential JSON invalid or incomplete") from None
    yt=build("youtube","v3",credentials=creds,cache_discovery=False)
    print("OAuth refresh successful", flush=True)
    ids=[c["id"] for c in yt.channels().list(part="id",mine=True).execute().get("items",[])]
    if ids!=[CHANNEL]:raise RuntimeError("Wrong channel or missing channel permission")
    print("Target channel verified", flush=True)
    result=yt.videos().insert(part="snippet,status",body={"snippet":{"title":story[0]+" #Shorts","description":"An original animated animal story about kindness and friendship.","categoryId":"1"},"status":{"privacyStatus":"private","selfDeclaredMadeForKids":True}},media_body=MediaFileUpload(str(path),mimetype="video/mp4",resumable=True)).execute()
    print("Private upload ID:",result["id"])
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--private-test",action="store_true")
    args=parser.parse_args()
    for i,story in enumerate(STORIES[:1] if args.private_test else STORIES,1):
        path=render(story,i,Path("output"))
        print("Rendered",path)
        if args.private_test:
            try:
                upload_private(path,story)
            except RuntimeError as exc:
                raise SystemExit(str(exc)) from None
            except HttpError as exc:
                allowed = {"insufficientPermissions", "forbidden", "quotaExceeded", "uploadLimitExceeded", "accessNotConfigured", "youtubeSignupRequired", "invalidCategoryId", "invalidVideoMetadata", "authError", "channelNotFound", "dailyLimitExceeded"}
                try:
                    reasons = [e.get("reason") for e in json.loads(exc.content)["error"].get("errors", [])]
                except Exception:
                    reasons = []
                safe = ",".join(v for v in reasons if v in allowed) or "unknown"
                raise SystemExit(f"YouTube API request failed: HTTP {exc.resp.status}; reason={safe}") from None
            except Exception as exc:
                raise SystemExit("Private upload failed: " + type(exc).__name__) from None
