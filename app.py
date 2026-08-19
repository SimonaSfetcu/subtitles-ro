import json
import os
import queue
import shutil
import threading
import uuid
import webbrowser
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request, send_file

from core.downloader import download_media
from core.transcribe import one_reencode, two_convert_wav, three_run_whisper
from core.translate import translate_srt
from core.utils import ensure_dirs, find_ffmpeg, find_model, find_whisper, logger

BASE_DIR = str(Path(__file__).parent)
TEMP_DIR = os.path.join(BASE_DIR, "temp")
MODELS_DIR = os.path.join(BASE_DIR, "models")

app = Flask(__name__, template_folder="ui/templates", static_folder="ui/static")
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024 * 1024


#manages the active jobs and the progress queues used to stream updates to the browser
class JobManager:
    def __init__(self):
        self._registry = {}

    #create a new job with a unique id and return that id
    def new(self):
        job_id = str(uuid.uuid4())
        self._registry[job_id] = queue.Queue()
        return job_id

    #return the queue for an existing job, or None if the job does not exist
    def get_queue(self, job_id):
        return self._registry.get(job_id)

    #remove the job from the registry once the pipeline is done
    def drop(self, job_id):
        self._registry.pop(job_id, None)


jobs = JobManager()


#step 1 - check that ffmpeg, whisper and a model are all present before starting
def one_check_deps(log):
    ffmpeg = find_ffmpeg()
    if not shutil.which(ffmpeg):
        log("ffmpeg not found. Install it and make sure it is on PATH.", "error")
        return None, None, None

    whisper_bin = find_whisper(BASE_DIR)
    if not whisper_bin:
        log("whisper.cpp binary not found. Run setup.sh or setup.bat to build it.", "error")
        return None, None, None

    model = find_model(BASE_DIR)
    if not model:
        log("No whisper model found in models/. Run setup.sh or setup.bat to download it.", "error")
        return None, None, None

    logger.info(f"Dependencies OK | ffmpeg: {ffmpeg} | whisper: {whisper_bin} | model: {model}")
    return ffmpeg, whisper_bin, model


#step 2 - get the media from the source, either re-encoding an upload or downloading from a url
def two_acquire_media(source_type, source_value, upload_path, job_dir, job_id, ffmpeg, log):
    has_video = False
    media_path = None

    if source_type == "file":
        log("Processing uploaded file...")
        mp4_out = os.path.join(job_dir, "video.mp4")

        #re-encode the upload to a browser compatible mp4
        if one_reencode(ffmpeg, upload_path, mp4_out, log):
            media_path = mp4_out
            has_video = True
        else:
            #if re-encode failed use the original upload as the audio source
            media_path = upload_path

    elif source_type == "url":
        #download the video or audio from the url
        media_path = download_media(source_value, job_dir, job_id, log)
        if not media_path:
            return None, False
        has_video = str(media_path).endswith(".mp4")

    logger.debug(f"Media acquired: {media_path}, has_video: {has_video}")
    return media_path, has_video


#step 3 - extract audio and run whisper to get an english srt
def three_transcribe(media_path, job_dir, ffmpeg, whisper_bin, model, log):
    wav = os.path.join(job_dir, "audio.wav")

    #extract a 16khz mono wav from the media file
    if not two_convert_wav(ffmpeg, media_path, wav, log):
        return None

    #run whisper.cpp to transcribe the audio to english
    en_srt = three_run_whisper(whisper_bin, model, wav, job_dir, log)

    logger.debug(f"Transcription result: {en_srt}")
    return en_srt


#step 4 - translate the english srt to romanian and return the output path
def four_translate(en_srt, job_dir, log):
    ro_srt = os.path.join(job_dir, "subtitles.ro.srt")
    ok = translate_srt(en_srt, ro_srt, log)

    logger.debug(f"Translation result: {ro_srt if ok else 'failed'}")

    if not ok:
        return None
    return ro_srt


