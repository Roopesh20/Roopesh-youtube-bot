import argparse, json, math, os, subprocess, wave
from pathlib import Path
from datetime import datetime, date, time, timedelta, timezone
from zoneinfo import ZoneInfo
from functools import lru_cache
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
DAILY_STORIES = [
 [
  "Ria's Rainy Rescue",
  "elephant",
  "rabbit",
  "Ria hears a rabbit squeak when the rain begins.",
  "She lifts a broad leaf and walks beside her new friend.",
  "A little kindness can make someone feel safe.",
  "rain"
 ],
 [
  "Pip's Berry Gift",
  "monkey",
  "bird",
  "Pip finds a ripe berry while a hungry bird watches.",
  "He lowers the branch so they can share the fruit.",
  "Sharing makes a snack twice as happy.",
  "berry"
 ],
 [
  "Tara's Stepping Stone",
  "lion",
  "turtle",
  "Tara sees a turtle waiting beside a shallow stream.",
  "She gently rolls a flat stone into the water.",
  "Patience helps friends find their way.",
  "stream"
 ],
 [
  "Nila's Little Umbrella",
  "elephant",
  "rabbit",
  "Nila spots a rabbit shivering under a rainy sky.",
  "She holds a leafy umbrella over the rabbit first.",
  "Look after friends when they need you.",
  "rain"
 ],
 [
  "Bobo Waits His Turn",
  "monkey",
  "bird",
  "Bobo and a bird both want a juicy berry.",
  "Bobo lowers the branch and lets the bird choose first.",
  "Taking turns is a happy habit.",
  "berry"
 ],
 [
  "Sunny's Careful Crossing",
  "lion",
  "turtle",
  "Sunny notices a turtle unsure about crossing the stream.",
  "He places a stepping stone and waits nearby.",
  "Never rush a friend who needs time.",
  "stream"
 ],
 [
  "The Leaf for Lulu",
  "elephant",
  "rabbit",
  "Lulu the rabbit is worried about getting wet.",
  "An elephant brings a wide green leaf to shelter her.",
  "Small acts of care can bring big smiles.",
  "rain"
 ],
 [
  "Kiki's Thank You",
  "monkey",
  "bird",
  "Kiki sees a bird looking for an afternoon snack.",
  "She bends a berry branch toward the bird.",
  "A cheerful thank you makes helping even sweeter.",
  "berry"
 ],
 [
  "A Bridge for Timo",
  "lion",
  "turtle",
  "Timo the turtle wants to visit the other bank.",
  "His lion friend rolls a smooth stone into the shallow water.",
  "Working together makes hard things easier.",
  "stream"
 ],
 [
  "Mina Listens",
  "elephant",
  "rabbit",
  "Mina notices a quiet rabbit standing in the rain.",
  "She offers a leaf and stays close to listen.",
  "Being a good friend starts with noticing.",
  "rain"
 ],
 [
  "The Berry Surprise",
  "monkey",
  "bird",
  "A bird chirps sadly beside a high berry branch.",
  "A monkey lowers the fruit within easy reach.",
  "A thoughtful surprise can brighten a day.",
  "berry"
 ],
 [
  "Lenny's Gentle Help",
  "lion",
  "turtle",
  "Lenny sees a turtle pause near a little stream.",
  "He makes a stepping stone without pushing the turtle.",
  "Gentle help is the best kind of help.",
  "stream"
 ],
 [
  "Rainy Day Team",
  "elephant",
  "rabbit",
  "Two friends are caught in a sudden shower.",
  "The elephant lifts a leaf and they shelter together.",
  "Teamwork turns a rainy day into an adventure.",
  "rain"
 ],
 [
  "A Snack for Two",
  "monkey",
  "bird",
  "A monkey spots one berry and a hungry little bird.",
  "He lowers the branch and offers the bird a taste.",
  "There is joy in giving.",
  "berry"
 ],
 [
  "The Patient Lion",
  "lion",
  "turtle",
  "A turtle takes tiny steps toward the stream.",
  "A lion sets a stone in place and waits for his friend.",
  "Everyone learns at their own pace.",
  "stream"
 ],
 [
  "Daisy's Dry Ears",
  "elephant",
  "rabbit",
  "Daisy the rabbit tries to keep her long ears dry.",
  "Her elephant friend stretches a leaf over them both.",
  "Friends can solve little problems together.",
  "rain"
 ],
 [
  "Chirp's Afternoon Treat",
  "monkey",
  "bird",
  "Chirp cannot quite reach a berry above her head.",
  "A monkey gently pulls the branch lower.",
  "Helping someone feels wonderful.",
  "berry"
 ],
 [
  "The Smooth Stone",
  "lion",
  "turtle",
  "A turtle looks for a steady place to cross.",
  "A lion finds a flat stone and rolls it into the shallow stream.",
  "Think carefully before you act.",
  "stream"
 ],
 [
  "A Shelter for Poppy",
  "elephant",
  "rabbit",
  "Poppy sees dark clouds and feels a little nervous.",
  "An elephant lifts a leaf to make a cozy shelter.",
  "Being together can make worries smaller.",
  "rain"
 ],
 [
  "Mango's Kind Choice",
  "monkey",
  "bird",
  "Mango the monkey discovers a berry beside a little bird.",
  "He bends the branch and offers the bird the first bite.",
  "Choosing kindness is always a good idea.",
  "berry"
 ],
 [
  "The Friendly Riverbank",
  "lion",
  "turtle",
  "A turtle waits on the grassy riverbank.",
  "A lion makes a little stepping stone and watches patiently.",
  "Good friends help without rushing.",
  "stream"
 ]
]

