/* ── Subtitles-RO · main.js ─────────────────────────────────────────────── */

"use strict";

// ── Strings ───────────────────────────────────────────────────────────────────

const STRINGS = {
  ro: {
    header_sub:    "Generează subtitrări românești din orice video sau link",
    tab_file:      "Fișier local",
    tab_url:       "Link internet",
    drop_title:    "Trage fișierul video aici",
    drop_or:       "sau",
    drop_click:    "fă click pentru a selecta",
    drop_formats:  "MP4 · MKV · AVI · MOV · WEBM și altele",
    btn_generate:  "Generează subtitrări",
    url_label:     "YouTube sau orice URL de video",
    results_title: "Subtitrările sunt gata!",
    dl_srt:        "Descarcă .SRT",
    dl_video:      "Descarcă video",
    btn_reset:     "Generează alt video",
    error_title:   "Eroare",
    btn_retry:     "Încearcă din nou",
    footer:        "Subtitles-RO — rulează local · folosește whisper.cpp + Google Translate",
    starting:      "Se pornește...",
    processing:    "Se procesează…",
    done:          "Gata!",
    finished:      "Finalizat",
    net_error:     "Eroare de rețea",
    conn_error:    "Conexiunea cu serverul a fost întreruptă.",
    preview_na:    "(previzualizare indisponibilă)",
    clear_file:    "Elimină fișierul",
    clear_url:     "Șterge",
  },
  en: {
    header_sub:    "Generate Romanian subtitles from any video or link",
    tab_file:      "Local file",
    tab_url:       "Internet link",
    drop_title:    "Drag your video file here",
    drop_or:       "or",
    drop_click:    "click to select",
    drop_formats:  "MP4 · MKV · AVI · MOV · WEBM and more",
    btn_generate:  "Generate subtitles",
    url_label:     "YouTube or any video URL",
    results_title: "Subtitles are ready!",
    dl_srt:        "Download .SRT",
    dl_video:      "Download video",
    btn_reset:     "Generate another",
    error_title:   "Error",
    btn_retry:     "Try again",
    footer:        "Subtitles-RO — runs locally · uses whisper.cpp + Google Translate",
    starting:      "Starting...",
    processing:    "Processing…",
    done:          "Done!",
    finished:      "Finished",
    net_error:     "Network error",
    conn_error:    "Connection to server was interrupted.",
    preview_na:    "(preview unavailable)",
    clear_file:    "Remove file",
    clear_url:     "Clear",
  },
};

// ── Language ──────────────────────────────────────────────────────────────────

let currentLang = localStorage.getItem("lang") || "ro";

function t(key) {
  return STRINGS[currentLang][key] ?? STRINGS.ro[key] ?? key;
}

function applyLang(lang) {
  currentLang = lang;
  localStorage.setItem("lang", lang);
  document.documentElement.lang = lang;
  langToggle.textContent = lang === "ro" ? "EN" : "RO";

  document.querySelectorAll("[data-i18n]").forEach(el => {
    const key = el.dataset.i18n;
    if (STRINGS[lang][key] !== undefined) el.textContent = STRINGS[lang][key];
  });

  clearFile.title = t("clear_file");
  clearUrl.title  = t("clear_url");
}

// ── DOM refs ─────────────────────────────────────────────────────────────────

const langToggle   = document.getElementById("langToggle");
const sourceTabs   = document.getElementById("sourceTabs");
const panelFile    = document.getElementById("panel-file");
const panelUrl     = document.getElementById("panel-url");

const dropZone       = document.getElementById("dropZone");
const fileInput      = document.getElementById("fileInput");
const fileChosen     = document.getElementById("fileChosen");
const fileChosenName = document.getElementById("fileChosenName");
const clearFile      = document.getElementById("clearFile");
const btnFile        = document.getElementById("btnFile");

const urlInput  = document.getElementById("urlInput");
const clearUrl  = document.getElementById("clearUrl");
const btnUrl    = document.getElementById("btnUrl");

const progressSection = document.getElementById("progressSection");
const progressTitle   = document.getElementById("progressTitle");
const progressBar     = document.getElementById("progressBar");
const progressSpinner = document.getElementById("progressSpinner");
const logBox          = document.getElementById("logBox");

