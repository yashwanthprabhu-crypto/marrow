/* copied from previous static/app.js, minimal changes */
const $ = (id) => document.getElementById(id);

function prettyJson(obj) {
  try {
    return JSON.stringify(obj, null, 2);
  } catch {
    return String(obj);
  }
}

let toastTimer = null;
function toast(title, body) {
  const el = $("toast");
  $("toastTitle").textContent = title;
  $("toastBody").textContent = body || "";
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (el.hidden = true), 4200);
}

function buildQuery() {
  const params = new URLSearchParams();
  params.set("page", $("page").value || "1");
  params.set("limit", $("limit").value || "20");
  const year = $("year").value;
  const language = $("language").value;
  if (year) params.set("year", year);
  if (language) params.set("language", language);
  params.set("sort_by", $("sort_by").value);
  params.set("order", $("order").value);

  const adv = [
    ["title", "f_title"],
    ["original_title", "f_original_title"],
    ["overview", "f_overview"],
    ["status", "f_status"],
    ["homepage", "f_homepage"],
    ["original_language", "f_original_language"],
    ["languages", "f_languages"],
    ["genre_id", "f_genre_id"],
    ["production_company_id", "f_production_company_id"],
    ["rating_min", "f_rating_min"],
    ["rating_max", "f_rating_max"],
    ["vote_count_min", "f_vote_count_min"],
    ["vote_count_max", "f_vote_count_max"],
    ["budget_min", "f_budget_min"],
    ["budget_max", "f_budget_max"],
    ["revenue_min", "f_revenue_min"],
    ["revenue_max", "f_revenue_max"],
    ["runtime_min", "f_runtime_min"],
    ["runtime_max", "f_runtime_max"],
    ["release_year_min", "f_release_year_min"],
    ["release_year_max", "f_release_year_max"],
  ];
  for (const [k, id] of adv) {
    const el = $(id);
    if (!el) continue;
    const v = (el.value ?? "").toString().trim();
    if (v) params.set(k, v);
  }
  return params;
}

