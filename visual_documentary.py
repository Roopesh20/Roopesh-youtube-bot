import json, sys, subprocess, wave, urllib.request, urllib.parse, re, html, hashlib, textwrap, shutil
from datetime import datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageEnhance
from bot import narrator, upload_private
from documentary import cinematic_score
UA="HarshithEducationalDocumentary/1.0 (public educational media; GitHub Roopesh20/Roopesh-youtube-bot)"
def request(url):
    return urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":UA}),timeout=25)
def clean(s):
    return html.unescape(re.sub("<[^>]*>","",s or "")).strip()
def photos(query,folder,used,limit=8):
    params={"action":"query","generator":"search","gsrsearch":query+" filetype:bitmap","gsrnamespace":"6","gsrlimit":"40","prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":"1280","format":"json"}
    try:
        with request("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(params)) as r:pages=json.load(r).get("query",{}).get("pages",{})
    except Exception: return []
    result=[]
    for page in sorted(pages.values(),key=lambda p:p.get("index",999)):
        info=page.get("imageinfo",[{}])[0];meta=info.get("extmetadata",{})
        license=clean(meta.get("LicenseShortName",{}).get("value",""))
        if not (license in ("Public domain","CC0","CC0 1.0") or license.startswith("CC BY ") ):continue
        key=page.get("pageid")
        if key in used:continue
        try:
            path=folder/f"photo-{key}.jpg"
            with request(info.get("thumburl") or info["url"]) as r: raw=r.read(15_000_001)
            if len(raw)>15_000_000:continue
            digest=hashlib.sha256(raw).hexdigest()
            if digest in used:continue
            path.write_bytes(raw)
            with Image.open(path) as im:
                if min(im.size)<350:continue
                im.verify()
            artist=" ".join(clean(meta.get("Artist",{}).get("value","")).split())
            credit=f"{artist or 'Creator not specified'} | {license} | https://commons.wikimedia.org/?curid={key}"
            if license.startswith("CC BY "):
                license_url=clean(meta.get("LicenseUrl",{}).get("value",""))
                if not license_url.startswith("https://creativecommons.org/"):continue
                credit+=f" | {license_url}"
            else:
                credit=f"{license} | https://commons.wikimedia.org/?curid={key}"
            if len(textwrap.wrap(credit,95))>6:continue
            used.update((key,digest))
            result.append((path,credit))
            if len(result)>=limit:break
        except Exception:continue
    return result
def run(args):
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y"]+args,check=True)
def render(entry,folder,neural=False):
    if neural:
        from kokoro import KPipeline
        import numpy as np
        pipeline=KPipeline(lang_code="a")
    folder.mkdir(parents=True,exist_ok=True)
    count=len(" ".join(x[2] for x in entry["sections"]).split())
    if not 1000<=count<=1200:raise RuntimeError("Editorial word count out of range")
    used=set();credits=[];parts=[]
    font=lambda n:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",n)
    # Each supplied paragraph is split into meaningful beats, with an independent photograph for each beat.
    for i,(heading,query,paragraph) in enumerate(entry["sections"]):
        lines=re.split(r"(?<=[.!?])\s+",paragraph)
        images=photos(query,folder,used,limit=4)
        required=min(len(lines),4)
        if len(images)<required:
            # Search alternate chapter-specific keywords, preserving relevance and license filters.
            variants=[query+" photograph",query.split(" ")[0]+" "+query.split(" ")[-1],heading+" "+query.split(" ")[0]]
            for variant in dict.fromkeys(variants):
                if len(images)>=required:break
                images.extend(photos(variant,folder,used,required-len(images)))
        if len(images)<required:raise RuntimeError("Insufficient distinct licensed photographs for "+heading+" (found "+str(len(images))+")")
        # Original editorial explanations, not silence or repeated narration.
        for j,line in enumerate(lines):
            audio=folder/f"voice-{i}-{j}.wav"
            if neural:
                chunks=[a for _,_,a in pipeline(line,voice="am_michael",speed=1.0) if a is not None]
                if not chunks:raise RuntimeError("Neural narration unavailable")
                samples=np.concatenate([np.asarray(a) for a in chunks])
                with wave.open(str(audio),"wb") as w:
                    w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000);w.writeframes((np.clip(samples,-1,1)*32767).astype("<i2").tobytes())
            else:
                with wave.open(str(audio),"wb") as w:narrator().synthesize_wav(line,w)
            paced=folder/f"paced-{i}-{j}.wav"
            run(["-i",str(audio),"-af","atempo=1.0" if neural else "atempo=0.90",str(paced)])
            audio=paced
            with wave.open(str(audio)) as w:dur=w.getnframes()/w.getframerate()
            photo,credit=images[j%len(images)]
            credits.append(credit)
            # Attribution is provided in the video description, never over photographs.
            im=ImageOps.fit(Image.open(photo).convert("RGB"),(1280,720))
            im=ImageEnhance.Brightness(im).enhance(.82)

            still=folder/f"scene-{i}-{j}.png";im.save(still)
            score=folder/f"score-{i}-{j}.wav";cinematic_score(score,dur,i)
            part=folder/f"part-{i}-{j}.mp4"
            run(["-loop","1","-i",str(still),"-i",str(audio),"-i",str(score),"-vf","zoompan=z='min(zoom+0.0007,1.08)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1280x720:fps=24","-filter_complex","[1:a]highpass=f=80,acompressor=threshold=0.125:ratio=2[v];[2:a]volume=0.28[m];[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.85[a]","-map","0:v","-map","[a]","-t",str(dur),"-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p","-c:a","aac","-ar","44100",str(part)])
            parts.append(part)
    listing=folder/"concat.txt";listing.write_text("".join("file '"+p.name+"'\n" for p in parts))
    dest=folder/"video.mp4";run(["-f","concat","-safe","0","-i",str(listing),"-c","copy","-movflags","+faststart",str(dest)])
    m=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(dest)]))
    dur=float(m["format"]["duration"])
    if dur<300:raise RuntimeError(f"Substantive narration too short: {dur:.1f}s; editorial expansion required")
    video=next(x for x in m["streams"] if x["codec_type"]=="video")
    if (video["width"],video["height"])!=(1280,720):raise RuntimeError("Invalid landscape dimensions")
    print("Verified media:",entry["title"],dur,"visual cuts",len(parts),flush=True)
    description="Original narrated educational documentary. Illustrative archival images, not live footage. Reference: "+entry["source"]+"\n\nImage credits (images cropped, darkened and captioned; source pages identify original works and creators):\n"+"\n".join(dict.fromkeys(credits))
    if len(description.encode())>4900:
        raise RuntimeError("Full licensed attribution exceeds description limit; hold upload")
    return dest,description