const resultsSection = document.getElementById("resultsSection");
const srtPreview     = document.getElementById("srtPreview");
const dlSrt          = document.getElementById("dlSrt");
const dlVideo        = document.getElementById("dlVideo");
const btnReset       = document.getElementById("btnReset");

const errorSection = document.getElementById("errorSection");
const errorMsg     = document.getElementById("errorMsg");
const btnRetry     = document.getElementById("btnRetry");

// ── State ─────────────────────────────────────────────────────────────────────

let activeTab    = "file";
let chosenFile   = null;
let currentJobId = null;
let eventSource  = null;
let progressPct  = 5;

const PROGRESS_STEPS = {
  "Processing uploaded file":   10,
  "Re-encoding to MP4":         15,
  "Downloading":                15,
  "Download complete":          30,
  "Extracting audio":           35,
  "Converting to WAV":          35,
  "Audio extracted":            45,
  "Transcribing":               50,
  "Transcription complete":     75,
  "Translating":                80,
  "Translation complete":       95,
};

// ── Language toggle ───────────────────────────────────────────────────────────

langToggle.addEventListener("click", () => {
  applyLang(currentLang === "ro" ? "en" : "ro");
});

// ── Tab switching ─────────────────────────────────────────────────────────────

sourceTabs.addEventListener("click", (e) => {
  const btn = e.target.closest(".tab-btn");
  if (!btn) return;
  const tab = btn.dataset.tab;
  if (tab === activeTab) return;
  activeTab = tab;

  sourceTabs.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");

  panelFile.classList.toggle("d-none", tab !== "file");
  panelUrl.classList.toggle("d-none",  tab !== "url");
});

// ── File drop zone ────────────────────────────────────────────────────────────

dropZone.addEventListener("click", () => fileInput.click());
dropZone.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") fileInput.click(); });

["dragenter", "dragover"].forEach(ev =>
  dropZone.addEventListener(ev, (e) => { e.preventDefault(); dropZone.classList.add("dragover"); })
);
["dragleave", "drop"].forEach(ev =>
  dropZone.addEventListener(ev, () => dropZone.classList.remove("dragover"))
);

dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  const file = e.dataTransfer?.files?.[0];
  if (file) applyFile(file);
});

fileInput.addEventListener("change", () => {
  if (fileInput.files[0]) applyFile(fileInput.files[0]);
});

function applyFile(file) {
  chosenFile = file;
  fileChosenName.textContent = `${file.name}  (${humanSize(file.size)})`;
  fileChosen.classList.remove("d-none");
  btnFile.disabled = false;
}

clearFile.addEventListener("click", () => {
  chosenFile = null;
  fileInput.value = "";
  fileChosen.classList.add("d-none");
  fileChosenName.textContent = "";
  btnFile.disabled = true;
});

// ── URL input ─────────────────────────────────────────────────────────────────

urlInput.addEventListener("input", () => {
  btnUrl.disabled = urlInput.value.trim().length < 5;
});

clearUrl.addEventListener("click", () => {
  urlInput.value = "";
  btnUrl.disabled = true;
  urlInput.focus();
});

// ── Submit ────────────────────────────────────────────────────────────────────

btnFile.addEventListener("click", () => {
  if (!chosenFile) return;
  const fd = new FormData();
  fd.append("source_type", "file");
  fd.append("video_file", chosenFile);
  startJob(fd);
});

btnUrl.addEventListener("click", () => {
  const url = urlInput.value.trim();
  if (!url) return;
  const fd = new FormData();
  fd.append("source_type", "url");
  fd.append("url", url);
  startJob(fd);
});

async function startJob(formData) {
  showSection("progress");
  logBox.innerHTML = "";
  progressPct = 5;
  setProgress(5, t("starting"));

  try {
    const res = await fetch("/generate", { method: "POST", body: formData });
    const data = await res.json();

    if (data.error) { showError(data.error); return; }
    currentJobId = data.job_id;
    listenProgress(currentJobId);
  } catch (err) {
    showError(`${t("net_error")}: ${err.message}`);
  }
}

// ── SSE progress listener ─────────────────────────────────────────────────────

