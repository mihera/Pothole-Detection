// ---- settings you can tweak ----
const SEND_WIDTH = 480;          // width of frames sent for live preview (smaller = faster)
const MAX_FPS = 12;              // upper cap so we don't hammer the server
const REPORT_MIN_CONF = 0.5;     // detection must be at least this confident to create a report
const REPORT_CONSECUTIVE = 2;    // ...in this many frames in a row
const REPORT_COOLDOWN_MS = 4000; // per class; the server ALSO removes duplicates
const COLORS = { pothole: "255,60,40", crack: "255,200,0" };

const $ = id => document.getElementById(id);
const video = $("video"), overlay = $("overlay"), ctx = overlay.getContext("2d");
const small = document.createElement("canvas");
let stream = null, running = false, pos = null, watchId = null;
let sent = 0, dups = 0, times = [], latencies = [];
const hits = { pothole: 0, crack: 0 }, lastReport = { pothole: 0, crack: 0 };
let reporting = false;

function showSupportProblem(msg) { const e = $("support"); e.style.display = "block"; e.textContent = msg; }
if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
  showSupportProblem("This browser cannot access the camera. Use Chrome (Android) or Safari (iPhone), and open the page over HTTPS.");
  $("start").disabled = true;
} else if (!window.isSecureContext) {
  showSupportProblem("Camera and GPS only work on HTTPS pages (or localhost). Open the deployed https:// link on your phone.");
}
$("conf").oninput = () => $("confv").textContent = (+$("conf").value).toFixed(2);

function log(msg, cls) {
  const l = $("log"); if (l.firstElementChild && l.firstElementChild.style.color) l.innerHTML = "";
  const d = document.createElement("div"); if (cls) d.className = cls;
  d.textContent = new Date().toLocaleTimeString() + "  " + msg; l.prepend(d);
}

function startGPS() {
  if (!navigator.geolocation) { $("gps").textContent = "unsupported"; return; }
  watchId = navigator.geolocation.watchPosition(p => {
    pos = p.coords;
    $("gps").innerHTML = `${pos.latitude.toFixed(5)}, ${pos.longitude.toFixed(5)}<br><small class="${pos.accuracy > 30 ? "bad" : "ok"}">±${pos.accuracy.toFixed(0)} m</small>`;
  }, err => {
    pos = null;
    $("gps").innerHTML = `<span class="bad">${err.code === 1 ? "permission denied" : "unavailable"}</span>`;
    log("GPS problem: " + err.message + " – reports will have no location.", "bad");
  }, { enableHighAccuracy: true, maximumAge: 1000, timeout: 15000 });
}

async function listCameras() {
  const devs = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === "videoinput");
  const sel = $("cameras"), cur = stream?.getVideoTracks()[0]?.getSettings().deviceId;
  sel.innerHTML = devs.map((d, i) => `<option value="${d.deviceId}" ${d.deviceId === cur ? "selected" : ""}>${d.label || "Camera " + (i + 1)}</option>`).join("");
}

async function startCamera(deviceId) {
  if (stream) stream.getTracks().forEach(t => t.stop());
  const video_c = deviceId ? { deviceId: { exact: deviceId } } : { facingMode: { ideal: "environment" } };
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: { ...video_c, width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false });
  } catch (e) {
    const msg = e.name === "NotAllowedError" ? "Camera permission was denied. Allow camera access in the browser settings and reload."
      : e.name === "NotFoundError" ? "No camera found on this device." : "Could not start camera: " + e.message;
    showSupportProblem(msg); throw e;
  }
  video.srcObject = stream; await video.play();
  await new Promise(r => video.videoWidth ? r() : (video.onloadedmetadata = r));
  overlay.width = video.videoWidth; overlay.height = video.videoHeight;
  await listCameras();
}

function drawDetections(dets) {
  ctx.clearRect(0, 0, overlay.width, overlay.height);
  const W = overlay.width, H = overlay.height, fs = Math.max(14, W / 40);
  ctx.font = `bold ${fs}px sans-serif`; ctx.lineWidth = Math.max(2, W / 400);
  for (const d of dets) {
    const rgb = COLORS[d.class] || "0,255,0";
    ctx.beginPath();
    d.polygon.forEach(([x, y], i) => i ? ctx.lineTo(x * W, y * H) : ctx.moveTo(x * W, y * H));
    ctx.closePath(); ctx.fillStyle = `rgba(${rgb},0.4)`; ctx.fill(); ctx.strokeStyle = `rgb(${rgb})`; ctx.stroke();
    const label = `${d.class} ${(d.confidence * 100).toFixed(0)}% ${d.severity}`;
    const x = Math.min(...d.polygon.map(p => p[0])) * W, y = Math.max(fs + 4, Math.min(...d.polygon.map(p => p[1])) * H);
    const w = ctx.measureText(label).width + 8;
    ctx.fillStyle = `rgb(${rgb})`; ctx.fillRect(x, y - fs - 2, w, fs + 6);
    ctx.fillStyle = "#000"; ctx.fillText(label, x + 4, y);
  }
}

