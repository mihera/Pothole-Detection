const $ = id => document.getElementById(id);
let file = null;
const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const COLORS = { pothole: "255,60,40", crack: "255,200,0" };

function setFile(f) {
  if (!f) return;
  if (!f.type.startsWith("image/")) { showErr("Please choose an image file (JPG or PNG)."); return; }
  file = f; $("go").disabled = false; showErr(""); $("orig").src = URL.createObjectURL(f);
  $("drop").firstChild.textContent = "Selected: " + f.name;
}
function showErr(m) { const e = $("error"); e.style.display = m ? "block" : "none"; e.textContent = m; }

$("file").onchange = e => setFile(e.target.files[0]);
const drop = $("drop");
drop.ondragover = e => { e.preventDefault(); drop.classList.add("over"); };
drop.ondragleave = () => drop.classList.remove("over");
drop.ondrop = e => { e.preventDefault(); drop.classList.remove("over"); setFile(e.dataTransfer.files[0]); };

function drawMasks(dets, w, h) {
  const c = $("maskview"); c.width = w; c.height = h; const g = c.getContext("2d");
  g.fillStyle = "#000"; g.fillRect(0, 0, w, h);
  for (const d of dets) {
    g.beginPath(); d.polygon.forEach(([x, y], i) => i ? g.lineTo(x * w, y * h) : g.moveTo(x * w, y * h)); g.closePath();
    g.fillStyle = `rgb(${COLORS[d.class]})`; g.fill();
  }
}

$("go").onclick = async () => {
  if (!file) return;
  $("go").disabled = true; $("status").innerHTML = '<span class="spinner"></span>Detecting…'; showErr("");
  try {
    const fd = new FormData(); fd.append("file", file); fd.append("annotated", "true");
    const res = await fetch("https://roadwatch-backend-faaf.onrender.com/predict", {
    method: "POST",
    body: fd
});
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || "Server error " + res.status);
    const j = await res.json();
    // Save detection as a report
let saveMessage = "";

try {
  const reportFd = new FormData();
  reportFd.append("file", file);

  const reportRes = await fetch(
    "https://roadwatch-backend-faaf.onrender.com/report",
    {
      method: "POST",
      body: reportFd
    }
  );

  if (!reportRes.ok) throw new Error("Report saving failed");

  const reportData = await reportRes.json();
  saveMessage = reportData.status === "created"
    ? " Report saved successfully!"
    : " Report status: " + reportData.status;

} catch (err) {
  saveMessage = " Detection worked, but saving failed.";
}
    $("results").style.display = "block";
    $("annot").src = j.annotated_image;
    drawMasks(j.detections, j.image_width, j.image_height);
    $("counts").innerHTML = [["Total", j.detection_count], ["Potholes", j.counts.pothole], ["Cracks", j.counts.crack], ["Inference (ms)", j.inference_ms]]
      .map(([l, n]) => `<div class="card stat"><div class="n">${n}</div><div class="l">${l}</div></div>`).join("");
    $("table").innerHTML = j.detections.length ? `<table class="t"><tr><th>Class</th><th>Confidence</th><th>Severity</th><th>Mask area</th></tr>` +
      j.detections.map(d => `<tr><td>${esc(d.class)}</td><td>${(d.confidence * 100).toFixed(1)}%</td><td><span class="badge ${d.severity}">${esc(d.severity)}</span></td><td>${d.area_percent.toFixed(2)}%</td></tr>`).join("") + "</table>"
      : '<div class="empty">No potholes or cracks detected in this image.</div>';
    $("status").textContent = saveMessage;
  } catch (e) { showErr("Detection failed: " + e.message); $("status").textContent = ""; }
  finally { $("go").disabled = false; }
};
