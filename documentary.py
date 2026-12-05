import json, subprocess, wave, math, sys, textwrap
from pathlib import Path
from datetime import datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont
from bot import narrator, upload_private
TITLE="What Would Happen If Earth Stopped Spinning?"
SCENES=[
("A planet in motion","rotation","Imagine waking up to a world where the ground beneath your feet suddenly stops rotating. The buildings, oceans and atmosphere do not magically stop with it. This is a thought experiment, not a prediction. Earth is not expected to suddenly stop spinning. But the scenario reveals how much of our everyday experience depends on a motion we rarely notice. To understand the consequences, we first need to distinguish rotation around an axis from the journey around the Sun."),
("Speed depends on latitude","latitude","At the equator, Earth's surface moves eastward at about sixteen hundred and seventy kilometers per hour. That speed comes from dividing the circumference of roughly forty thousand kilometers by the duration of a rotation. At higher latitudes, the circle traced by a point on the surface is smaller. Near the poles, the rotational speed approaches zero. We do not feel this steady motion because our surroundings are moving with us. A sudden change in motion, however, is very different from steady motion."),
("The problem of inertia","inertia","Consider a passenger in a moving train. When the train brakes, the passenger tends to continue moving forward. The same principle applies to material on a rotating planet. If the solid surface somehow stopped instantly while everything else retained its velocity, the relative motion would be devastating. The exact outcome would depend on the impossible mechanism that stopped the planet. It would be misleading to claim that every object would experience the same speed, or that a precise sequence of disasters can be predicted from this assumption alone."),
("The atmosphere and oceans","ocean","Air and water have momentum too. In the sudden stop scenario, they would continue moving relative to the ground. Enormous disturbances would follow, with the strongest initial rotational speeds near the equator. Mountains, coastlines and the shape of ocean basins would influence the flow. Over time, friction and other forces would redistribute momentum. This is not a realistic weather forecast. It is a way to understand why a planet and its atmosphere cannot be treated as independent objects with no interaction."),
("A very different day","orbit","Now consider a gentler hypothetical scenario. Suppose Earth gradually stopped rotating relative to distant stars but continued orbiting the Sun. The Sun would still appear to move across the sky because of that orbit. Instead of a familiar twenty four hour solar day, a full cycle of sunlight and darkness would take approximately one year. This is different from being tidally locked, where the same hemisphere continually faces the Sun. Those two ideas are often confused, but they describe different kinds of motion."),
("Heat and climate","heat","Long periods of sunlight would allow some regions to heat for months, while long periods of darkness would allow others to cool. The atmosphere and oceans would transport energy between regions, so we cannot simply assume that the entire illuminated side boils or the dark side freezes. Clouds, ice, ocean circulation and the amount of greenhouse gases would matter. Predicting actual temperatures would require a climate model. The important insight is that rotation helps set the rhythm of heating and cooling that shapes our current climate."),
("The shape of Earth","shape","Earth is not a perfect sphere. Its rotation contributes to a slight bulge around the equator. The equatorial radius is about twenty one kilometers greater than the polar radius. If rotation disappeared and the planet had sufficient time to adjust, the equilibrium shape would change. Water would also redistribute in response to changes in effective gravity and the solid Earth's shape. The process would not be instantaneous. Rock can deform over long timescales, and the final geography would depend on complicated geophysical processes."),
("Weather without rotation","weather","Rotation also influences large scale winds through the Coriolis effect. Moving air is deflected relative to the rotating surface, helping organize weather systems and ocean currents. Without rotation, that particular effect would vanish. Temperature differences would still drive winds, and gravity would still act on the atmosphere. But familiar circulation patterns would change substantially. This is one reason planetary scientists compare worlds with different rotation rates: the comparison helps reveal which atmospheric features arise from rotation and which arise from other physical processes."),
("Could it really happen?","moon","The Moon raises tides on Earth, and tidal interactions gradually transfer angular momentum from Earth's rotation to the Moon's orbit. Measurements show that the Moon is receding by a few centimeters per year. Earth's rotation changes slowly and also varies for other reasons. None of this implies an imminent stop. An instantaneous halt would require an extraordinary external interaction, and the simple thought experiment ignores the energy and forces such an interaction would involve. There is no known natural process that is about to stop Earth in its tracks."),
("What the experiment teaches us","rotation","The most useful conclusion is not a dramatic prediction of the end of the world. It is that rotation connects everyday time, planetary shape, atmospheric circulation and the behavior of moving objects. A single physical property influences systems that might otherwise seem unrelated. The next time you watch the Sun rise, remember that the apparent movement is largely a consequence of the planet turning beneath you. The ground feels still, yet it is carrying you around Earth's axis. That quiet motion is part of what makes our planet the world we know.")
]
def cinematic_assets(out):
    import urllib.request
    # NASA astronaut photography, direct archive files; fail closed if unavailable.
    ids=["The_Blue_Marble.jpg","Earthrise_-_AS08-14-2383.jpg","The_Earth_seen_from_Apollo_17.jpg","NASA-Apollo8-Dec24-Earthrise.jpg"]
    import hashlib, urllib.parse
    urls=[]
    for x in ids:
        h=hashlib.md5(x.encode()).hexdigest()
        urls.append("https://upload.wikimedia.org/wikipedia/commons/"+h[0]+"/"+h[:2]+"/"+urllib.parse.quote(x))
    images=[]
    for j,url in enumerate(urls):
        try:
            path=out/f"nasa{j}.jpg"
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"HarshithDocumentary/1.0 (educational video; GitHub Roopesh20/Roopesh-youtube-bot)"}),timeout=35) as response: path.write_bytes(response.read(25_000_000))
            with Image.open(path) as im:
                im.verify()
            images.append(path)
        except Exception:
            print("NASA asset unavailable:",ids[j],flush=True)
    if len(images)<2:raise RuntimeError("Insufficient verified NASA photographs")
    return images