@lru_cache(maxsize=1)
def narrator():
    from piper import PiperVoice
    return PiperVoice.load("en_US-ljspeech-medium.onnx")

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
def render(story,index,out,extended=False):
    title,hero,friend,a,b,c,prop=story
    out.mkdir(exist_ok=True)
    dest=out/f"story-{index}.mp4"
    audio=out/f"voice-{index}.wav"
    if extended:
        extra={
          "rain":("Listen to the gentle drops falling on the trees. One friend looks around for somewhere dry. What could make a good umbrella?", "Look at the big green leaf. It is wide enough for two. The friends stand close together and wait for the rain to pass.", "When the clouds move away, the friends feel cheerful again. Can you think of someone you could help on a rainy day?"),
          "berry":("Look up at the little branch. A bright berry is growing among the leaves. One friend is hungry, but the fruit is too high to reach.", "The other friend carefully brings the branch closer. Now the berry is within reach. They smile because sharing is more fun than keeping everything.", "There are many ways to share. You might share a toy, a book, or a snack with permission from a grown-up. What would you share today?"),
          "stream":("Watch the blue water flowing past the grass. The turtle stops and looks around. It is always wise to ask a grown-up before going near real water.", "In this pretend animal story, a lion finds a flat stone. The friends take their time and look for a safe way across.", "Nobody needs to hurry. Helping a friend means listening and being patient. Can you remember a time when someone waited for you?")
        }[prop]
        a,b,c=(a+" "+extra[0],b+" "+extra[1],c+" "+extra[2])
    with wave.open(str(audio),"wb") as wav:
        narrator().synthesize_wav(f"{title}. {a} {b} {c}",wav)
    with wave.open(str(audio)) as wav: duration=max(60 if extended else 17,math.ceil(wav.getnframes()/wav.getframerate())+1)
    music=out/f"music-{index}.wav"
    nursery_music(music,duration,index)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(audio),"-i",str(music),"-filter_complex","[1:a]highpass=f=85,lowpass=f=7000,acompressor=threshold=0.125:ratio=2:attack=15:release=150,volume=1.15,afade=t=in:d=0.08,apad[voice];[2:a]lowpass=f=2500,volume=0.16,afade=t=in:d=0.3[bg];[voice][bg]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.85:level=false[mix]","-map","0:v","-map","[mix]","-t",str(duration),"-c:v","libx264","-preset","ultrafast","-crf","23","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",str(dest)]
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
            caption(d,title,65,48);caption(d,story[3+beat],1080,38)
            proc.stdin.write(im.tobytes())
    finally: proc.stdin.close()
    if proc.wait()!=0:raise RuntimeError("Video encoding failed")
    audio.unlink()
    music.unlink()
    return dest
def render_collection(stories,out):
    parts=[render(story,100+i,out,extended=True) for i,story in enumerate(stories[:3],1)]
    listing=out/"collection.txt"
    listing.write_text("".join("file '"+p.name+"'\n" for p in parts))
    dest=out/"collection.mp4"
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(listing),"-vf","scale=404:720,pad=1280:720:(ow-iw)/2:0:color=0xB6DC85,setsar=1","-c:v","libx264","-preset","ultrafast","-crf","23","-c:a","aac","-movflags","+faststart",str(dest)],check=True)
    for p in parts:p.unlink()
    listing.unlink()
    return dest