function listenProgress(jobId) {
  if (eventSource) eventSource.close();
  eventSource = new EventSource(`/progress/${jobId}`);

  eventSource.onmessage = (e) => {
    const msg = JSON.parse(e.data);
    if (msg.ping) return;

    if (msg.error) {
      eventSource.close();
      showError(msg.message);
      return;
    }

    if (msg.message) {
      addLogLine(msg.message, msg.status || "info");
      for (const [key, pct] of Object.entries(PROGRESS_STEPS)) {
        if (msg.message.toLowerCase().includes(key.toLowerCase()) && pct > progressPct) {
          progressPct = pct;
          break;
        }
      }
      setProgress(progressPct, msg.message);
    }

    if (msg.done) {
      eventSource.close();
      setProgress(100, t("done"));
      setTimeout(() => showResults(jobId, msg), 600);
    }
  };

  eventSource.onerror = () => {
    eventSource.close();
    showError(t("conn_error"));
  };
}

// ── Results ───────────────────────────────────────────────────────────────────

async function showResults(jobId, msg) {
  showSection("results");

  dlSrt.href = `/download/${jobId}/subtitles.ro.srt`;

  if (msg.has_video && msg.video_file) {
    dlVideo.href = `/download/${jobId}/${msg.video_file}`;
    dlVideo.classList.remove("d-none");
  } else {
    dlVideo.classList.add("d-none");
  }

  try {
    const r = await fetch(`/download/${jobId}/subtitles.ro.srt`);
    const text = await r.text();
    srtPreview.textContent = text.split("\n").slice(0, 30).join("\n") + "\n…";
  } catch (_) {
    srtPreview.textContent = t("preview_na");
  }
}

// ── Reset ─────────────────────────────────────────────────────────────────────

btnReset.addEventListener("click", reset);
btnRetry.addEventListener("click", reset);

function reset() {
  if (eventSource) { eventSource.close(); eventSource = null; }
  currentJobId = null;
  chosenFile = null;
  fileInput.value = "";
  fileChosen.classList.add("d-none");
  fileChosenName.textContent = "";
  btnFile.disabled = true;
  urlInput.value = "";
  btnUrl.disabled = true;
  dlVideo.classList.add("d-none");
  showSection("input");
  setProgress(0, "");
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function showSection(section) {
  progressSection.classList.add("d-none");
  resultsSection.classList.add("d-none");
  errorSection.classList.add("d-none");
  panelFile.classList.add("d-none");
  panelUrl.classList.add("d-none");
  sourceTabs.classList.add("d-none");

  if (section === "input") {
    sourceTabs.classList.remove("d-none");
    panelFile.classList.toggle("d-none", activeTab !== "file");
    panelUrl.classList.toggle("d-none",  activeTab !== "url");
  } else if (section === "progress") {
    progressSection.classList.remove("d-none");
    progressSpinner.style.display = "";
    progressTitle.textContent = t("processing");
  } else if (section === "results") {
    progressSpinner.style.display = "none";
    progressTitle.textContent = t("finished");
    progressSection.classList.remove("d-none");
    resultsSection.classList.remove("d-none");
  } else if (section === "error") {
    progressSpinner.style.display = "none";
    progressSection.classList.remove("d-none");
    errorSection.classList.remove("d-none");
  }
}

function setProgress(pct, label) {
  progressBar.style.width = `${pct}%`;
  if (label) progressTitle.textContent = label;
}

const LOG_ICONS = {
  info:    "bi-info-circle",
  success: "bi-check-circle-fill",
  warning: "bi-exclamation-triangle-fill",
  error:   "bi-x-circle-fill",
};

function addLogLine(text, status = "info") {
  const icon = LOG_ICONS[status] || LOG_ICONS.info;
  const p = document.createElement("p");
  p.className = `log-line ${status}`;
  p.innerHTML = `<i class="bi ${icon} log-icon"></i><span class="log-text">${escHtml(text)}</span>`;
  logBox.appendChild(p);
  logBox.scrollTop = logBox.scrollHeight;
}

function showError(msg) {
  errorMsg.textContent = msg;
  showSection("error");
}

function escHtml(s) {
  return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
}

function humanSize(bytes) {
  const units = ["B","KB","MB","GB"];
  let i = 0;
  while (bytes >= 1024 && i < units.length - 1) { bytes /= 1024; i++; }
  return `${bytes.toFixed(1)} ${units[i]}`;
}

// ── Init ──────────────────────────────────────────────────────────────────────

applyLang(currentLang);