function frameBlob(maxW, quality) {
  const w = Math.min(maxW, video.videoWidth), h = Math.round(video.videoHeight * w / video.videoWidth);
  small.width = w; small.height = h; small.getContext("2d").drawImage(video, 0, 0, w, h);
  return new Promise(r => small.toBlob(r, "image/jpeg", quality));
}

function updateFps(rt) {
  const now = performance.now(); times.push(now); latencies.push(rt);
  if (times.length > 20) { times.shift(); latencies.shift(); }
  if (times.length > 2) {
    const fps = (times.length - 1) / ((times[times.length - 1] - times[0]) / 1000);
    $("fps").textContent = fps.toFixed(1);
    $("fpsnote").innerHTML = fps >= 5 ? '<span class="ok">≥5 target met</span>' : '<span class="bad">below 5 target</span>';
    $("lat").textContent = (latencies.reduce((a, b) => a + b) / latencies.length).toFixed(0) + " ms";
  }
}

async function maybeReport(dets) {
  const now = Date.now();
  for (const cls of ["pothole", "crack"]) {
    const ok = dets.some(d => d.class === cls && d.confidence >= REPORT_MIN_CONF);
    hits[cls] = ok ? hits[cls] + 1 : 0;
  }
  const cls = ["pothole", "crack"].find(c => hits[c] >= REPORT_CONSECUTIVE && now - lastReport[c] > REPORT_COOLDOWN_MS);
  if (!cls || reporting) return;
  reporting = true; lastReport[cls] = now; hits[cls] = 0;
  try {
    const blob = await frameBlob(1280, 0.9);           // higher-quality frame for the saved photo
    const fd = new FormData(); fd.append("file", blob, "frame.jpg");
    if (pos) { fd.append("latitude", pos.latitude); fd.append("longitude", pos.longitude); }
    const res = await fetch("https://roadwatch-backend-faaf.onrender.com/report", { method: "POST", body: fd });
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || "HTTP " + res.status);
    const j = await res.json();
    j.reports.forEach(r => { sent++; log(`REPORT #${r.id}: ${r.class_name}, ${r.severity}, ${(r.confidence * 100).toFixed(0)}%${pos ? "" : " (no GPS)"}`, "ok"); });
    j.duplicates.forEach(d => { dups++; log(`Duplicate ${d.class_name} of #${d.duplicate_of} ignored – ${d.reason}`); });
    $("rep").textContent = `${sent} / ${dups}`;
  } catch (e) { log("Report failed: " + e.message, "bad"); }
  finally { reporting = false; }
}

async function loop() {
  const minGap = 1000 / MAX_FPS;
  while (running) {
    const t0 = performance.now();
    try {
      const blob = await frameBlob(SEND_WIDTH, 0.6);
      const fd = new FormData(); fd.append("file", blob, "f.jpg"); fd.append("conf", $("conf").value);
      const res = await fetch("https://roadwatch-backend-faaf.onrender.com/predict", { method: "POST", body: fd });
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || "HTTP " + res.status);
      const j = await res.json();
      drawDetections(j.detections);
      $("det").textContent = j.detections.length ? j.detections.map(d => d.class).join(", ") : "none";
      updateFps(performance.now() - t0);
      maybeReport(j.detections);
    } catch (e) {
      log("Prediction failed: " + e.message, "bad"); await new Promise(r => setTimeout(r, 1500));
    }
    const wait = minGap - (performance.now() - t0);
    if (wait > 0) await new Promise(r => setTimeout(r, wait));
  }
}

$("start").onclick = async () => {
  try { await startCamera(); } catch { return; }
  startGPS(); running = true; $("start").disabled = true; $("stop").disabled = false;
  times = []; latencies = []; loop();
};
$("stop").onclick = () => {
  running = false; stream?.getTracks().forEach(t => t.stop());
  if (watchId != null) navigator.geolocation.clearWatch(watchId);
  ctx.clearRect(0, 0, overlay.width, overlay.height); $("start").disabled = false; $("stop").disabled = true;
};
$("cameras").onchange = async e => { if (running) await startCamera(e.target.value); };
