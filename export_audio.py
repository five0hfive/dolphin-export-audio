#!/usr/bin/env python3
"""Export a local video's first audio track, without replacing anything."""
import errno
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

FORMATS="mov,matroska,webm,avi,mpeg,mpegts,flv,ogg,asf,rm,dv,mxf,gxf,nut,wtv"


def streams(path):
    r=subprocess.run(["ffprobe","-v","error","-protocol_whitelist","file",
                    "-format_whitelist",FORMATS,"-show_streams","-of","json",str(path)],
                    capture_output=True,timeout=25,check=True)
    return json.loads(r.stdout)["streams"]


def output_name(parent, stem, suffix):
    """Fit the full name in this filesystem's byte limit."""
    try:
        limit = os.pathconf(parent, "PC_NAME_MAX")
    except (OSError, ValueError):
        limit = 255
    if limit <= 0:
        limit = 255
    available = limit - len(os.fsencode(suffix))
    if available < 1:
        raise OSError("The destination filename limit is too small.")
    # Truncate at a Python character boundary, including UTF-8/surrogateescape.
    while stem and len(os.fsencode(stem)) > available:
        stem = stem[:-1]
    if not stem or stem + suffix in (".", ".."):
        stem = "file"[:available]
    return stem + suffix


def publish(candidate,source):
    for i in range(1,1000):
        suffix = " - Audio" + (f" ({i})" if i > 1 else "") + ".m4a"
        name = output_name(source.parent, source.stem[:190], suffix)
        out=source.parent/name
        try:
            os.link(candidate,out)
        except FileExistsError:
            continue
        except OSError as err:
            if err.errno not in (errno.EPERM,errno.EOPNOTSUPP,errno.EXDEV,errno.ENOSYS):
                raise
            try:
                fd=os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            except FileExistsError:
                continue
            try:
                with os.fdopen(fd,"wb") as target, candidate.open("rb") as f:
                    shutil.copyfileobj(f,target)
                    target.flush()
                    os.fsync(target.fileno())
            except BaseException:
                out.unlink(missing_ok=True)
                raise
        return out
    raise OSError("Too many existing audio copies in this folder.")


def export(source):
    source=Path(os.path.abspath(source))
    if not stat.S_ISREG(source.stat().st_mode):
        raise ValueError("Select one local video file.")
    try:
        media=streams(source)
    except (subprocess.CalledProcessError, ValueError, KeyError) as err:
        raise ValueError("This video could not be read as a supported local video.") from err
    if not any(s["codec_type"]=="video" and not s.get("disposition",{}).get("attached_pic") for s in media):
        raise ValueError("Select a video file.")
    audio=next((t for t in media if t["codec_type"]=="audio"),None)
    if audio is None:
        raise ValueError("This video has no audio track.")
    with tempfile.TemporaryDirectory(prefix=".dolphin-audio-",dir=source.parent) as tmp:
        result=Path(tmp)/"audio.m4a"
        base=["nice","-n","8","ffmpeg","-v","error","-nostdin",
              "-protocol_whitelist","file","-format_whitelist",FORMATS,"-i",str(source),
              "-map",f"0:{audio['index']}","-vn","-sn","-dn","-map_metadata","-1","-map_chapters","-1"]
        formats=([["-c:a","copy"]] if audio.get("codec_name")=="aac" else [])+[["-c:a","aac","-b:a","256k"]]
        for fmt in formats:
            r=subprocess.run(base+fmt+["-y","-movflags","+faststart",str(result)],
                             capture_output=True,timeout=3600)
            if r.returncode==0 and result.is_file() and result.stat().st_size>0:
                try:
                    verified=streams(result)
                except (subprocess.CalledProcessError, ValueError, KeyError):
                    continue
                if len(verified)==1 and verified[0].get("codec_type")=="audio" and verified[0].get("codec_name")=="aac":
                    return publish(result,source)
        raise ValueError("Couldn’t make a playable audio copy.")


def notify(text):
    try:
        subprocess.run(["notify-send","--app-name=Dolphin",
           "--hint=boolean:suppress-sound:true","Export audio",text],
           stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5,check=False)
    except (OSError,subprocess.TimeoutExpired):
        pass


if __name__=="__main__":
    test="--print-only" in sys.argv
    try:
        path=export(sys.argv[1])
    except (OSError,ValueError,IndexError,subprocess.SubprocessError) as err:
        if test:
            raise
        notify(str(err) if isinstance(err,ValueError) else "Export failed. The original wasn’t changed.")
        raise SystemExit(1)
    if test:
        print(path)
    else:
        notify(f"Saved beside the video: {path.name}")