def cinematic_score(path,duration,chapter):
    import numpy as np
    rate=22050
    t=np.arange(int(rate*duration))/rate
    beat=0.64
    phase=t%beat
    bass=np.sin(2*np.pi*55*t)*np.exp(-phase*8)
    pulse=np.sin(2*np.pi*(46*phase-18*phase**2))*np.exp(-phase*15)
    roots=[55,65.406,49,58.27]
    root=roots[chapter%4]
    pad=sum(np.sin(2*np.pi*root*k*t+0.35*np.sin(2*np.pi*0.12*t)) for k in (2,3,4.75))/3
    shimmer=np.sin(2*np.pi*root*8*t)*np.sin(np.pi*(t%(beat*4))/(beat*4))**2
    env=np.minimum(t/1.5,1)*np.minimum(np.maximum(duration-t,0)/1.5,1)
    mix=(0.22*bass+0.32*pulse+0.23*pad+0.035*shimmer)*env
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes((mix*32767).astype("<i2").tobytes())

def render(title,scenes,out):
    out.mkdir(exist_ok=True)
    parts=[]
    revised='--remaster' in sys.argv
    photos=cinematic_assets(out) if revised else []
    f=lambda n:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",n)
    for i,(heading,kind,words) in enumerate(scenes):
        audio=out/f"voice{i}.wav"
        with wave.open(str(audio),"wb") as w:narrator().synthesize_wav(words,w)
        with wave.open(str(audio)) as w: duration=w.getnframes()/w.getframerate()
        im=Image.new("RGB",(1280,720),"#081321");d=ImageDraw.Draw(im)
        for j in range(160):
            x=(j*173+37)%1280;y=(j*97+19)%720;d.ellipse((x,y,x+2,y+2),fill="#53677e")
        d.rectangle((0,0,1280,105),fill="#101f32")
        d.text((60,30),heading,font=f(42),fill="#f1f6ff")
        d.text((60,650),f"EARTH IN MOTION   /   {i+1:02d}",font=f(24),fill="#82b9da")
        if kind in ("orbit","moon"):
            d.ellipse((280,180,1000,610),outline="#7c9bb3",width=3)
            d.ellipse((550,310,730,490),fill="#f6bc57")
            d.ellipse((920,350,990,420),fill="#4799ca")
            if kind=="moon":d.ellipse((1000,310,1030,340),fill="#c5cbd0")
        elif kind=="inertia":
            d.rectangle((250,300,1000,470),fill="#335b7a")
            for x in range(300,950,150):d.rectangle((x,325,x+100,390),fill="#a4d8ec")
            d.line((300,250,960,250),fill="#f6bc57",width=12);d.polygon([(960,225),(1010,250),(960,275)],fill="#f6bc57")
        else:
            ry=170 if kind=="shape" else 195
            d.ellipse((445,365-ry,835,365+ry),fill="#236c9e",outline="#94cce8",width=4)
            d.polygon([(490,240),(570,210),(630,260),(590,310),(610,360),(550,420),(510,370)],fill="#68a98b")
            d.polygon([(680,300),(770,270),(800,340),(730,400),(700,490),(655,420)],fill="#68a98b")
            if kind=="heat":d.pieslice((445,170,835,560),90,270,fill="#d78b43")
            if kind in ("latitude","rotation","weather","ocean"):
                for y in (285,365,445):d.ellipse((445,y-32,835,y+32),outline="#a3d9ef",width=3)
            d.line((580,580,700,150),fill="#e8e8ef",width=3)
        if revised:
            from PIL import ImageOps, ImageEnhance
            photo=Image.open(photos[i%len(photos)]).convert("RGB")
            backdrop=ImageOps.fit(photo,(1280,720))
            backdrop=ImageEnhance.Brightness(backdrop).enhance(.65)
            im=backdrop
            panel=ImageOps.contain(photo,(690,510))
            im.paste(panel,(1280-panel.width-55,120+(510-panel.height)//2))
            d=ImageDraw.Draw(im)
            d.rectangle((0,0,1280,100),fill="#091321")
            d.rectangle((0,610,1280,720),fill="#091321")
            d.rectangle((35,145,475,565),fill="#101f32")
            for k,line in enumerate(textwrap.wrap(heading,19)):
                d.text((65,200+k*50),line,font=f(37),fill="#f1f6ff")
            d.text((65,470),"SCIENCE THOUGHT EXPERIMENT",font=f(19),fill="#8dc8e8")
            d.text((55,650),f"CHAPTER {i+1:02d}   /   NASA ARCHIVE IMAGERY",font=f(24),fill="#e3eef9")
        image=out/f"scene{i}.png";im.save(image)
        music=out/f"score{i}.wav"
        if revised:cinematic_score(music,duration,i)
        part=out/f"part{i}.mp4"
        subprocess.run(["ffmpeg","-loglevel","error","-y","-loop","1","-i",str(image),"-i",str(audio),*(["-i",str(music)] if revised else []),"-vf","zoompan=z='min(zoom+0.0003,1.08)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1280x720:fps=24","-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p",*(["-filter_complex","[1:a]highpass=f=80,acompressor=threshold=0.125:ratio=2[v];[2:a]volume=0.19[m];[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.85[a]","-map","0:v","-map","[a]"] if revised else ["-af","highpass=f=80,acompressor=threshold=0.125:ratio=2"]),"-c:a","aac","-ar","44100","-t",str(duration),str(part)],check=True)
        parts.append(part)
    listing=out/"concat.txt";listing.write_text("".join("file '"+p.name+"'\n" for p in parts))
    dest=out/"documentary.mp4"
    subprocess.run(["ffmpeg","-loglevel","error","-y","-f","concat","-safe","0","-i",str(listing),"-c","copy","-movflags","+faststart",str(dest)],check=True)
    meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(dest)]))
    dur=float(meta["format"]["duration"]);v=next(s for s in meta["streams"] if s["codec_type"]=="video")
    if dur<300 or v["width"]!=1280 or v["height"]!=720:raise RuntimeError("Minimum five-minute landscape validation failed")
    print("Verified media:",title,v["width"],v["height"],dur,flush=True)
    return dest
