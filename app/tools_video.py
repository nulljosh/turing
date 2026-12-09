"""Samantha's video tools. video_info reads a video inside the home folder (.mp4, .mov, .m4v, .mkv, .webm) and says how
long it is, how big, and its picture and sound, read only. trim_video (a write, asks first) cuts a clip between two
times, vertical_video (a write, asks first) centre-crops a video to 9:16 for a phone, and trim_audio (a write, asks
first) cuts a piece out of a sound file (.mp3, .m4a, .wav, .aac, .flac, .ogg), and extract_audio (a write, asks first)
pulls the sound out of a video into an .mp3, .m4a or .wav, mute_video (a write, asks first) makes a silent copy of a video, make_gif (a write, asks first) turns up to 30 seconds of one into a looping .gif, speed_video (a write, asks first) makes a copy at 0.25x to 4x speed, cut_out_video (a write, asks first) removes a section from the middle and joins the rest, and join_videos (a write, asks first) puts two videos one after the other, and caption_video (a write, asks first) adds a
captions track from an .srt or .vtt. Each write makes a new file
beside the original, never over an existing one. They run ffmpeg and ffprobe. Same home-folder rule as tools_files:
home only, nothing hidden. tests/test_video.py mocks subprocess, so no real ffmpeg run happens there.
"""
import json
import os
import re
import shutil
import subprocess

import tools_files

HOME = tools_files.HOME
_home = tools_files._home
_short = tools_files._short

_FORMATS = (".mp4", ".mov", ".m4v", ".mkv", ".webm")
_AUDIO = (".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg")
_NO_FFMPEG = "ffmpeg is not installed here, so I cannot work on videos."
_TIME = re.compile(r"^\d+(?::\d{1,2}){0,2}(?:\.\d+)?$")  # 25, 0:25, 1:02:03, 7.5


def _exe(name):
    """The path to ffmpeg or ffprobe, or None when this Mac has neither."""
    return shutil.which(name) or (f"/opt/homebrew/bin/{name}" if os.path.exists(f"/opt/homebrew/bin/{name}") else None)


def _video(path):
    """The real path of a video inside the home folder, or None."""
    full = _home(path)
    return full if full and os.path.isfile(full) and full.lower().endswith(_FORMATS) else None


def _clock(seconds):
    """83 -> 1:23, 3725 -> 1:02:05."""
    s = int(round(float(seconds)))
    h, m, s = s // 3600, s % 3600 // 60, s % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def video_info(path):
    """How long a video inside the home folder is, its size and its picture and sound (.mp4, .mov, .m4v, .mkv, .webm). Read only."""
    full = _video(path)
    if not full:
        return f"No video {path.strip()} I am allowed to open."
    exe = _exe("ffprobe")
    if not exe:
        return _NO_FFMPEG
    try:
        out = subprocess.run([exe, "-v", "error", "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height",
                              "-of", "json", full], capture_output=True, text=True, timeout=60).stdout
        info = json.loads(out)
        seconds = float(info["format"]["duration"])
    except (OSError, subprocess.SubprocessError):
        return "ffprobe did not answer."
    except (ValueError, KeyError):
        return f"I could not read {_short(full)} as a video."
    streams = info.get("streams", [])
    pic = next((s for s in streams if s.get("codec_type") == "video"), None)
    sound = next((s for s in streams if s.get("codec_type") == "audio"), None)
    look = f"{pic['width']}x{pic['height']} {pic['codec_name']}" if pic and "width" in pic else "no picture"
    hear = f"{sound['codec_name']} sound" if sound else "no sound"
    return f"{_short(full)} is {_clock(seconds)} long, {tools_files._size(int(info['format'].get('size', 0)))}, {look}, {hear}."