def upload_private(path,story,publish_at=None,long_form=False,public_now=False,made_for_kids=True,description=None):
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
    title=story[0]+("" if long_form else " #Shorts")
    status={"privacyStatus":"public" if public_now else "private","selfDeclaredMadeForKids":made_for_kids}
    if publish_at is not None or public_now:
        uploads=yt.channels().list(part="contentDetails",mine=True).execute()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        recent=[]; page=None
        while True:
            response=yt.playlistItems().list(part="snippet",playlistId=uploads,maxResults=50,pageToken=page).execute()
            recent.extend(response.get("items",[]))
            page=response.get("nextPageToken")
            if not page:break
        if publish_at is not None and not public_now:
            video_ids=[item["snippet"]["resourceId"]["videoId"] for item in recent]
            for offset in range(0,len(video_ids),50):
                batch=yt.videos().list(part="snippet,status",id=",".join(video_ids[offset:offset+50])).execute()
                for item in batch.get("items",[]):
                    scheduled=item.get("status",{}).get("publishAt")
                    if scheduled and datetime.fromisoformat(scheduled.replace("Z","+00:00"))==publish_at:
                        if item.get("snippet",{}).get("title")==title:
                            print("Existing upload ID:",item["id"],"actual status:",item["status"].get("privacyStatus"),"publishAt:",scheduled,flush=True)
                            return item["id"]
                        raise RuntimeError("Intended publishing slot already occupied")
        if any(item["snippet"]["title"]==title for item in recent):
            raise RuntimeError("Duplicate title in inventory; intended slot not verified")
        if public_now:
            pass
        elif publish_at>datetime.now(timezone.utc)+timedelta(minutes=5):
            status["publishAt"]=publish_at.isoformat()
        else:
            raise RuntimeError("Missed publishing window")
    result=yt.videos().insert(part="snippet,status",body={"snippet":{"title":title,"description":description or "An original animated animal story about kindness and friendship.","categoryId":"1"},"status":status},media_body=MediaFileUpload(str(path),mimetype="video/mp4",resumable=True)).execute()
    print("Upload ID:",result["id"],"actual status:",result.get("status",{}).get("privacyStatus","unknown"),"publishAt:",result.get("status",{}).get("publishAt","none"),flush=True)
    if publish_at is not None and not public_now:
        confirmed=yt.videos().list(part="status",id=result["id"]).execute().get("items",[])
        if not confirmed:raise RuntimeError("Accepted upload status not yet verifiable; reconcile before retry")
        actual=confirmed[0]["status"]; stamp=actual.get("publishAt")
        print("Verified upload ID:",result["id"],"actual status:",actual.get("privacyStatus"),"publishAt:",stamp,flush=True)
        if not stamp or datetime.fromisoformat(stamp.replace("Z","+00:00"))!=publish_at:raise RuntimeError("Accepted upload time mismatch; reconcile before retry")
    return result["id"]