#the main pipeline that runs each step in order inside a background thread
def run_pipeline(job_id, source_type, source_value, upload_path):
    q = jobs.get_queue(job_id)
    job_dir = os.path.join(TEMP_DIR, job_id)
    os.makedirs(job_dir, exist_ok=True)

    def log(msg, status="info"):
        q.put({"message": msg, "status": status})

    logger.info(f"Pipeline started for job: {job_id}, source: {source_type}")

    #check that all required tools are present
    ffmpeg, whisper_bin, model = one_check_deps(log)
    if not ffmpeg:
        q.put({"error": True, "message": "Missing dependencies. Check the log above."})
        return

    #get the media from the source
    media_path, has_video = two_acquire_media(source_type, source_value, upload_path, job_dir, job_id, ffmpeg, log)
    if not media_path:
        q.put({"error": True, "message": "Could not acquire media."})
        return

    #transcribe the audio to english subtitles
    en_srt = three_transcribe(media_path, job_dir, ffmpeg, whisper_bin, model, log)
    if not en_srt:
        q.put({"error": True, "message": "Transcription failed."})
        return

    #translate the english subtitles to romanian
    ro_srt = four_translate(en_srt, job_dir, log)
    if not ro_srt:
        q.put({"error": True, "message": "Translation failed."})
        return

    logger.info(f"Pipeline finished for job: {job_id}")

    q.put({
        "done": True,
        "message": "Subtitrările în română sunt gata!",
        "status": "success",
        "srt_file": "subtitles.ro.srt",
        "has_video": has_video,
        "video_file": "video.mp4" if has_video else None,
    })


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    source_type = request.form.get("source_type", "")
    upload_path = None

    if source_type == "file":
        f = request.files.get("video_file")
        if not f or not f.filename:
            return jsonify({"error": "No file provided"}), 400

        #create the job first so the upload dir and the job id are in sync
        job_id = jobs.new()
        upload_dir = os.path.join(TEMP_DIR, job_id)
        os.makedirs(upload_dir, exist_ok=True)
        suffix = os.path.splitext(f.filename)[1] or ".mp4"
        upload_path = os.path.join(upload_dir, f"upload{suffix}")
        f.save(upload_path)
        source_value = upload_path

    elif source_type == "url":
        url = request.form.get("url", "").strip()
        if not url:
            return jsonify({"error": "No URL provided"}), 400

        job_id = jobs.new()
        source_value = url

    else:
        return jsonify({"error": "Invalid source_type"}), 400

    #start the pipeline in a background thread
    t = threading.Thread(target=run_pipeline, args=(job_id, source_type, source_value, upload_path), daemon=True)
    t.start()

    return jsonify({"job_id": job_id})


@app.route("/progress/<job_id>")
def progress(job_id):
    def _stream():
        q = jobs.get_queue(job_id)
        if not q:
            yield f"data: {json.dumps({'error': True, 'message': 'Job not found'})}\n\n"
            return
        while True:
            try:
                msg = q.get(timeout=45)
                yield f"data: {json.dumps(msg)}\n\n"
                if msg.get("done") or msg.get("error"):
                    break
            except queue.Empty:
                yield "data: {\"ping\": true}\n\n"

    return Response(_stream(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.route("/download/<job_id>/<filename>")
def download(job_id, filename):
    #only allow the two expected output filenames to prevent path traversal
    allowed = {"subtitles.ro.srt", "video.mp4"}
    if filename not in allowed:
        return "Not allowed", 403
    file_path = os.path.join(TEMP_DIR, job_id, filename)
    if not os.path.exists(file_path):
        return "File not found", 404
    return send_file(file_path, as_attachment=True, download_name=filename)


if __name__ == "__main__":
    ensure_dirs([TEMP_DIR, MODELS_DIR])
    threading.Timer(1.2, lambda: webbrowser.open("http://127.0.0.1:5757")).start()
    print("\n  Subtitles-RO running at http://127.0.0.1:5757")
    print("  Press Ctrl+C to stop.\n")
    app.run(host="127.0.0.1", port=5757, debug=False, threaded=True)
