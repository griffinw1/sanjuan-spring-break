// San Juan Spring Break: static site, no build step.
// Edit these two constants when the repo or voting page changes.
const REPO_URL = "https://github.com/griffinw1/sanjuan-spring-break";
// Votes live in a free no-login key/value store (keyvalue.immanuel.co): one key per person (their slug),
// value = up to 3 option ids joined by "~" (a pair's id is its two listing ids joined by "_").
const KV_BASE = "https://keyvalue.immanuel.co/api/KeyVal";
const KV_APP = "va3p6x28";

const GROUP_SIZE = 12;
const BRANCH = "main";

(function () {
  "use strict";

  const $ = (sel) => document.querySelector(sel);
  const PAGE = document.body.dataset.page || "main"; // "main" (within 5 km of downtown) or "far" (beachfront + farther out)
  const state = { all: [], listings: [], people: [], votes: {}, picks: [], byKey: {}, loaded: false };
  const ORD = ["1st", "2nd", "3rd"];
  const idFromUrl = (u) => (String(u || "").split("?")[0].replace(/\/+$/, "").split("/").pop() || "").replace(/[^A-Za-z0-9]/g, "");
  const optKey = (l) => (l.kind === "pair" && Array.isArray(l.units) ? l.units.map((u) => idFromUrl(u.url)).sort().join("_") : idFromUrl(l.url));
  const firstName = (p) => String(p.name || p.slug || "?").trim();

  const esc = (v) =>
    String(v == null ? "" : v).replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));

  const safeUrl = (u) => (/^https?:\/\//i.test(String(u || "")) ? String(u) : "");
  const num = (v) => (typeof v === "number" && isFinite(v) ? v : v != null && v !== "" && isFinite(+v) ? +v : null);
  const money = (v) => {
    const n = num(v);
    return n == null ? "?" : "$" + n.toLocaleString("en-US", { maximumFractionDigits: n < 1000 ? 2 : 0, minimumFractionDigits: 0 });
  };
  const normDates = (s) => String(s || "").replace(/[–—]/g, "-").replace(/\s+/g, " ").trim().toLowerCase();
  // Price for a date window: the listing's own dates, or its "alt" window if that matches.
  const windowFor = (l, dates) => {
    if (!dates || normDates(l.dates) === normDates(dates)) return { dates: l.dates, total: num(l.total) };
    if (l.alt && normDates(l.alt.dates) === normDates(dates)) return { dates: l.alt.dates, total: num(l.alt.total) };
    return null;
  };
  const split = (t) => (t == null ? null : Math.round((t / GROUP_SIZE) * 100) / 100);
  // Per person is always total / GROUP_SIZE (falls back to per_person if total is missing).
  const perPerson = (l, dates) => {
    const w = windowFor(l, dates);
    if (w && w.total != null) return split(w.total);
    return w ? num(l.per_person) : null;
  };
  const hasPool = (l) =>
    ["private", "shared", "yes"].includes(String(l.pool || "").toLowerCase()) ||
    (Array.isArray(l.units) && l.units.some((u) => ["private", "shared", "yes"].includes(String(u.pool || "").toLowerCase())));
  function blobUrl(path) {
    return REPO_URL.replace(/\/+$/, "") + "/blob/" + BRANCH + "/" + path;
  }

  async function getJSON(path) {
    const res = await fetch(path, { cache: "no-cache" });
    if (!res.ok) throw new Error(path + ": HTTP " + res.status);
    return res.json();
  }

  // ---------- Rendering ----------

  const SOURCE_LABEL = { airbnb: "Airbnb", vrbo: "VRBO" };
  const POOL_LABEL = { private: "Private pool", shared: "Shared pool", yes: "Pool", none: "No pool" };

  function sourceBadge(src) {
    const s = String(src || "").toLowerCase();
    return s ? `<span class="badge ${esc(s)}">${esc(SOURCE_LABEL[s] || src)}</span>` : "";
  }
  function poolBadge(pool) {
    const p = String(pool || "none").toLowerCase();
    return `<span class="badge pool-${esc(p)}">${esc(POOL_LABEL[p] || "Pool: " + pool)}</span>`;
  }
  function photoBox(l) {
    const src = safeUrl(l.photo);
    if (src) return `<img src="${esc(src)}" alt="" loading="lazy" decoding="async" onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'ph',textContent:'PR'}))">`;
    return `<div class="ph" aria-hidden="true">PR</div>`;
  }
  function stats(l) {
    const cell = (k, v) => `<div><dt>${k}</dt><dd>${v == null || v === "" ? "–" : esc(v)}</dd></div>`;
    return `<dl class="stats">${cell("Bedrooms", l.bedrooms)}${cell("Beds", l.beds)}${cell("Baths", l.baths)}${cell("Sleeps", l.sleeps)}</dl>`;
  }
  function ratingText(l) {
    const r = num(l.rating);
    if (r == null) return "No rating yet";
    const n = num(l.reviews);
    return `${r.toFixed(2).replace(/0$/, "")}${n != null ? ` · ${n.toLocaleString()} reviews` : ""}`;
  }
  function linkBtn(url, label) {
    const u = safeUrl(url);
    return u ? `<a class="btn" href="${esc(u)}" target="_blank" rel="noopener">${esc(label)}</a>` : "";
  }

  // ---------- Beds ----------
  const BED_ORDER = ["king", "queen", "double", "single", "bunk", "sofa bed", "air mattress", "floor mattress", "hammock", "crib", "other"];
  const BED_LABEL = { king: "king", queen: "queen", double: "double/full", single: "single/twin", bunk: "bunk", "sofa bed": "sofa bed", "air mattress": "air mattress", "floor mattress": "floor mattress", hammock: "hammock", crib: "crib", other: "other" };
  function bedsBox(l) {
    const c = l.bed_counts || {};
    const types = BED_ORDER.filter((k) => c[k]);
    if (!types.length) return `<div class="beds-box"><strong>Bed types:</strong> <span class="note">not listed by the host, ask before booking</span></div>`;
    const chips = types.map((k) => `<span>${esc(c[k])} ${esc(BED_LABEL[k])}</span>`).join("");
    const rooms = Array.isArray(l.bed_rooms) ? l.bed_rooms : [];
    return `<div class="beds-box"><strong>Beds by type</strong><div class="bt">${chips}</div>
      ${num(l.bed_people) ? `<div class="note">About ${esc(l.bed_people)} people if couples share king/queen/double/sofa beds and each bunk sleeps 2.</div>` : ""}
      ${rooms.length ? `<details><summary>Room by room</summary><ul>${rooms.map((r) => `<li><b>${esc(r.room)}:</b> ${esc(r.beds)}</li>`).join("")}</ul></details>` : ""}</div>`;
  }

  // ---------- Map ----------
  let map = null, markerLayer = null, markersByRank = {};
  const NIGHTLIFE = [18.452, -66.066];
  function renderMap() {
    if (!window.L || !$("#map")) return;
    if (!map) {
      map = L.map("map", { scrollWheelZoom: false, tap: true });
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      }).addTo(map);
      L.marker(NIGHTLIFE, { icon: L.divIcon({ className: "", html: '<div class="star">★</div>', iconSize: [26, 26], iconAnchor: [13, 13] }), zIndexOffset: 1000 })
        .bindPopup("<b>Condado / Santurce nightlife</b><br>La Placita, Calle Loíza and Condado are all within ~2 km of here.").addTo(map);
      markerLayer = L.layerGroup().addTo(map);
    }
    markerLayer.clearLayers(); markersByRank = {};
    const pts = [];
    state.listings.forEach((l) => {
      const spots = l.kind === "pair" && Array.isArray(l.units) ? l.units.filter((u) => num(u.lat) != null) : num(l.lat) != null ? [l] : [];
      spots.forEach((p) => {
        const pool = String(l.pool || "none").toLowerCase();
        const mine = state.picks.indexOf(optKey(l)) >= 0;
        const icon = L.divIcon({ className: "", html: `<div class="pin ${esc(pool)}${mine ? " mine" : ""}">${esc(l.rank)}</div>`, iconSize: [28, 28], iconAnchor: [14, 14] });
        const c = l.bed_counts || {};
        const beds = BED_ORDER.filter((k) => c[k]).map((k) => c[k] + " " + BED_LABEL[k]).join(", ");
        const html = `<b>#${esc(l.rank)} ${esc(l.name)}</b><br>${esc(l.area || "")}${num(l.km) != null ? " · " + esc(num(l.km).toFixed(1)) + " km to nightlife" : ""}<br>
          <b>${money(perPerson(l))}</b> / person · ${money(l.total)} total<br>
          ${esc(POOL_LABEL[pool] || "Pool?")} · ${esc(l.bedrooms ?? "?")} BR · ${esc(l.beds ?? "?")} beds${beds ? "<br>" + esc(beds) : ""}<br>
          <a href="#opt-${esc(l.rank)}">See details ↓</a> · ${safeUrl(l.url) ? `<a href="${esc(safeUrl(l.url))}" target="_blank" rel="noopener">Listing ↗</a>` : ""}`;
        const mk = L.marker([num(p.lat), num(p.lng)], { icon, zIndexOffset: -num(l.rank) }).bindPopup(html).addTo(markerLayer);
        if (!markersByRank[l.rank]) markersByRank[l.rank] = mk;
        pts.push([num(p.lat), num(p.lng)]);
      });
    });
    if (pts.length && !map._fitted) { map.fitBounds(L.latLngBounds(pts.concat([NIGHTLIFE])).pad(0.08)); map._fitted = true; }
  }

  // ---------- Mini map (static OSM tiles, no JS map per card) ----------
  const MZ = 14, HALF_W = 260, HALF_H = 80;
  const worldPx = (lat, lng) => {
    const n = 256 * Math.pow(2, MZ), r = (lat * Math.PI) / 180;
    return [((lng + 180) / 360) * n, ((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * n];
  };
  function miniMap(l) {
    const lat = num(l.lat), lng = num(l.lng);
    if (lat == null || lng == null) return "";
    const [px, py] = worldPx(lat, lng);
    const tiles = [];
    for (let tx = Math.floor((px - HALF_W) / 256); tx <= Math.floor((px + HALF_W) / 256); tx++)
      for (let ty = Math.floor((py - HALF_H) / 256); ty <= Math.floor((py + HALF_H) / 256); ty++)
        tiles.push(`<img src="https://tile.openstreetmap.org/${MZ}/${tx}/${ty}.png" alt="" loading="lazy" style="left:calc(50% + ${Math.round(tx * 256 - px)}px);top:calc(50% + ${Math.round(ty * 256 - py)}px)">`);
    const [nx, ny] = worldPx(NIGHTLIFE[0], NIGHTLIFE[1]);
    const dx = Math.round(nx - px), dy = Math.round(ny - py);
    const star = Math.abs(dx) < HALF_W - 10 && Math.abs(dy) < HALF_H - 10 ? `<span class="mm-star" style="left:calc(50% + ${dx}px);top:calc(50% + ${dy}px)" title="Nightlife">★</span>` : "";
    return `<button type="button" class="minimap" data-rank="${esc(l.rank)}" aria-label="Show #${esc(l.rank)} on the big map">${tiles.join("")}${star}<span class="mm-pin"></span>
      <span class="mm-cap">${esc(l.area || "")}${num(l.km) != null ? " · " + esc(num(l.km).toFixed(1)) + " km to nightlife ★" : ""}</span></button>`;
  }
  function focusOnMap(rank) {
    const m = markersByRank[rank];
    if (!map || !m) return;
    $("#map-sec").scrollIntoView({ behavior: "smooth", block: "start" });
    map.setView(m.getLatLng(), 15);
    m.openPopup();
  }

  function card(l, dates) {
    const isPair = l.kind === "pair" && Array.isArray(l.units) && l.units.length;
    const units = isPair ? l.units : [];
    // When a date filter picks the alt window, headline that window's price.
    const usingAlt = !!(dates && l.alt && normDates(l.dates) !== normDates(dates));
    const shownDates = usingAlt ? l.alt.dates : l.dates;
    const shownTotal = usingAlt ? num(l.alt.total) : num(l.total);
    const pp = perPerson(l, dates);
    const other = usingAlt ? { dates: l.dates, total: num(l.total) } : l.alt && l.alt.dates ? { dates: l.alt.dates, total: num(l.alt.total) } : null;
    const apart = num(l.apart_m);
    const key = optKey(l);
    const myIdx = state.picks.indexOf(key);
    const voters = votersFor(key);

    const photo = isPair
      ? `<div class="photo split">${units.slice(0, 2).map(photoBox).join("")}`
      : `<div class="photo">${photoBox(l)}`;

    const sources = isPair
      ? [...new Set(units.map((u) => String(u.source || "").toLowerCase()).filter(Boolean))].map(sourceBadge).join("")
      : sourceBadge(l.source);

    const unitsHtml = isPair
      ? `<div class="units">${units.map((u, i) => `
          <div class="unit">
            <div class="u-top"><span class="u-name">${esc(u.name || "Unit " + (i + 1))}</span><span>${money(u.total)}</span></div>
            <div class="u-sub">${sourceBadge(u.source)} ${esc([u.bedrooms != null && u.bedrooms + " BR", u.sleeps != null && "sleeps " + u.sleeps, POOL_LABEL[String(u.pool || "").toLowerCase()], u.rating != null && "★ " + u.rating].filter(Boolean).join(" · "))}</div>
          </div>`).join("")}</div>`
      : "";

    const links = isPair
      ? units.map((u, i) => linkBtn(u.url, `Open ${String.fromCharCode(65 + i)} (${SOURCE_LABEL[String(u.source || "").toLowerCase()] || "listing"})`)).join("")
      : linkBtn(l.url, `View on ${SOURCE_LABEL[String(l.source || "").toLowerCase()] || "site"}`);

    return `
    <article class="card${myIdx >= 0 ? " picked" : ""}" id="opt-${esc(l.rank)}">
      ${photo}
        <span class="rank" title="Rank">#${esc(l.rank)}</span>
        ${l.shared_in_chat ? `<span class="chat-flag">Shared in chat</span>` : ""}
      </div>
      <div class="body">
        <div class="badges">
          ${l.pinned ? `<span class="badge pinned">★ Group favorite</span>` : ""}
          ${l.beach === "beachfront" ? `<span class="badge beachfront">Beachfront</span>` : ""}
          ${isPair ? `<span class="badge pair">Pair · ${units.length} listings</span>` : ""}
          ${sources}
          ${poolBadge(l.pool)}
          ${shownDates ? `<span class="badge">${esc(shownDates)}</span>` : ""}
        </div>
        <h3>${esc(l.name)}</h3>
        ${l.area ? `<p class="area">${esc(l.area)}</p>` : ""}
        ${miniMap(l)}
        <div class="price">
          <span class="pp">${money(pp)} <small>/ person</small></span>
          <span class="tot">${money(shownTotal)} total${isPair ? " (combined)" : ""}</span>
        </div>
        ${other ? `<p class="alt">Also open ${esc(other.dates)}: ${money(other.total)} (${money(split(other.total))} / person)</p>` : ""}
        ${l.also_on && safeUrl(l.also_on.url) ? `<p class="alt">Same house is also on <a href="${esc(safeUrl(l.also_on.url))}" target="_blank" rel="noopener">${esc(SOURCE_LABEL[l.also_on.source] || l.also_on.source)}</a> for ${money(l.also_on.total)}</p>` : ""}
        ${stats(l)}
        ${bedsBox(l)}
        <ul class="meta">
          <li><span aria-hidden="true">🏖</span><span>${esc(l.beach || "Beach info unknown")}</span></li>
          <li><span aria-hidden="true">★</span><span>${esc(ratingText(l))}</span></li>
          ${isPair && apart != null ? `<li><span aria-hidden="true">↔</span><span>Units ${apart < 1000 ? Math.round(apart) + " m" : (apart / 1000).toFixed(1) + " km"} apart</span></li>` : ""}
          <li><span aria-hidden="true">🍹</span><span>${num(l.km) != null ? esc(num(l.km).toFixed(1)) + " km to nightlife" : "Nightlife distance unknown"}</span></li>
        </ul>
        ${l.why ? `<p class="why">${esc(l.why)}</p>` : ""}
        ${unitsHtml}
        <div class="actions">${links}<button type="button" class="btn vote-btn" data-key="${esc(key)}" aria-pressed="${myIdx >= 0}">${myIdx >= 0 ? "Your " + ORD[myIdx] + " pick ✓ (tap to remove)" : "Vote for this"}</button></div>
        ${voters.length ? `<div class="votes">Votes: ${esc(voters.map((v) => v.name + " (" + ORD[v.i] + ")").join(", "))}</div>` : ""}
      </div>
    </article>`;
  }

  function readFilters() {
    const max = num($("#f-max").value);
    return {
      pool: $("#f-pool").checked,
      beachfront: !!($("#f-beach") && $("#f-beach").checked),
      kind: $("#f-kind").value,
      dates: $("#f-dates").value,
      max: max != null && max > 0 ? max : null,
      sort: $("#f-sort").value,
    };
  }

  function renderList() {
    const f = readFilters();
    let rows = state.listings.filter((l) => {
      if (f.pool && !hasPool(l)) return false;
      if (f.beachfront && l.beach !== "beachfront") return false;
      if (f.kind && (l.kind || "single") !== f.kind) return false;
      if (f.dates && !windowFor(l, f.dates)) return false;
      if (f.max != null) {
        const pp = perPerson(l, f.dates);
        if (pp == null || pp > f.max) return false;
      }
      return true;
    });

    const byRank = (a, b) => (num(a.rank) ?? 1e9) - (num(b.rank) ?? 1e9);
    const sorters = {
      rank: byRank,
      price: (a, b) => (perPerson(a, f.dates) ?? 1e9) - (perPerson(b, f.dates) ?? 1e9) || byRank(a, b),
      rating: (a, b) => (num(b.rating) ?? -1) - (num(a.rating) ?? -1) || (num(b.reviews) ?? 0) - (num(a.reviews) ?? 0) || byRank(a, b),
    };
    rows = rows.slice().sort(sorters[f.sort] || byRank);

    $("#count").textContent = `${rows.length} of ${state.listings.length} options shown on this page`;
    $("#list").innerHTML = rows.length
      ? rows.map((l) => card(l, f.dates)).join("")
      : `<div class="empty">No options match these filters. <button type="button" class="btn-ghost" id="empty-reset">Reset filters</button></div>`;
    $("#list").querySelectorAll(".minimap").forEach((b) => b.addEventListener("click", () => focusOnMap(b.dataset.rank)));
    $("#list").querySelectorAll(".vote-btn").forEach((b) => b.addEventListener("click", () => togglePick(b.dataset.key)));
    const er = $("#empty-reset");
    if (er) er.addEventListener("click", resetFilters);
  }

  function resetFilters() {
    $("#filters").reset();
    renderList();
  }

  function renderPeople() {
    const box = $("#people");
    if (!state.people.length) {
      box.innerHTML = `<p class="muted">No profiles yet. Copy the template to add yours.</p>`;
      return;
    }
    box.innerHTML = state.people
      .map((p) => {
        const first = firstName(p);
        const mine = state.votes[p.slug] || [];
        const votes = mine.length ? mine.map((k) => (state.byKey[k] ? "#" + state.byKey[k].rank : "?")).join(", ") : "none yet";
        const href = blobUrl("people/" + encodeURIComponent(p.slug || first.toLowerCase()) + ".md");
        return `
        <a class="person" href="${esc(href)}" target="_blank" rel="noopener">
          <div class="p-top"><span class="avatar" aria-hidden="true">${esc(first.charAt(0).toUpperCase())}</span><h3>${esc(first)}</h3></div>
          ${p.notes ? `<p class="p-notes">${esc(p.notes)}</p>` : ""}
          <p><strong>Room:</strong> ${esc(p.room_pref || "no preference")}</p>
          <p><strong>Budget:</strong> ${num(p.budget) != null ? money(p.budget) + " / person" : esc(p.budget || "not set")}</p>
          <p><strong>Picks:</strong> ${esc(votes)}</p>
        </a>`;
      })
      .join("");
  }

  // ---------- Voting ----------
  // people with "can_vote": false in data/people.json keep a profile but can't vote and aren't counted
  const voters = () => state.people.filter((p) => p.can_vote !== false);
  function votersFor(key) {
    const out = [];
    voters().forEach((p) => {
      const i = (state.votes[p.slug] || []).indexOf(key);
      if (i >= 0) out.push({ name: firstName(p), i });
    });
    return out.sort((a, b) => a.i - b.i || a.name.localeCompare(b.name));
  }
  const optHref = (o) => ((o.page || "main") === PAGE ? "" : (o.page === "far" ? "beach.html" : "./")) + "#opt-" + o.rank;
  const optLabel = (k) => { const o = state.byKey[k]; return o ? "#" + o.rank + " " + o.name : "(option no longer listed)"; };

  // the free store drops some requests at random, so every read retries a few times
  async function kvGet(slug) {
    let err;
    for (let a = 0; a < 4; a++) {
      try {
        const r = await fetch(`${KV_BASE}/GetValue/${KV_APP}/${encodeURIComponent(slug)}`);
        if (!r.ok) throw new Error("HTTP " + r.status);
        let v = await r.json();
        v = typeof v === "string" ? v : "";
        return v.split("~").filter((k) => /^[A-Za-z0-9_]+$/.test(k)).slice(0, 3);
      } catch (e) { err = e; await new Promise((r) => setTimeout(r, 250 + 400 * a)); }
    }
    throw err;
  }
  async function loadVotes() {
    // a few at a time; the store doesn't like bursts
    const res = new Array(voters().length);
    let next = 0;
    await Promise.all([0, 1, 2].map(async () => {
      while (next < voters().length) {
        const i = next++;
        try { res[i] = { status: "fulfilled", value: await kvGet(voters()[i].slug) }; }
        catch (e) { res[i] = { status: "rejected" }; }
      }
    }));
    let ok = 0;
    res.forEach((r, i) => { if (r.status === "fulfilled") { ok++; state.votes[voters()[i].slug] = r.value; } });
    if (!ok && voters().length) throw new Error("vote store unreachable");
    state.loaded = true;
    const me = $("#me").value;
    if (me && !state.picks.length && !state.dirty) state.picks = (state.votes[me] || []).slice();
    renderVotes();
  }
  async function saveVote() {
    const me = $("#me").value;
    if (!me) return;
    const val = state.picks.slice(0, 3).join("~") || "-";
    $("#save").disabled = true;
    $("#vstatus").textContent = "Saving…";
    try {
      // the store doesn't send CORS headers on writes, so write blind, then read back to confirm
      let back = null;
      for (let a = 0; a < 3 && (!back || back.join("~") !== state.picks.slice(0, 3).join("~")); a++) {
        try { await fetch(`${KV_BASE}/UpdateValue/${KV_APP}/${encodeURIComponent(me)}/${encodeURIComponent(val)}`, { method: "POST", mode: "no-cors" }); } catch (e) {}
        await new Promise((r) => setTimeout(r, 700));
        back = await kvGet(me);
      }
      if (back.join("~") !== state.picks.slice(0, 3).join("~")) throw new Error("mismatch");
      state.votes[me] = back; state.dirty = false;
      $("#vstatus").textContent = "Saved. Everyone can see it now; change it anytime.";
    } catch (e) {
      $("#vstatus").textContent = "Couldn't save. Check your connection and try again.";
    }
    renderVotes();
  }
  function togglePick(key) {
    if (!$("#me").value) { $("#vstatus").textContent = "Pick your name first (bottom bar)."; $("#me").focus(); return; }
    const i = state.picks.indexOf(key);
    if (i >= 0) state.picks.splice(i, 1);
    else { if (state.picks.length >= 3) state.picks.shift(); state.picks.push(key); }
    state.dirty = true;
    $("#vstatus").textContent = "Not saved yet. Tap Save my vote.";
    renderVotes();
  }
  function renderBallotBar() {
    const box = $("#mypicks");
    box.innerHTML = state.picks.length
      ? state.picks.map((k, i) => `<span class="pk">${i + 1}. ${esc(optLabel(k).slice(0, 34))}</span>`).join("")
      : `<span class="muted">Tap Vote on up to 3 options</span>`;
    $("#save").disabled = !($("#me").value && state.loaded && state.dirty);
  }
  function renderVotes() {
    const pts = {};
    Object.values(state.votes).forEach((ks) => ks.forEach((k, i) => { if (state.byKey[k]) pts[k] = (pts[k] || 0) + (3 - i); }));
    const rows = Object.entries(pts).sort((a, b) => b[1] - a[1]).slice(0, 8);
    const max = rows.length ? rows[0][1] : 1;
    $("#tally").innerHTML = !state.loaded ? `<p class="muted">Loading votes…</p>` : rows.length
      ? rows.map(([k, p], i) => {
          const o = state.byKey[k];
          const vs = votersFor(k).map((v) => v.name + " (" + ORD[v.i] + ")").join(", ");
          return `<div class="trow"><span class="n">${i + 1}</span><div style="min-width:0"><a href="${esc(optHref(o))}">#${esc(o.rank)} ${esc(o.name)}</a><div class="bar"><i style="width:${(100 * p) / max}%"></i></div><div class="vby">${esc(vs)}</div></div><span class="pts">${p} pts</span></div>`;
        }).join("")
      : `<p class="muted">No votes yet. Be the first.</p>`;
    const voted = voters().filter((p) => (state.votes[p.slug] || []).length);
    $("#ballots").innerHTML = !state.loaded ? `<p class="muted">Loading votes…</p>` : voted.length
      ? voted.map((p) => `<div class="ballot-row"><strong>${esc(firstName(p))}</strong><ol>${state.votes[p.slug].map((k) => {
          const o = state.byKey[k];
          return `<li>${o ? `<a href="${esc(optHref(o))}">${esc(optLabel(k))}</a>` : esc(optLabel(k))}</li>`;
        }).join("")}</ol></div>`).join("")
      : `<p class="muted">Nobody has voted yet.</p>`;
    const missing = voters().filter((p) => !(state.votes[p.slug] || []).length).map(firstName);
    $("#notyet").textContent = !state.loaded ? "" : missing.length ? `Voted ${voted.length}/${voters().length}. Still to vote: ${missing.join(", ")}` : "Everyone has voted.";
    renderBallotBar();
    if (state.listings.length) { renderList(); try { renderMap(); } catch (e) {} }
    if (state.people.length) renderPeople();
  }
  function setupVoting() {
    voters().forEach((p) => { const o = document.createElement("option"); o.value = p.slug; o.textContent = firstName(p); $("#me").append(o); });
    let saved = null; try { saved = localStorage.getItem("me"); } catch (e) {}
    if (saved && voters().some((p) => p.slug === saved)) $("#me").value = saved;
    $("#me").addEventListener("change", () => {
      try { localStorage.setItem("me", $("#me").value); } catch (e) {}
      state.picks = (state.votes[$("#me").value] || []).slice(); state.dirty = false;
      $("#vstatus").textContent = state.picks.length ? "These are your saved picks." : "";
      renderVotes();
    });
    $("#clear").addEventListener("click", () => { state.picks = []; state.dirty = true; $("#vstatus").textContent = "Cleared. Save to remove your vote."; renderVotes(); });
    $("#save").addEventListener("click", saveVote);
    const refresh = () => loadVotes().catch(() => { if (!state.loaded) { $("#tally").innerHTML = `<p class="muted">Couldn't reach the vote store. Try reloading.</p>`; } });
    refresh();
    setInterval(() => { if (!document.hidden) refresh(); }, 30000);
    document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });
  }

  function setupStatic() {
    $("#fact-size").textContent = GROUP_SIZE + " people";
    $("#fact-div").textContent = GROUP_SIZE;
    const repo = REPO_URL.replace(/\/+$/, "");
    $("#repo-link").href = repo;
    $("#suggest-link").href = repo + "/issues/new?template=new-option.md";
    $("#template-link").href = blobUrl("people/_template.md");
    $("#template-link").target = "_blank";
    $("#template-link").rel = "noopener";
    ["#f-pool", "#f-beach", "#f-kind", "#f-dates", "#f-sort"].forEach((s) => $(s) && $(s).addEventListener("change", renderList));
    $("#f-max").addEventListener("input", renderList);
    $("#f-reset").addEventListener("click", resetFilters);
  }

  async function init() {
    setupStatic();
    const [listings, people] = await Promise.allSettled([getJSON("data/listings.json"), getJSON("data/people.json")]);

    if (people.status === "fulfilled" && Array.isArray(people.value)) state.people = people.value;
    else $("#people").innerHTML = `<p class="muted">Couldn't load data/people.json.</p>`;
    if (people.status === "fulfilled") renderPeople();

    if (listings.status === "fulfilled" && Array.isArray(listings.value)) {
      state.all = listings.value;
      state.all.forEach((l) => { state.byKey[optKey(l)] = l; });
      state.listings = state.all.filter((l) => (l.page || "main") === PAGE);
      renderList();
      try { renderMap(); } catch (e) { console.error(e); }
    } else {
      $("#list").innerHTML = `<div class="empty">Couldn't load data/listings.json. If you opened index.html straight from disk, serve the folder instead (python3 -m http.server).</div>`;
    }
  }

  init().then(setupVoting);
})();
