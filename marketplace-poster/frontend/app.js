const API = "";

// ── Image handling ────────────────────────────────────────────────────────────
const dropZone = document.getElementById("drop-zone");
const imageInput = document.getElementById("images");
const previews = document.getElementById("image-previews");

dropZone.addEventListener("click", () => imageInput.click());
dropZone.addEventListener("dragover", e => { e.preventDefault(); dropZone.classList.add("over"); });
dropZone.addEventListener("dragleave", () => dropZone.classList.remove("over"));
dropZone.addEventListener("drop", e => {
  e.preventDefault();
  dropZone.classList.remove("over");
  addFiles(e.dataTransfer.files);
});
imageInput.addEventListener("change", () => addFiles(imageInput.files));

let selectedFiles = [];

function addFiles(fileList) {
  for (const f of fileList) {
    if (!f.type.startsWith("image/")) continue;
    selectedFiles.push(f);
    const img = document.createElement("img");
    img.src = URL.createObjectURL(f);
    previews.appendChild(img);
  }
}

// ── Form submit ───────────────────────────────────────────────────────────────
const form = document.getElementById("listing-form");
const submitBtn = document.getElementById("submit-btn");
const formError = document.getElementById("form-error");

form.addEventListener("submit", async e => {
  e.preventDefault();
  formError.classList.add("hidden");

  const checkedPlatforms = [...form.querySelectorAll("input[type=checkbox]:checked")].map(c => c.value);
  if (checkedPlatforms.length === 0) {
    showError("Select at least one platform.");
    return;
  }

  const fd = new FormData();
  fd.append("title",       form.title.value.trim());
  fd.append("description", form.description.value.trim());
  fd.append("price",       form.price.value);
  fd.append("condition",   form.condition.value);
  fd.append("category",    form.category.value.trim());
  fd.append("platforms",   checkedPlatforms.join(","));
  for (const f of selectedFiles) fd.append("images", f);

  submitBtn.disabled = true;
  submitBtn.textContent = "Posting…";

  try {
    const res = await fetch(`${API}/api/listings`, { method: "POST", body: fd });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail ?? "Server error");
    }
    const listing = await res.json();
    form.reset();
    selectedFiles = [];
    previews.innerHTML = "";
    await loadListings();
    document.getElementById("listings-section").scrollIntoView({ behavior: "smooth" });
  } catch (err) {
    showError(err.message);
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Post Listing";
  }
});

function showError(msg) {
  formError.textContent = msg;
  formError.classList.remove("hidden");
}

// ── Listings display ──────────────────────────────────────────────────────────
const container = document.getElementById("listings-container");

async function loadListings() {
  try {
    const res = await fetch(`${API}/api/listings`);
    const listings = await res.json();
    renderListings(listings);
  } catch {
    container.innerHTML = `<p class="muted">Could not load listings.</p>`;
  }
}

function renderListings(listings) {
  if (!listings.length) {
    container.innerHTML = `<p class="muted">No listings yet.</p>`;
    return;
  }
  container.innerHTML = listings.map(listingCard).join("");

  container.querySelectorAll(".retry-btn").forEach(btn => {
    btn.addEventListener("click", async () => {
      const { listingId, platform } = btn.dataset;
      btn.disabled = true;
      btn.textContent = "…";
      await fetch(`${API}/api/listings/${listingId}/retry?platform=${platform}`, { method: "POST" });
      await loadListings();
    });
  });
}

function listingCard(l) {
  const images = l.images.map(f =>
    `<img src="/uploads/${f}" alt="" loading="lazy" />`
  ).join("");

  const statuses = l.posts.map(p => platformBadge(l.id, p)).join("");

  return `
    <div class="listing-card">
      <div class="listing-header">
        <span class="listing-title">${esc(l.title)}</span>
        <span class="listing-price">$${Number(l.price).toFixed(2)}</span>
      </div>
      <div class="listing-meta">${esc(l.condition)} · ${esc(l.category)} · ${formatDate(l.created_at)}</div>
      ${images ? `<div class="listing-images">${images}</div>` : ""}
      <div class="platform-statuses">${statuses}</div>
    </div>`;
}

function platformBadge(listingId, post) {
  const labels = { ebay: "eBay", facebook: "Facebook", mercari: "Mercari" };
  const name = labels[post.platform] ?? post.platform;
  const cls = `badge-${post.status}`;
  const link = post.platform_url ? ` <a href="${esc(post.platform_url)}" target="_blank" rel="noopener">↗</a>` : "";
  const retry = post.status === "failed"
    ? ` <button class="btn-sm retry-btn" data-listing-id="${listingId}" data-platform="${post.platform}">Retry</button>`
    : "";
  const title = post.error ? ` title="${esc(post.error)}"` : "";
  return `<span class="platform-badge ${cls}"${title}><span class="badge-dot"></span>${name}${link}${retry}</span>`;
}

// ── Utilities ─────────────────────────────────────────────────────────────────
function esc(str) {
  return String(str ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
}

function formatDate(iso) {
  try { return new Date(iso + "Z").toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }); }
  catch { return iso; }
}

// ── Poll for status updates while any listing is pending ──────────────────────
let pollTimer = null;

function schedulePoll(listings) {
  const hasPending = listings.some(l => l.posts.some(p => p.status === "pending"));
  clearTimeout(pollTimer);
  if (hasPending) pollTimer = setTimeout(loadListings, 4000);
}

const _origRender = renderListings;
async function loadListings() {
  try {
    const res = await fetch(`${API}/api/listings`);
    const listings = await res.json();
    _origRender(listings);
    schedulePoll(listings);
  } catch {
    container.innerHTML = `<p class="muted">Could not load listings.</p>`;
  }
}

loadListings();