def space_short(out):
    import numpy as np
    out.mkdir(exist_ok=True)
    title="Can You Count Five Stars?"
    lines=["Look! A tiny rocket is flying through space.","One, two, three, four, five shining stars!","Five stars! You did it. Wave goodbye to the moon!"]
    audio=out/"space-voice.wav"
    with wave.open(str(audio),"wb") as wav:
        narrator().synthesize_wav(" ".join(lines),wav)
    with wave.open(str(audio)) as wav:
        duration=max(18,math.ceil(wav.getnframes()/wav.getframerate())+2)
    music=out/"space-music.wav"
    nursery_music(music,duration,3)
    dest=out/"five-stars.mp4"
    bg=Image.new("RGB",(W,H))
    d=ImageDraw.Draw(bg)
    for y in range(H):
        u=y/H
        d.line((0,y,W,y),fill=(int(15+28*u),int(19+11*u),int(58+52*u)))
    for j in range(74):
        x=(j*137+27)%W;y=(j*193+31)%H;r=1+j%3
        d.ellipse((x-r,y-r,x+r,y+r),fill="#9FAFE9")
    def star(d,x,y,r,col):
        pts=[(x+math.cos(-math.pi/2+k*math.pi/5)*r*(1 if k%2==0 else .45),y+math.sin(-math.pi/2+k*math.pi/5)*r*(1 if k%2==0 else .45)) for k in range(10)]
        d.polygon(pts,fill=col)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(audio),"-i",str(music),"-filter_complex","[1:a]highpass=f=80,acompressor=threshold=0.125:ratio=2,apad[v];[2:a]lowpass=f=2300,volume=0.12,afade=t=in:d=0.4[m];[v][m]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.85:level=false[a]","-map","0:v","-map","[a]","-t",str(duration),"-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",str(dest)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(duration*FPS):
            t=i/FPS
            im=bg.copy();d=ImageDraw.Draw(im)
            phase=t/duration
            if phase<.27:
                x=360+60*math.sin(t);y=850-int(400*phase/.27)
                d.polygon([(x-90,y+85),(x-140,y+155),(x-60,y+135)],fill="#FA8D91")
                d.polygon([(x+90,y+85),(x+140,y+155),(x+60,y+135)],fill="#FA8D91")
                d.ellipse((x-95,y-150,x+95,y+140),fill="#F4F3FF")
                d.polygon([(x-66,y-106),(x,y-220),(x+66,y-106)],fill="#FF937C")
                d.ellipse((x-47,y-75,x+47,y+19),fill="#6DCDF0",outline="#546EAB",width=9)
                d.polygon([(x-45,y+135),(x+45,y+135),(x,y+205+15*math.sin(t*12))],fill="#FFD166")
                caption(d,"Let's fly!",100,58)
            elif phase<.78:
                n=min(5,1+int((phase-.27)/.51*5))
                for k in range(n):
                    x,y=[(190,390),(530,390),(360,610),(190,830),(530,830)][k]
                    star(d,x,y,76+5*math.sin(t*3+k),"#FFD166")
                    d.text((x,y),str(k+1),font=font(38),anchor="mm",fill="#332653")
                caption(d,"Count the stars!",100,52)
                d.text((360,1040),str(n),font=font(104),anchor="mm",fill="#FFFFFF")
            else:
                d.ellipse((190,350,530,690),fill="#F9E8AD")
                d.ellipse((230,395,278,443),fill="#DFC88C")
                d.ellipse((445,540,500,595),fill="#DFC88C")
                for k in range(5):
                    star(d,90+k*135,850,43+4*math.sin(t*3+k),"#FFD166")
                caption(d,"Five stars! Well done!",105,48)
                caption(d,"Goodbye, moon!",1050,42)
            p.stdin.write(im.tobytes())
    finally:p.stdin.close()
    if p.wait()!=0:raise RuntimeError("Space render failed")
    audio.unlink();music.unlink()
    return dest,(title,)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--private-test",action="store_true")
    parser.add_argument("--daily",action="store_true")
    parser.add_argument("--public-now",action="store_true")
    args=parser.parse_args()
    if args.public_now:
        path,story=space_short(Path("output"))
        try:
            upload_private(path,story,public_now=True)
        except Exception as exc:
            raise SystemExit("Public upload failed: "+type(exc).__name__) from None
        raise SystemExit(0)
    today=datetime.now(ZoneInfo("Asia/Kolkata")).date()+timedelta(days=1) if args.daily else datetime.now(ZoneInfo("Asia/Kolkata")).date()
    day=(today-date(2026,12,5)).days
    offset=day*5
    selected=STORIES[:1] if args.private_test else STORIES
    if args.daily:
        if offset<0 or offset+5>len(DAILY_STORIES):
            raise SystemExit("No fresh five-story batch; replenish DAILY_STORIES before publishing.")
        selected=DAILY_STORIES[offset:offset+5]
    for i,story in enumerate(selected,1):
        path=render(story,i,Path("output"))
        print("Rendered",path)
        if args.private_test or args.daily:
            try:
                publish_at=datetime.combine(today,time((0,6,9,15,21)[i-1]),ZoneInfo("Asia/Kolkata")).astimezone(timezone.utc) if args.daily else None
                upload_private(path,story,publish_at)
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

    if args.daily:
        for hour,group in [(12,selected[:3]),(18,selected[2:5])]:
            collection=render_collection(group,Path("output"))
            collection_story=(f"Three Animal Adventures: {group[0][0]} and Friends",)
            publish_at=datetime.combine(today,time(hour),ZoneInfo("Asia/Kolkata")).astimezone(timezone.utc)
            try:
                upload_private(collection,collection_story,publish_at,long_form=True)
            except Exception as exc:
                raise SystemExit("Regular video upload failed: "+type(exc).__name__) from None
            finally:
                collection.unlink(missing_ok=True)