def _make(full, suffix, args):
    """Run ffmpeg on a video into <name>-<suffix>.mp4 beside it, never over a file. Returns the output path or a plain reason."""
    out = os.path.splitext(full)[0] + "-" + suffix + ".mp4"
    if os.path.exists(out):
        return None, f"{_short(out)} already exists."
    if tools_files.HEADLESS:
        return out, ""
    exe = _exe("ffmpeg")
    if not exe:
        return None, _NO_FFMPEG
    tmp = out + ".part.mp4"
    try:
        done = subprocess.run([exe, "-hide_banner", "-loglevel", "error", "-i", full, *args, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", tmp],
                              capture_output=True, timeout=900)
    except (OSError, subprocess.SubprocessError):
        return None, "ffmpeg did not finish."
    if done.returncode != 0 or not os.path.exists(tmp):
        if os.path.exists(tmp):
            os.remove(tmp)
        return None, f"ffmpeg could not make that from {_short(full)}."
    os.replace(tmp, out)
    return out, ""


def trim_video(request):
    """Cut a clip out of a video inside the home folder. Takes 'path<TAB>start<TAB>end' with times like 0:10 or 25. Makes <name>-clip.mp4 beside it. Asks first."""
    parts = [p.strip() for p in request.split("\t")]
    if len(parts) != 3:
        return "Say which video and the two times, like: trim ~/Movies/a.mp4 from 0:10 to 0:25."
    full = _video(parts[0])
    if not full:
        return f"No video {parts[0]} I am allowed to open."
    start, end = parts[1], parts[2]
    if not (_TIME.match(start) and _TIME.match(end)):
        return "Give the times like 0:10 or 25."
    out, why = _make(full, "clip", ["-ss", start, "-to", end])
    return why or f"Cut {start} to {end} into {_short(out)}."


def vertical_video(path):
    """Centre-crop a video inside the home folder to 9:16 for a phone, 1080x1920. Makes <name>-vertical.mp4 beside it. Asks first."""
    full = _video(path)
    if not full:
        return f"No video {path.strip()} I am allowed to open."
    out, why = _make(full, "vertical", ["-vf", "crop=w='min(iw,ih*9/16)':h='min(ih,iw*16/9)',scale=1080:1920"])
    return why or f"Made a vertical version at {_short(out)}."


def trim_audio(request):
    """Cut a piece out of a sound file inside the home folder (.mp3, .m4a, .wav, .aac, .flac, .ogg). Takes 'path<TAB>start<TAB>end' with times like 0:10 or 25. Makes <name>-clip beside it, same format. Asks first."""
    parts = [p.strip() for p in request.split("\t")]
    if len(parts) != 3:
        return "Say which sound file and the two times, like: trim ~/Music/a.mp3 from 0:10 to 0:25."
    full = _home(parts[0])
    if not full or not os.path.isfile(full) or not full.lower().endswith(_AUDIO):
        return f"No sound file {parts[0]} I am allowed to open."
    start, end = parts[1], parts[2]
    if not (_TIME.match(start) and _TIME.match(end)):
        return "Give the times like 0:10 or 25."
    base, ext = os.path.splitext(full)
    out = base + "-clip" + ext
    if os.path.exists(out):
        return f"{_short(out)} already exists."
    if tools_files.HEADLESS:
        return f"Cut {start} to {end} into {_short(out)}."
    exe = _exe("ffmpeg")
    if not exe:
        return _NO_FFMPEG
    tmp = base + "-clip.part" + ext  # the extension picks the codec
    try:
        done = subprocess.run([exe, "-hide_banner", "-loglevel", "error", "-i", full, "-ss", start, "-to", end, "-vn", tmp], capture_output=True, timeout=300)
    except (OSError, subprocess.SubprocessError):
        return "ffmpeg did not finish."
    if done.returncode != 0 or not os.path.exists(tmp):
        if os.path.exists(tmp):
            os.remove(tmp)
        return f"ffmpeg could not cut that from {_short(full)}."
    os.replace(tmp, out)
    return f"Cut {start} to {end} into {_short(out)}."


def extract_audio(request):
    """Pull the sound out of a video inside the home folder into an .mp3, .m4a or .wav. Takes 'path<TAB>format'. Makes <name>.<format> beside it, never over a file. Asks first."""
    path, _, fmt = request.partition("\t")
    fmt = fmt.strip().lower().lstrip(".")
    full = _video(path)
    if not full:
        return f"No video {path.strip()} I am allowed to open."
    if fmt not in ("mp3", "m4a", "wav"):
        return f"I can make mp3, m4a or wav, not {fmt or 'nothing'}."
    out = os.path.splitext(full)[0] + "." + fmt
    if os.path.exists(out):
        return f"{_short(out)} already exists."
    if tools_files.HEADLESS:
        return f"Pulled the sound into {_short(out)}."
    exe = _exe("ffmpeg")
    if not exe:
        return _NO_FFMPEG
    tmp = os.path.splitext(full)[0] + ".part." + fmt  # the extension picks the codec
    try:
        done = subprocess.run([exe, "-hide_banner", "-loglevel", "error", "-i", full, "-vn", tmp], capture_output=True, timeout=900)
    except (OSError, subprocess.SubprocessError):
        return "ffmpeg did not finish."
    if done.returncode != 0 or not os.path.exists(tmp):
        if os.path.exists(tmp):
            os.remove(tmp)
        return f"ffmpeg could not pull sound from {_short(full)}."
    os.replace(tmp, out)
    return f"Pulled the sound into {_short(out)}."


def mute_video(path):
    """Make a silent copy of a video inside the home folder: <name>-muted.mp4 beside it, never over a file. Asks first."""
    full = _video(path)
    if not full:
        return f"No video {path.strip()} I am allowed to open."
    out, why = _make(full, "muted", ["-an"])
    return why or f"Made a silent copy at {_short(out)}."


def _secs(t):
    """0:25 -> 25.0, 1:02:03 -> 3723.0, 7.5 -> 7.5."""
    total = 0.0
    for part in t.split(":"):
        total = total * 60 + float(part)
    return total


def make_gif(request):
    """Turn a few seconds of a video inside the home folder into a looping .gif, 480 wide. Takes 'path' (the first 5 seconds) or 'path<TAB>start<TAB>end' with times like 0:10 or 25, at most 30 seconds. Makes <name>.gif beside it, never over a file. Asks first."""
    parts = [p.strip() for p in request.split("\t")]
    full = _video(parts[0])
    if not full:
        return f"No video {parts[0]} I am allowed to open."
    if len(parts) == 1:
        start, end = "0", "5"
    elif len(parts) == 3 and _TIME.match(parts[1]) and _TIME.match(parts[2]):
        start, end = parts[1], parts[2]
    else:
        return "Give the times like 0:10 and 0:15, or just the video for its first 5 seconds."
    if not 0 < _secs(end) - _secs(start) <= 30:
        return "A gif can be at most 30 seconds, and the end has to come after the start."
    out = os.path.splitext(full)[0] + ".gif"
    if os.path.exists(out):
        return f"{_short(out)} already exists."
    if tools_files.HEADLESS:
        return f"Made a gif at {_short(out)}."
    exe = _exe("ffmpeg")
    if not exe:
        return _NO_FFMPEG
    tmp = os.path.splitext(full)[0] + ".part.gif"
    flt = "fps=12,scale=480:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse"
    try:
        done = subprocess.run([exe, "-hide_banner", "-loglevel", "error", "-i", full, "-ss", start, "-to", end, "-vf", flt, "-loop", "0", tmp], capture_output=True, timeout=300)
    except (OSError, subprocess.SubprocessError):
        return "ffmpeg did not finish."
    if done.returncode != 0 or not os.path.exists(tmp):
        if os.path.exists(tmp):
            os.remove(tmp)
        return f"ffmpeg could not make a gif from {_short(full)}."
    os.replace(tmp, out)
    return f"Made a gif at {_short(out)}."


_SPEED = re.compile(r"^\d{1,2}(?:\.\d{1,2})?x?$", re.I)  # 2, 2x, 0.5x, 1.25


def speed_video(request):
    """Make a copy of a video inside the home folder at a new speed, 0.25x to 4x. Takes 'path<TAB>speed' like 2 or 0.5x. Makes <name>-<speed>x.mp4 beside it, never over a file. Asks first."""
    path, _, raw = request.partition("\t")
    full = _video(path)
    if not full:
        return f"No video {path.strip()} I am allowed to open."
    raw = raw.strip().lower()
    if not _SPEED.match(raw) or not 0.25 <= float(raw.rstrip("x")) <= 4:
        return "Give a speed from 0.25x to 4x, like 2x or 0.5x."
    f = float(raw.rstrip("x"))
    label = f"{f:g}x"
    chain, left = [], f  # ffmpeg's atempo takes 0.5 to 2 per stage, so 4x and 0.25x are two stages
    while left > 2:
        chain.append("atempo=2.0")
        left /= 2
    while left < 0.5:
        chain.append("atempo=0.5")
        left *= 2
    chain.append(f"atempo={left:g}")
    out, why = _make(full, label.replace(".", "_"), ["-vf", f"setpts=PTS/{f:g}", "-af", ",".join(chain)])
    return why or f"Made a {label} copy at {_short(out)}."


def cut_out_video(request):
    """Remove a section from the middle of a video inside the home folder and join what is left. Takes 'path<TAB>start<TAB>end' with times like 0:10 or 25. Makes <name>-cut.mp4 beside it, never over a file. Asks first."""
    parts = [p.strip() for p in request.split("\t")]
    if len(parts) != 3:
        return "Say which video and the section to remove, like: remove 0:10 to 0:15 from ~/Movies/a.mp4."
    full = _video(parts[0])
    if not full:
        return f"No video {parts[0]} I am allowed to open."
    start, end = parts[1], parts[2]
    if not (_TIME.match(start) and _TIME.match(end)) or _secs(end) <= _secs(start):
        return "Give the times like 0:10 and 0:15, with the end after the start."
    gone = f"between(t,{_secs(start):g},{_secs(end):g})"  # drop those frames and samples, then close the gap
    out, why = _make(full, "cut", ["-vf", f"select='not({gone})',setpts=N/FRAME_RATE/TB", "-af", f"aselect='not({gone})',asetpts=N/SR/TB"])
    return why or f"Removed {start} to {end} into {_short(out)}."


def compress_video(path):
    """Make a smaller copy of a video inside the home folder: <name>-small.mp4 beside it, at most 1280 wide, never over a file. Asks first."""
    full = _video(path)
    if not full:
        return f"No video {path.strip()} I am allowed to open."
    out, why = _make(full, "small", ["-vf", "scale='min(1280,iw)':-2", "-crf", "28", "-preset", "veryfast", "-b:a", "96k"])
    if why:
        return why
    if not os.path.exists(out):
        return f"Made a smaller copy at {_short(out)}."
    before, after = os.path.getsize(full), os.path.getsize(out)
    return f"Made a smaller copy at {_short(out)}: {tools_files._size(before)} down to {tools_files._size(after)}."


def still_frame(request):
    """Save one frame of a video inside the home folder as a .png. Takes 'path' (the first frame) or 'path<TAB>time' like 0:12 or 12. Makes <name>-frame.png beside it, never over a file. Asks first."""
    parts = [p.strip() for p in request.split("\t")]
    full = _video(parts[0])
    if not full:
        return f"No video {parts[0]} I am allowed to open."
    at = parts[1] if len(parts) == 2 else "0"
    if len(parts) > 2 or not _TIME.match(at):
        return "Give the time like 0:12 or 12, or just the video for its first frame."
    out = os.path.splitext(full)[0] + "-frame.png"
    if os.path.exists(out):
        return f"{_short(out)} already exists."
    if tools_files.HEADLESS:
        return f"Saved the frame at {at} as {_short(out)}."
    exe = _exe("ffmpeg")
    if not exe:
        return _NO_FFMPEG
    tmp = os.path.splitext(full)[0] + "-frame.part.png"
    try:
        subprocess.run([exe, "-hide_banner", "-loglevel", "error", "-ss", at, "-i", full, "-frames:v", "1", tmp], capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return "ffmpeg did not finish."
    if not os.path.exists(tmp) or os.path.getsize(tmp) == 0:
        if os.path.exists(tmp):
            os.remove(tmp)
        return f"There is no frame at {at} in {_short(full)}. Is the video that long?"
    os.replace(tmp, out)
    return f"Saved the frame at {at} as {_short(out)}."


_SONGS = (".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg")


def _duration(path):
    """A video's length in seconds (ffprobe), or 0.0 when ffprobe cannot say."""
    try:
        got = subprocess.run([_exe("ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                             capture_output=True, text=True, timeout=60).stdout
        return float(got.strip())
    except (OSError, subprocess.SubprocessError, TypeError, ValueError):
        return 0.0


def add_music(request):
    """Put a song under a video inside the home folder. Takes 'video<TAB>song' (.mp3, .m4a, .wav, .aac, .flac or .ogg). The song runs the video's length and fades out over the last 2 seconds; when the video has sound, the song sits under it, quieter. Makes <name>-music.mp4 beside it, picture copied untouched, never over a file. Asks first."""
    video, _, song = request.partition("\t")
    full = _video(video)
    if not full:
        return f"No video {video.strip()} I am allowed to open."
    track = _home(song) if song.strip() else None
    if not track or not os.path.isfile(track) or not track.lower().endswith(_SONGS):
        return f"No song {song.strip()} I am allowed to open (.mp3, .m4a, .wav, .aac, .flac or .ogg)."
    out = os.path.splitext(full)[0] + "-music.mp4"
    if os.path.exists(out):
        return f"{_short(out)} already exists."
    if tools_files.HEADLESS:
        return f"Put {_short(track)} under {_short(full)} in {_short(out)}."
    exe = _exe("ffmpeg")
    if not exe:
        return _NO_FFMPEG
    secs = _duration(full)
    fade = f",afade=t=out:st={max(0.0, secs - 2):.2f}:d=2" if secs > 2 else ""
    if _has_sound(full):
        flt = f"[1:a]volume=0.35{fade}[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]"
    else:
        flt = f"[1:a]apad{fade}[a]"  # a short song pads with silence; the length cap below ends it with the picture
    length = ["-t", f"{secs:.2f}"] if secs else ["-shortest"]
    tmp = out + ".part.mp4"
    try:
        done = subprocess.run([exe, "-hide_banner", "-loglevel", "error", "-i", full, "-i", track, "-filter_complex", flt, "-map", "0:v", "-map", "[a]",
                               "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", *length, tmp], capture_output=True, timeout=900)
    except (OSError, subprocess.SubprocessError):
        return "ffmpeg did not finish."
    if done.returncode != 0 or not os.path.exists(tmp):
        if os.path.exists(tmp):
            os.remove(tmp)
        return f"ffmpeg could not put {_short(track)} under {_short(full)}."
    os.replace(tmp, out)
    return f"Put {_short(track)} under {_short(full)} in {_short(out)}."


def _has_sound(path):
    """True when the video has an audio stream (ffprobe), False when not or when ffprobe cannot say."""
    exe = _exe("ffprobe")
    try:
        got = subprocess.run([exe, "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "csv=p=0", path],
                             capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError, TypeError):
        return False
    return bool(got.strip())


def join_videos(request):
    """Put two videos inside the home folder one after the other. Takes 'first<TAB>second'. Makes <first>-joined.mp4 beside the first, 1280x720 at 30 frames, never over a file. Both need sound or neither does. Asks first."""
    parts = [p.strip() for p in request.split("\t")]
    if len(parts) != 2:
        return "Say which two videos, like: join ~/Movies/a.mp4 and ~/Movies/b.mp4."
    first, second = _video(parts[0]), _video(parts[1])
    if not first or not second:
        return f"No video {parts[0] if not first else parts[1]} I am allowed to open."
    out = os.path.splitext(first)[0] + "-joined.mp4"
    if os.path.exists(out):
        return f"{_short(out)} already exists."
    if tools_files.HEADLESS:
        return f"Joined them into {_short(out)}."
    exe = _exe("ffmpeg")
    if not exe or not _exe("ffprobe"):
        return _NO_FFMPEG
    sound = _has_sound(first)
    if sound != _has_sound(second):
        return "One of them has sound and the other does not. Mute the first one with mute_video, or the other way round, and ask again."
    pic = "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p"
    if sound:
        aud = "aresample=44100,aformat=channel_layouts=stereo"
        graph = f"[0:v]{pic}[v0];[1:v]{pic}[v1];[0:a]{aud}[a0];[1:a]{aud}[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]"
        maps = ["-map", "[v]", "-map", "[a]", "-c:a", "aac"]
    else:
        graph = f"[0:v]{pic}[v0];[1:v]{pic}[v1];[v0][v1]concat=n=2:v=1:a=0[v]"
        maps = ["-map", "[v]"]
    tmp = out + ".part.mp4"
    try:
        done = subprocess.run([exe, "-hide_banner", "-loglevel", "error", "-i", first, "-i", second, "-filter_complex", graph, *maps, "-c:v", "libx264", tmp],
                              capture_output=True, timeout=1800)
    except (OSError, subprocess.SubprocessError):
        return "ffmpeg did not finish."
    if done.returncode != 0 or not os.path.exists(tmp):
        if os.path.exists(tmp):
            os.remove(tmp)
        return f"ffmpeg could not join {_short(first)} and {_short(second)}."
    os.replace(tmp, out)
    return f"Joined them into {_short(out)}."


_SUBS = (".srt", ".vtt")


def caption_video(request):
    """Add a captions track to a video inside the home folder. Takes 'video' (uses the .srt beside it, or writes <name>.srt there from her own Whisper transcript) or 'video<TAB>captions' (.srt or .vtt). Makes <name>-captioned.mp4 beside it, picture and sound copied untouched, never over a file. Asks first."""
    video, _, subs = request.partition("\t")
    full = _video(video)
    if not full:
        return f"No video {video.strip()} I am allowed to open."
    made = ""
    if subs.strip():
        sub = _home(subs)
    else:  # the same-name .srt/.vtt beside it, or one she writes there from her own transcript
        sub = next((c for c in (os.path.splitext(full)[0] + e for e in _SUBS) if os.path.isfile(c)), None)
        if not sub:
            sub, made = os.path.splitext(full)[0] + ".srt", "transcript"
    if not sub or (not made and not os.path.isfile(sub)) or not sub.lower().endswith(_SUBS):
        return f"No captions file {subs.strip()} I am allowed to open (.srt or .vtt)."
    out = os.path.splitext(full)[0] + "-captioned.mp4"
    if os.path.exists(out):
        return f"{_short(out)} already exists."
    if tools_files.HEADLESS:
        return f"Added the captions in {_short(out)}" + (f", from my transcript in {_short(sub)}." if made else ".")
    exe = _exe("ffmpeg")
    if not exe:
        return _NO_FFMPEG
    if made:
        if not _has_sound(full):
            return f"{_short(full)} has no sound, so there is nothing to caption."
        why = _write_srt(full, sub)
        if why:
            return why
    # ponytail: a captions track you turn on (QuickTime, iPhone, VLC), not burned in: Homebrew's ffmpeg has no libass
    tmp = out + ".part.mp4"
    try:
        done = subprocess.run([exe, "-hide_banner", "-loglevel", "error", "-i", full, "-i", sub, "-map", "0:v", "-map", "0:a?", "-map", "1:0",
                               "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng", tmp], capture_output=True, timeout=900)
    except (OSError, subprocess.SubprocessError):
        return "ffmpeg did not finish."
    if done.returncode != 0 or not os.path.exists(tmp):
        if os.path.exists(tmp):
            os.remove(tmp)
        return f"ffmpeg could not add {_short(sub)} to {_short(full)}."
    os.replace(tmp, out)
    told = f" I wrote them from what I heard into {_short(sub)}; fix any word there and ask again." if made else ""
    return f"Added the captions in {_short(out)}. Turn them on with the captions button when it plays.{told}"


def _stamp(t):
    """Seconds as an SRT time: 83.5 -> 00:01:23,500."""
    ms = int(round(float(t) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt_text(pieces):
    """[(start, end, text)] as the body of an .srt file."""
    return "".join(f"{i}\n{_stamp(a)} --> {_stamp(b)}\n{t}\n\n" for i, (a, b, t) in enumerate(pieces, 1))


def _write_srt(video, path):
    """Transcribe a video with Whisper (voice.segments) into an .srt at path, never over a file. "" or a plain reason."""
    if os.path.exists(path):
        return f"{_short(path)} already exists."
    try:
        import ram_guard
        import voice
        pieces = voice.segments(video)
    except ram_guard.NoRoom as e:
        return str(e)  # no room for Whisper: the reason, in plain words
    except Exception:  # noqa: BLE001 - no Whisper, no weights, a decode error: a reply, never a crash
        return "I could not transcribe it here, so there are no captions to add. Put a .srt beside it and ask again."
    if not pieces:
        return f"I heard no speech in {_short(video)}, so there is nothing to caption."
    with open(path, "w", encoding="utf-8") as f:
        f.write(srt_text(pieces))
    return ""


TOOLS = (video_info, trim_video, vertical_video, trim_audio, extract_audio, mute_video, make_gif, speed_video, cut_out_video, join_videos, caption_video)

_I = re.I
_EXT = r"(\S+\.(?:mp4|mov|m4v|mkv|webm))"
# (pattern, tool name, what to hand it), same shape as tools_files.ROUTES. Only a path ending in a video extension
# matches, so "trim my hedge" and "how long is the movie" stay with the other tools.
ROUTES = (
    (re.compile(r"^(?:how long is|what(?:'s| is) in|inspect) (?:the |my )?" + _EXT + "$", _I), "video_info", lambda m: m.group(1)),
    (re.compile(r"^(?:trim|cut|clip) (?:the |my )?" + _EXT + r" from (\S+) (?:to|until) (\S+)$", _I), "trim_video", lambda m: "\t".join(m.groups())),
    (re.compile(r"^make (?:the |my )?" + _EXT + r" (?:vertical|portrait)$", _I), "vertical_video", lambda m: m.group(1)),
    (re.compile(r"^make a (?:vertical|portrait) (?:version|copy) of (?:the |my )?" + _EXT + "$", _I), "vertical_video", lambda m: m.group(1)),
    (re.compile(r"^(?:trim|cut|clip) (?:the |my )?(\S+\.(?:mp3|m4a|wav|aac|flac|ogg)) from (\S+) (?:to|until) (\S+)$", _I), "trim_audio", lambda m: "\t".join(m.groups())),
    (re.compile(r"^(?:extract|pull|rip|get) (?:the )?(?:audio|sound) (?:out )?(?:of|from) (?:the |my )?" + _EXT + r"(?: (?:as|to|into) (?:an? )?\.?(mp3|m4a|wav))?$", _I), "extract_audio",
     lambda m: m.group(1) + "\t" + (m.group(2) or "mp3")),
    (re.compile(r"^(?:compress|shrink) (?:the |my )?" + _EXT + "$", _I), "compress_video", lambda m: m.group(1)),
    (re.compile(r"^make (?:the |my )?" + _EXT + " smaller$", _I), "compress_video", lambda m: m.group(1)),
    (re.compile(r"^(?:grab|save|get|take|pull) (?:a |the )?(?:still|frame|still frame|screenshot|picture) (?:of|from) (?:the |my )?" + _EXT + r"(?: at (\S+))?$", _I), "still_frame",
     lambda m: m.group(1) + ("\t" + m.group(2) if m.group(2) else "")),
    (re.compile(r"^screenshot (?:the |my )?" + _EXT + r" at (\S+)$", _I), "still_frame", lambda m: "\t".join(m.groups())),
    (re.compile(r"^(?:add|put) (?:the )?(?:song |music |track )?(\S+\.(?:mp3|m4a|wav|aac|flac|ogg)) (?:to|under|on|over|behind) (?:the |my )?" + _EXT + r"(?: as (?:background )?music)?$", _I), "add_music",
     lambda m: m.group(2) + "\t" + m.group(1)),
    (re.compile(r"^(?:add|put) (?:some )?(?:background )?music (?:to|under|on) (?:the |my )?" + _EXT + r" (?:using|with|from) (\S+\.(?:mp3|m4a|wav|aac|flac|ogg))$", _I), "add_music", lambda m: "\t".join(m.groups())),
    (re.compile(r"^(?:mute|silence) (?:the |my )?" + _EXT + "$", _I), "mute_video", lambda m: m.group(1)),
    (re.compile(r"^(?:remove|strip|drop) the (?:audio|sound) (?:from|of) (?:the |my )?" + _EXT + "$", _I), "mute_video", lambda m: m.group(1)),
    (re.compile(r"^(?:make|turn) (?:a |the |my )?(?:gif|animation) (?:of|from|out of) (?:the |my )?" + _EXT + r" from (\S+) (?:to|until) (\S+)$", _I), "make_gif", lambda m: "\t".join(m.groups())),
    (re.compile(r"^(?:make|turn) (?:a |the |my )?(?:gif|animation) (?:of|from|out of) (?:the |my )?" + _EXT + "$", _I), "make_gif", lambda m: m.group(1)),
    (re.compile(r"^(?:make|turn) (?:the |my )?" + _EXT + " into a gif$", _I), "make_gif", lambda m: m.group(1)),
    (re.compile(r"^(?:speed up|fast forward) (?:the |my )?" + _EXT + r"(?: (?:by|to|at))? (\d{1,2}(?:\.\d{1,2})?x?)$", _I), "speed_video", lambda m: "\t".join(m.groups())),
    (re.compile(r"^slow down (?:the |my )?" + _EXT + r" to (\d{1,2}(?:\.\d{1,2})?x?)$", _I), "speed_video", lambda m: "\t".join(m.groups())),
    (re.compile(r"^(?:remove|delete|cut out) (?:the part from |the section from |from )?(\S+) (?:to|until) (\S+) (?:from|of|in) (?:the |my )?" + _EXT + "$", _I), "cut_out_video",
     lambda m: "\t".join((m.group(3), m.group(1), m.group(2)))),
    (re.compile(r"^(?:join|merge|combine|stitch) (?:the |my )?" + _EXT + r" (?:and|with|to|then) (?:the |my )?" + _EXT + "$", _I), "join_videos", lambda m: "\t".join(m.groups())),
    (re.compile(r"^put (?:the |my )?" + _EXT + r" and (?:the |my )?" + _EXT + " together$", _I), "join_videos", lambda m: "\t".join(m.groups())),
    (re.compile(r"^(?:add|put) (?:the )?(?:captions|subtitles|subs) (?:to|on) (?:the |my )?" + _EXT + "$", _I), "caption_video", lambda m: m.group(1)),
    (re.compile(r"^(?:caption|subtitle) (?:the |my )?" + _EXT + "$", _I), "caption_video", lambda m: m.group(1)),
    (re.compile(r"^(?:add|put) (?:the )?(?:captions|subtitles|subs) (?:from )?(\S+\.(?:srt|vtt)) (?:to|on|into) (?:the |my )?" + _EXT + "$", _I), "caption_video", lambda m: m.group(2) + "\t" + m.group(1)),
    (re.compile(r"^(?:caption|subtitle) (?:the |my )?" + _EXT + r" (?:with|from|using) (\S+\.(?:srt|vtt))$", _I), "caption_video", lambda m: "\t".join(m.groups())),
)


def demo():
    """Self-check: the routes, the clock and the refusals, no ffmpeg run."""
    assert ROUTES[0][0].match("how long is ~/Movies/a.mov") and not ROUTES[0][0].match("how long is the movie")
    assert ROUTES[1][0].match("trim ~/Movies/a.mp4 from 0:10 to 0:25") and not ROUTES[1][0].match("trim my hedge")
    assert ROUTES[2][0].match("make ~/a.mp4 vertical") and ROUTES[3][0].match("make a vertical version of ~/a.mp4")
    by = lambda name: [r[0] for r in ROUTES if r[1] == name]
    assert by("mute_video")[0].match("mute ~/Movies/a.mp4") and by("mute_video")[1].match("remove the audio from ~/a.mov") and not by("mute_video")[0].match("mute the volume")
    assert by("make_gif")[0].match("make a gif of ~/a.mp4 from 0:10 to 0:15") and by("make_gif")[2].match("make ~/a.mov into a gif") and not by("make_gif")[2].match("make dinner into a gif")
    assert by("speed_video")[0].match("speed up ~/a.mp4 2x") and by("speed_video")[1].match("slow down ~/a.mp4 to 0.5x") and not by("speed_video")[0].match("speed up my laptop")
    assert by("cut_out_video")[0].match("remove 0:10 to 0:15 from ~/Movies/a.mp4") and not by("cut_out_video")[0].match("remove 0:10 to 0:15 from my notes")
    assert by("join_videos")[0].match("join ~/a.mp4 and ~/b.mov") and by("join_videos")[1].match("put ~/a.mp4 and ~/b.mp4 together") and not by("join_videos")[0].match("join the club")
    assert by("caption_video")[0].match("add captions to ~/a.mp4") and by("caption_video")[3].match("caption ~/a.mp4 with ~/a.srt") and not by("caption_video")[0].match("add captions to my photo")
    assert by("caption_video")[2].match("add subtitles from ~/a.srt to ~/a.mov").group(2) == "~/a.mov"
    assert "allowed" in caption_video("/etc/a.mp4") and "allowed" in caption_video("~/.ssh/a.mp4")
    assert _stamp(83.5) == "00:01:23,500" and srt_text([(0, 1.25, "hi")]) == "1\n00:00:00,000 --> 00:00:01,250\nhi\n\n"
    assert _secs("1:02:03") == 3723 and _secs("7.5") == 7.5
    assert _clock(83) == "1:23" and _clock(3725) == "1:02:05"
    assert "allowed" in video_info("~/.ssh/a.mp4") and "allowed" in vertical_video("/etc/a.mp4") and "allowed" in mute_video("~/.ssh/a.mp4") and "allowed" in make_gif("/etc/a.mp4") and "allowed" in speed_video("/etc/a.mp4\t2") and "allowed" in cut_out_video("/etc/a.mp4\t0\t1") and "allowed" in join_videos("/etc/a.mp4\t/etc/b.mp4")
    assert all(f.__doc__ for f in TOOLS)
    print("tools_video ok")


if __name__ == "__main__":
    demo()
