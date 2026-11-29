// San Juan Spring Break: static site, no build step.
// Edit these two constants when the repo or voting page changes.
const REPO_URL = "https://github.com/griffinw1/sanjuan-spring-break";
const VOTE_URL = "https://claude.ai/artifact/VHyUNbiJeSDxMmanr9e9uA"; // e.g. a Google Form / poll link. Empty hides the Vote section.

const GROUP_SIZE = 13;
const BRANCH = "main";

(function () {
  "use strict";

  const $ = (sel) => document.querySelector(sel);
  const state = { listings: [], people: [], voteCounts: {} };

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
    const votes = state.voteCounts[l.rank] || 0;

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
    <article class="card" id="opt-${esc(l.rank)}">
      ${photo}
        <span class="rank" title="Rank">#${esc(l.rank)}</span>
        ${l.shared_in_chat ? `<span class="chat-flag">Shared in chat</span>` : ""}
      </div>
      <div class="body">
        <div class="badges">
          ${isPair ? `<span class="badge pair">Pair · ${units.length} listings</span>` : ""}
          ${sources}
          ${poolBadge(l.pool)}
          ${shownDates ? `<span class="badge">${esc(shownDates)}</span>` : ""}
        </div>
        <h3>${esc(l.name)}</h3>
        ${l.area ? `<p class="area">${esc(l.area)}</p>` : ""}
        <div class="price">
          <span class="pp">${money(pp)} <small>/ person</small></span>
          <span class="tot">${money(shownTotal)} total${isPair ? " (combined)" : ""}</span>
        </div>
        ${other ? `<p class="alt">Also open ${esc(other.dates)}: ${money(other.total)} (${money(split(other.total))} / person)</p>` : ""}
        ${stats(l)}
        <ul class="meta">
          <li><span aria-hidden="true">🏖</span><span>${esc(l.beach || "Beach info unknown")}</span></li>
          <li><span aria-hidden="true">★</span><span>${esc(ratingText(l))}</span></li>
          ${isPair && apart != null ? `<li><span aria-hidden="true">↔</span><span>Units ${apart < 1000 ? Math.round(apart) + " m" : (apart / 1000).toFixed(1) + " km"} apart</span></li>` : ""}
          <li><span aria-hidden="true">🍹</span><span>${num(l.km) != null ? esc(num(l.km).toFixed(1)) + " km to nightlife" : "Nightlife distance unknown"}</span></li>
        </ul>
        ${l.why ? `<p class="why">${esc(l.why)}</p>` : ""}
        ${unitsHtml}
        <div class="actions">${links}</div>
        ${votes ? `<div class="votes">${votes} ${votes === 1 ? "person has" : "people have"} this in their picks</div>` : ""}
      </div>
    </article>`;
  }

  function readFilters() {
    const max = num($("#f-max").value);
    return {
      pool: $("#f-pool").checked,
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

    $("#count").textContent = `${rows.length} of ${state.listings.length} options shown`;
    $("#list").innerHTML = rows.length
      ? rows.map((l) => card(l, f.dates)).join("")
      : `<div class="empty">No options match these filters. <button type="button" class="btn-ghost" id="empty-reset">Reset filters</button></div>`;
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
        const first = String(p.name || p.slug || "?").trim().split(/\s+/)[0];
        const votes = Array.isArray(p.votes) && p.votes.length ? p.votes.map((v) => "#" + v).join(", ") : "none yet";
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

  function countVotes() {
    const counts = {};
    state.people.forEach((p) => {
      (Array.isArray(p.votes) ? p.votes : []).forEach((v) => {
        const k = num(v);
        if (k != null) counts[k] = (counts[k] || 0) + 1;
      });
    });
    state.voteCounts = counts;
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
    const vote = safeUrl(VOTE_URL);
    if (vote) {
      $("#vote").hidden = false;
      $("#nav-vote").hidden = false;
      $("#vote-link").href = vote;
    }
    ["#f-pool", "#f-kind", "#f-dates", "#f-sort"].forEach((s) => $(s).addEventListener("change", renderList));
    $("#f-max").addEventListener("input", renderList);
    $("#f-reset").addEventListener("click", resetFilters);
  }

  async function init() {
    setupStatic();
    const [listings, people] = await Promise.allSettled([getJSON("data/listings.json"), getJSON("data/people.json")]);

    if (people.status === "fulfilled" && Array.isArray(people.value)) state.people = people.value;
    else $("#people").innerHTML = `<p class="muted">Couldn't load data/people.json.</p>`;
    countVotes();
    if (people.status === "fulfilled") renderPeople();

    if (listings.status === "fulfilled" && Array.isArray(listings.value)) {
      state.listings = listings.value;
      renderList();
    } else {
      $("#list").innerHTML = `<div class="empty">Couldn't load data/listings.json. If you opened index.html straight from disk, serve the folder instead (python3 -m http.server).</div>`;
    }
  }

  init();
})();