def main():
    if len(sys.argv) in (3,4) and sys.argv[1]=="--daily-slot":
        zone=ZoneInfo("Asia/Kolkata")
        day=(datetime.now(zone).date()+timedelta(days=1)).isoformat()
        if len(sys.argv)==4:
            requested=datetime.strptime(sys.argv[3],"%Y-%m-%d").date()
            if requested.isoformat()!=sys.argv[3]:raise RuntimeError("Invalid release date")
            if requested<datetime.now(zone).date():raise RuntimeError("Dated slot expired")
            day=requested.isoformat()
        slot=sys.argv[2]
        print("Intended IST release:",day,slot,flush=True)
        slots={"12":time(12), "18":time(18), "22:30":time(22,30)}
        if slot not in slots:raise RuntimeError("Invalid daily slot")
        manifest=Path("editorial",day+".json")
        if not manifest.exists():raise RuntimeError("Fresh documentary scripts required for "+day)
        entries=json.loads(manifest.read_text())
        if len(entries)!=3 or len({e["title"] for e in entries})!=3:raise RuntimeError("Three distinct documentaries required")
        entry=entries[list(slots).index(slot)]
        publish=datetime.combine(datetime.fromisoformat(day).date(),slots[slot],zone).astimezone(timezone.utc)
        if publish<=datetime.now(timezone.utc)+timedelta(minutes=5):raise RuntimeError("Dated slot expired")
        dest,description=render(entry,Path("output")/(day+"-"+slot.replace(":","")),neural=True)
        upload_private(dest,(entry["title"],),publish,long_form=True,made_for_kids=False,description=description)
        return
    if len(sys.argv)==3 and sys.argv[1]=="--fresh":
        day=sys.argv[2]
        zone=ZoneInfo("Asia/Kolkata")
        publish=datetime.combine(datetime.fromisoformat(day).date(),time(18),zone).astimezone(timezone.utc)
        if publish<=datetime.now(timezone.utc):raise RuntimeError("Dated slot expired")
        entry=json.loads(Path("editorial",day+"-evening.json").read_text())
        dest,description=render(entry,Path("output")/day,neural=True)
        upload_private(dest,(entry["title"],),publish,long_form=True,made_for_kids=False,description=description)
        return
    entries=json.loads(Path("editorial/launch_four.json").read_text())
    idx=int(sys.argv[1]);entry=entries[idx]
    if idx==0:raise RuntimeError("GPS already accepted; recovery excluded")
    dest,description=render(entry,Path("output")/str(idx))
    zone=ZoneInfo("Asia/Kolkata")
    slots=[None,datetime(2026,12,7,12,tzinfo=zone),datetime(2026,12,7,18,tzinfo=zone),datetime(2026,12,8,12,tzinfo=zone)]
    publish=slots[idx]
    upload_private(dest,(entry["title"],),publish.astimezone(timezone.utc) if publish else None,long_form=True,public_now=idx==0,made_for_kids=False,description=description)
if __name__=="__main__":main()
