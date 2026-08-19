import os
import shutil
import subprocess

from core.utils import logger


#re-encode an uploaded file to a browser compatible mp4
def one_reencode(ffmpeg, source, mp4_out, log):
    log("Re-encoding to MP4...")
    logger.debug(f"Re-encoding: {source} -> {mp4_out}")

    result = subprocess.run(
        [
            ffmpeg, "-y", "-i", source,
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            mp4_out,
        ],
        capture_output=True,
        text=True,
    )

    #check that the output file was created and has a reasonable size
    if os.path.exists(mp4_out) and os.path.getsize(mp4_out) > 50_000:
        logger.info("Re-encode successful")
        log("Re-encode successful", "success")
        return True

    logger.warning(f"Re-encode failed\n{result.stderr[-400:]}")
    log("Re-encode failed, will use original file", "warning")
    return False


#convert any media file to a 16khz mono wav so whisper can process it
def two_convert_wav(ffmpeg, source, wav_out, log):
    log("Extracting audio (16 kHz mono WAV)...")
    logger.debug(f"Converting to WAV: {source} -> {wav_out}")

    result = subprocess.run(
        [ffmpeg, "-y", "-i", source, "-ar", "16000", "-ac", "1", wav_out],
        capture_output=True,
        text=True,
    )

    #check that the wav file was created
    if not os.path.exists(wav_out):
        logger.error(f"WAV conversion failed\n{result.stderr[-400:]}")
        log(f"ffmpeg error:\n{result.stderr[-600:]}", "error")
        return False

    logger.info(f"WAV conversion successful, size: {os.path.getsize(wav_out)} bytes")
    log("Audio extracted", "success")
    return True


#run whisper.cpp on the wav and return the path to the generated srt
def three_run_whisper(whisper_bin, model, wav, out_dir, log):
    log("Transcribing with whisper.cpp (this may take several minutes)...")
    logger.debug(f"Running whisper: {whisper_bin} with model: {model}")

    result = subprocess.run(
        [whisper_bin, "-m", model, "-l", "en", "-f", wav, "-osrt", "--max-len", "0"],
        capture_output=True,
        text=True,
    )

    #whisper.cpp can write the srt to different locations depending on the version
    candidates = [
        wav + ".srt",
        os.path.splitext(wav)[0] + ".srt",
        os.path.join(out_dir, os.path.splitext(os.path.basename(wav))[0] + ".srt"),
    ]

    logger.debug(f"Checking for SRT in: {candidates}")

    #find the generated srt file and move it to the job directory
    for p in candidates:
        if os.path.exists(p) and os.path.getsize(p) > 10:
            target = os.path.join(out_dir, "transcription.en.srt")
            if p != target:
                shutil.move(p, target)
            logger.info(f"SRT found and moved to: {target}")
            log("Transcription complete", "success")
            return target

    logger.error(f"No SRT produced\nStdout: {result.stdout[-400:]}\nStderr: {result.stderr[-400:]}")
    log(f"Whisper output:\n{(result.stdout + result.stderr)[-800:]}", "warning")
    log("Transcription failed — no SRT produced", "error")
    return None