if __name__=="__main__":
    if "--remaster" in sys.argv:
        title="What If Earth Stopped Spinning? | Cinematic Edition"
        dest=render(title,SCENES,Path("output"))
        upload_private(dest,(title,),long_form=True,public_now=True,made_for_kids=False,description="Revised edition of our original science thought experiment, with NASA archive photographs and an original synthesized score. Image courtesy NASA Johnson Space Center. Archive imagery illustrates the topic, not an actual disaster. References: https://science.nasa.gov/earth/facts/ and https://science.nasa.gov/moon/facts/")
    elif "--launch" in sys.argv:
        dest=render(TITLE,SCENES,Path("output"))
        upload_private(dest,(TITLE,),long_form=True,public_now=True,made_for_kids=False,description="An original illustrated science thought experiment about Earth's rotation, inertia and climate. References: https://science.nasa.gov/earth/facts/ and https://science.nasa.gov/moon/facts/ . Illustrations are schematic, not footage.")
    else:
        zone=ZoneInfo("Asia/Kolkata")
        target=(datetime.now(zone).date()+timedelta(days=1)).isoformat()
        batch=Path("editorial")/(target+".json")
        if not batch.exists():raise SystemExit("Fresh documentary scripts required for "+target)
        entries=json.loads(batch.read_text())
        if len(entries)!=2 or len({e["title"] for e in entries})!=2:raise RuntimeError("Two distinct documentaries required")
        for hour,e in zip((12,18),entries):
            dest=render(e["title"],e["scenes"],Path("output"))
            publish=datetime.combine(datetime.fromisoformat(target).date(),time(hour),zone).astimezone(timezone.utc)
            upload_private(dest,(e["title"],),publish,long_form=True,made_for_kids=False,description=e["description"])
