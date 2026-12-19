const SEV = { minor: "#f4b400", moderate: "#fb8c00", severe: "#e53935" };
const API_BASE = "https://roadwatch-backend-faaf.onrender.com";

function imageUrl(path) {
  return path.startsWith("http") ? path : API_BASE + path;
}
const map = L.map("map").setView([20.59, 78.96], 5);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19, attribution: "&copy; OpenStreetMap contributors" }).addTo(map);

const reports = new Map();   // id -> report
const markers = new Map();   // id -> leaflet marker
let fittedOnce = false;

const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function popupHtml(r) {
  const gps = r.latitude != null ? `${r.latitude.toFixed(6)}, ${r.longitude.toFixed(6)}` : "not available";
  return `<div class="popup"><a href="${r.image_url}" target="_blank"><img src="${imageUrl(r.image_url)}" alt="annotated"></a>
  <table><tr><td><b>Type</b></td><td>${esc(r.class_name)}</td></tr>
  <tr><td><b>Severity</b></td><td>${esc(r.severity)} (mask ${r.area_percent.toFixed(2)}% of image)</td></tr>
  <tr><td><b>Confidence</b></td><td>${(r.confidence * 100).toFixed(1)}%</td></tr>
  <tr><td><b>Time</b></td><td>${new Date(r.created_at).toLocaleString()}</td></tr>
  <tr><td><b>GPS</b></td><td>${gps}</td></tr></table></div>`;
}

function addMarker(r) {
  if (r.latitude == null || markers.has(r.id)) return;
  const icon = L.divIcon({ className: "", iconSize: [26, 26], iconAnchor: [13, 13], popupAnchor: [0, -12],
    html: `<div class="pin ${r.class_name}" style="background:${SEV[r.severity]}"></div>` });
  const m = L.marker([r.latitude, r.longitude], { icon }).addTo(map).bindPopup(popupHtml(r), { minWidth: 250 });
  markers.set(r.id, m);
}

function renderStats() {
  const all = [...reports.values()];
  const c = f => all.filter(f).length;
  document.getElementById("s-total").textContent = all.length;
  document.getElementById("s-pothole").textContent = c(r => r.class_name === "pothole");
  document.getElementById("s-crack").textContent = c(r => r.class_name === "crack");
  for (const s of ["minor", "moderate", "severe"]) document.getElementById("s-" + s).textContent = c(r => r.severity === s);
}

function renderList() {
  const el = document.getElementById("list");
  const all = [...reports.values()].sort((a, b) => b.id - a.id).slice(0, 25);
  if (!all.length) { el.innerHTML = '<div class="empty">No detections yet.<br>Open the Live Camera page on your phone and walk!</div>'; return; }
  el.innerHTML = all.map(r => `<div class="item" data-id="${r.id}"><img src="${imageUrl(r.image_url)}" alt="">
   <div><b>${esc(r.class_name)}</b> <span class="badge ${r.severity}">${esc(r.severity)}</span><br>
   <small>${new Date(r.created_at).toLocaleTimeString()} · ${(r.confidence * 100).toFixed(0)}%${r.latitude == null ? " · no GPS" : ""}</small></div></div>`).join("");
  el.querySelectorAll(".item").forEach(n => n.onclick = () => {
    const r = reports.get(+n.dataset.id), m = markers.get(+n.dataset.id);
    if (m) { map.setView(m.getLatLng(), Math.max(map.getZoom(), 17)); m.openPopup(); }
  });
}

function addReport(r, fit) {
  reports.set(r.id, r); addMarker(r); renderStats(); renderList();
  if (fit && r.latitude != null) {
    if (!fittedOnce) { map.setView([r.latitude, r.longitude], 17); fittedOnce = true; }
    markers.get(r.id)?.openPopup();
  }
}

async function loadInitial() {
  try {
    const res = await fetch("https://roadwatch-backend-faaf.onrender.com/reports");
    if (!res.ok) throw new Error("HTTP " + res.status);
    (await res.json()).forEach(r => addReport(r, false));
    const pts = [...markers.values()].map(m => m.getLatLng());
    if (pts.length) { map.fitBounds(L.latLngBounds(pts).pad(0.2), { maxZoom: 17 }); fittedOnce = true; }
  } catch (e) {
    document.getElementById("list").innerHTML = `<div class="err">Could not load reports: ${esc(e.message)}</div>`;
  }
  renderStats(); renderList();
}

function connectWS() {
  const status = document.getElementById("conn");
  const ws = new WebSocket("wss://roadwatch-backend-faaf.onrender.com/ws");
  ws.onopen = () => { status.className = "ok"; status.textContent = "● Live"; };
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.type === "new_report") addReport(m.report, true); };
  ws.onclose = () => { status.className = "warn"; status.textContent = "Disconnected – reconnecting…"; setTimeout(connectWS, 2000); };
  ws.onerror = () => ws.close();
  setInterval(() => { if (ws.readyState === 1) ws.send("ping"); }, 25000);   // keeps the connection alive on free hosts
}

loadInitial().then(connectWS);