function escapeHtml(str) {
  return str
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function valOr(obj, keys) {
  for (const k of keys) {
    const v = obj?.[k];
    if (v !== undefined && v !== null && String(v).trim() !== "") return v;
  }
  return "";
}

function fmtDate(s) {
  if (!s) return "";
  try {
    const d = new Date(s);
    if (Number.isNaN(d.getTime())) return String(s);
    return d.toISOString().slice(0, 10);
  } catch {
    return String(s);
  }
}

function renderTable(items) {
  const tbody = $("moviesTbody");
  if (!tbody) return;
  tbody.innerHTML = "";

  for (const it of items) {
    const title = valOr(it, ["title", "original_title"]);
    const year = valOr(it, ["release_year", "year"]);
    const lang = valOr(it, ["original_language", "language"]);
    const rating = it?.rating ?? "";
    const votes = it?.vote_count ?? "";
    const release = fmtDate(it?.release_date);
    const status = it?.status ?? "";
    const budget = it?.budget ?? "";
    const revenue = it?.revenue ?? "";
    const runtime = it?.runtime ?? it?.duration_min ?? "";
    const homepage = it?.homepage ?? "";

    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><div style="font-weight:700">${escapeHtml(String(title))}</div><div class="muted">${escapeHtml(String(it?.id || ""))}</div></td>
      <td>${escapeHtml(String(year))}</td>
      <td><span class="badge">${escapeHtml(String(lang))}</span></td>
      <td>${escapeHtml(String(rating))}</td>
      <td>${escapeHtml(String(votes))}</td>
      <td>${escapeHtml(String(release))}</td>
      <td>${status ? `<span class="badge badge-ok">${escapeHtml(String(status))}</span>` : ""}</td>
      <td>${escapeHtml(String(budget))}</td>
      <td>${escapeHtml(String(revenue))}</td>
      <td>${escapeHtml(String(runtime))}</td>
      <td>${homepage ? `<a class="link" href="${escapeHtml(String(homepage))}" target="_blank" rel="noreferrer">open</a>` : ""}</td>
    `;
    tbody.appendChild(tr);
  }
}

async function fetchMovies() {
  $("stats").textContent = "Loading…";
  $("fetchBtn").disabled = true;
  try {
    const params = buildQuery();
    const res = await fetch("/api/movies?" + params.toString());
    const data = await res.json();
    $("moviesResult").textContent = prettyJson(data);
    const total = data?.total ?? 0;
    const items = data?.items ?? [];
    $("stats").textContent = `Showing ${items.length} of ${total}`;

    const tableWrap = $("tableWrap");
    const emptyState = $("emptyState");
    if (items.length > 0) {
      if (emptyState) emptyState.hidden = true;
      if (tableWrap) tableWrap.hidden = false;
      renderTable(items);
    } else {
      if (tableWrap) tableWrap.hidden = true;
      if (emptyState) emptyState.hidden = false;
      const tbody = $("moviesTbody");
      if (tbody) tbody.innerHTML = "";
    }
  } catch (e) {
    $("stats").textContent = "Failed to load.";
    toast("Query failed", e?.message || String(e));
  } finally {
    $("fetchBtn").disabled = false;
  }
}

async function pollTask(taskId, maxMs = 5 * 60 * 1000) {
  const start = Date.now();
  $("taskHint").hidden = false;
  while (Date.now() - start < maxMs) {
    try {
      const res = await fetch("/api/task-status/" + encodeURIComponent(taskId));
      const data = await res.json();
      $("uploadResult").textContent = prettyJson(data);
      if (data?.status === "SUCCESS") {
        toast("Ingestion complete", "Background import finished.");
        $("taskHint").hidden = true;
        await fetchMovies();
        return;
      }
      if (data?.status === "FAILURE") {
        toast("Ingestion failed", "Check Celery worker logs.");
        $("taskHint").hidden = true;
        return;
      }
    } catch {}
    await new Promise((r) => setTimeout(r, 1000));
  }
  toast("Still running", "Task polling timed out; you can refresh status manually.");
}

function uploadWithProgress(url, formData) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", url, true);
    xhr.responseType = "json";
    xhr.upload.onprogress = (evt) => {
      if (!evt.lengthComputable) return;
      $("uploadProgress").hidden = false;
      const pct = Math.max(1, Math.min(100, Math.round((evt.loaded / evt.total) * 100)));
      $("uploadProgressBar").style.width = pct + "%";
    };
    xhr.onload = () => {
      $("uploadProgressBar").style.width = "100%";
      setTimeout(() => {
        $("uploadProgress").hidden = true;
        $("uploadProgressBar").style.width = "0%";
      }, 350);
      const ok = xhr.status >= 200 && xhr.status < 300;
      if (!ok) return reject(new Error(`Upload failed (${xhr.status})`));
      resolve(xhr.response ?? xhr.responseText);
    };
    xhr.onerror = () => reject(new Error("Network error"));
    xhr.send(formData);
  });
}

async function handleUpload(e) {
  e.preventDefault();
  $("btnUpload").disabled = true;
  $("uploadResult").textContent = "Uploading…";
  $("taskHint").hidden = true;
  try {
    const file = $("file").files?.[0];
    if (!file) throw new Error("Please choose a CSV file.");
    const bg = $("background").checked;
    const url = bg ? "/api/upload-csv?background=true" : "/api/upload-csv";
    const fd = new FormData();
    fd.append("file", file);
    const data = await uploadWithProgress(url, fd);
    $("uploadResult").textContent = prettyJson(data);
    if (bg && data?.task_id) pollTask(data.task_id);
    else await fetchMovies();
  } catch (e2) {
    $("uploadResult").textContent = prettyJson({ error: e2?.message || String(e2) });
    toast("Upload failed", e2?.message || String(e2));
  } finally {
    $("btnUpload").disabled = false;
  }
}

function clearOutputs() {
  $("uploadResult").textContent = "(no upload yet)";
  $("moviesResult").textContent = "(no response yet)";
  $("stats").textContent = "";
  $("taskHint").hidden = true;
  const tableWrap = $("tableWrap");
  const emptyState = $("emptyState");
  if (tableWrap) tableWrap.hidden = true;
  if (emptyState) emptyState.hidden = false;
  const tbody = $("moviesTbody");
  if (tbody) tbody.innerHTML = "";
}

window.addEventListener("DOMContentLoaded", () => {
  $("uploadForm").addEventListener("submit", handleUpload);
  $("fetchBtn").addEventListener("click", fetchMovies);
  $("btnRefresh").addEventListener("click", fetchMovies);
  $("btnClear").addEventListener("click", clearOutputs);
});

