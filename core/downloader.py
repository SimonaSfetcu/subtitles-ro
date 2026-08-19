import os
import subprocess

from core.utils import logger, human_size, find_ytdlp


#try to download the full video up to 720p and return the output path
def one_download_video(ytdlp, url, video_out, log):
    logger.debug(f"Attempting video download: {url}")

    cmd = [
        ytdlp,
        "-f", "bestvideo[ext=mp4][height<=720]+bestaudio[ext=m4a]/best[ext=mp4][height<=720]/best",
        "--merge-output-format", "mp4",
        "--no-part",
        "-o", video_out,
        url,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    #check that the video file was created and is large enough to be valid
    if os.path.exists(video_out) and os.path.getsize(video_out) > 100_000:
        size = human_size(os.path.getsize(video_out))
        logger.info(f"Video download successful: {size}")
        log(f"Video downloaded ({size})", "success")
        return video_out

    logger.warning(f"Video download failed or file too small\n{result.stderr[-400:]}")
    return None


#fallback to audio only when the full video is not available
def two_download_audio(ytdlp, url, audio_out, log):
    log("Video unavailable, falling back to audio-only...", "warning")
    logger.debug(f"Attempting audio-only download: {url}")

    cmd = [
        ytdlp,
        "-x", "--audio-format", "mp3",
        "--no-part",
        "-o", audio_out,
        url,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    #check that the audio file was created and is large enough to be valid
    if os.path.exists(audio_out) and os.path.getsize(audio_out) > 10_000:
        size = human_size(os.path.getsize(audio_out))
        logger.info(f"Audio download successful: {size}")
        log(f"Audio downloaded ({size})", "success")
        return audio_out

    logger.error(f"Audio download failed\n{result.stderr[-400:]}")
    log(f"Download failed:\n{result.stderr[-400:]}", "error")
    return None


#download media from a url, trying video first then audio as a fallback
def download_media(url, job_dir, job_id, log):
    #check that yt-dlp is installed and accessible
    ytdlp = find_ytdlp()
    if not ytdlp:
        log("yt-dlp not found. Install it with: pip install yt-dlp", "error")
        return None

    video_out = os.path.join(job_dir, f"{job_id}.mp4")
    audio_out = os.path.join(job_dir, f"{job_id}.mp3")

    log("Downloading video...")

    #try video first
    result = one_download_video(ytdlp, url, video_out, log)
    if result:
        return result

    #fall back to audio if video failed
    result = two_download_audio(ytdlp, url, audio_out, log)
    return result
