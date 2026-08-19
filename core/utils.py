import glob
import logging
import os
import platform
import shutil
import sys


#set up the shared logger used across all modules
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(module)s - %(message)s",
    handlers=[
        logging.FileHandler("subtitles.log", encoding="utf-8"),
        logging.StreamHandler(),
    ]
)

logger = logging.getLogger("subtitles-ro")


#find the whisper.cpp binary, checking the bundled folder first then common system paths
def find_whisper(base_dir):
    system = platform.system()
    local = os.path.join(base_dir, "whisper.cpp")

    candidates = []

    #build candidate paths based on the operating system
    if system == "Windows":
        candidates += [
            os.path.join(local, "build", "bin", "Release", "whisper-cli.exe"),
            os.path.join(local, "build", "bin", "whisper-cli.exe"),
            os.path.join(local, "build", "bin", "Release", "main.exe"),
        ]
    else:
        user = os.environ.get("USER", "")
        candidates += [
            os.path.join(local, "build", "bin", "whisper-cli"),
            os.path.join(local, "build", "bin", "main"),
            os.path.join(local, "main"),
            os.path.join(local, "whisper-cli"),
            "/usr/local/bin/whisper-cli",
            f"/home/{user}/whisper.cpp/build/bin/whisper-cli",
            f"/home/{user}/whisper.cpp/main",
        ]

    #return the first candidate that exists and can be executed
    for c in candidates:
        if os.path.exists(c) and os.access(c, os.X_OK):
            logger.debug(f"Whisper binary found: {c}")
            return c

    logger.warning("Whisper binary not found in any candidate path")
    return None


#find the first available ggml model file, preferring smaller models
def find_model(base_dir):
    models_dir = os.path.join(base_dir, "models")
    priority = ["ggml-base.bin", "ggml-small.bin", "ggml-medium.bin", "ggml-large.bin"]

    #check the local models folder first
    for name in priority:
        p = os.path.join(models_dir, name)
        if os.path.exists(p) and os.path.getsize(p) > 1_000_000:
            logger.debug(f"Model found: {p}")
            return p

    #also check inside the whisper.cpp subfolder
    for name in priority:
        p = os.path.join(base_dir, "whisper.cpp", "models", name)
        if os.path.exists(p) and os.path.getsize(p) > 1_000_000:
            logger.debug(f"Model found in whisper.cpp folder: {p}")
            return p

    logger.warning("No model found")
    return None


#return the path to ffmpeg or just the command name if it is already on PATH
def find_ffmpeg():
    found = shutil.which("ffmpeg")
    return found if found else "ffmpeg"


#find yt-dlp, also checking the pip scripts folder and user roaming path if it is not on PATH
def find_ytdlp():
    found = shutil.which("yt-dlp")
    if found:
        return found

    #pip installs user scripts next to the python executable
    scripts_dir = os.path.join(os.path.dirname(sys.executable), "Scripts")
    exe_name = "yt-dlp.exe" if platform.system() == "Windows" else "yt-dlp"
    candidate = os.path.join(scripts_dir, exe_name)
    if os.path.exists(candidate):
        logger.debug(f"yt-dlp found via python scripts dir: {candidate}")
        return candidate

    #also check the user-level roaming scripts path on windows
    pattern = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "Python", "Python3*", "Scripts", exe_name)
    matches = glob.glob(pattern)
    if matches:
        logger.debug(f"yt-dlp found via user roaming: {matches[0]}")
        return matches[0]

    logger.warning("yt-dlp not found")
    return None


#create all the directories in the list if they do not already exist
def ensure_dirs(dirs):
    for d in dirs:
        os.makedirs(d, exist_ok=True)


#convert a byte count to a human readable size string
def human_size(num_bytes):
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} TB"
