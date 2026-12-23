// City explorer page script (from the NYC Nov trip v7, 12.11.2026). Needs REG (places by id) and CAT (labels) before it.
const hidden = new Set();
let active = null;
const $ = s => document.querySelector(s);
const $$ = s => Array.from(document.querySelectorAll(s));
const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };

function setView(v) {
  $$(".mapinner").forEach(m => { m.hidden = m.dataset.view !== v; });
  $("#v-zoom").setAttribute("aria-pressed", String(v === "zoom"));
  $("#v-city").setAttribute("aria-pressed", String(v === "city"));
}
if ($("#v-zoom")) {
  $("#v-zoom").addEventListener("click", () => setView("zoom"));
  $("#v-city").addEventListener("click", () => setView("city"));
}

$$(".chip[data-cat]").forEach(c => c.addEventListener("click", () => {
  const k = c.dataset.cat;
  hidden.has(k) ? hidden.delete(k) : hidden.add(k);
  c.setAttribute("aria-pressed", String(!hidden.has(k)));
  $$(`.pin.cat-${k}`).forEach(p => { p.hidden = hidden.has(k); });
}));

function show(id, fromList) {
  const p = REG[id]; if (!p) return;
  const d = $("#detail"); if (!d) return;
  active = id;
  $$(".pin").forEach(x => x.classList.toggle("active", x.dataset.id === id));
  d.replaceChildren();
  const kind = el("div", "kind");
  const b = el("span", `bul cat-${p.cat}`, p.cat === "h" ? "★" : String(p.num));
  kind.append(b, el("span", "eyebrow", (CAT[p.cat] || "") + (p.cuisine && p.cat !== "h" && p.cat !== "c" ? " · " + p.cuisine : "")));
  d.append(kind, el("h3", null, p.name));
  if (p.why) d.append(el("p", null, p.why));
  const dl = el("dl");
  const row = (k, v) => { if (!v) return; dl.append(el("dt", null, k), el("dd", null, v)); };
  if (p.cat !== "h") row("Depuis l'hôtel", p.dist + " · " + p.walk);
  if (p.rating && p.rating !== "—") row("Google", p.rating + " ★ · " + p.reviews + " avis");
  row("Adresse", p.addr);
  if (p.to) row(p.srcLabel || (p.cat === "c" ? "Source" : "Time Out"), p.to);
  d.append(dl);
  const links = el("p");
  const a = el("a", null, "Ouvrir dans Google Maps ↗"); a.href = p.url; a.target = "_blank"; a.rel = "noopener";
  links.append(a);
  if (p.ra) { const r = el("a", null, "Soirée sur RA ↗"); r.href = "https://ra.co/events/" + p.ra; r.target = "_blank"; r.rel = "noopener"; links.append(" · ", r); }
  if (p.link) { const r = el("a", null, (p.linkLabel || "Fiche") + " ↗"); r.href = p.link; r.target = "_blank"; r.rel = "noopener"; links.append(" · ", r); }
  d.append(links);
  if (fromList) {
    // a place only drawn on the whole-city view switches the map to it
    const inZoom = document.querySelector(`.mapinner[data-view="zoom"] .pin[data-id="${id}"]`);
    setView(inZoom ? "zoom" : "city");
    if (hidden.has(p.cat)) {
      hidden.delete(p.cat);
      const c = document.querySelector(`.chip[data-cat="${p.cat}"]`); c && c.setAttribute("aria-pressed", "true");
      $$(`.pin.cat-${p.cat}`).forEach(x => { x.hidden = false; });
    }
    $("#carte").scrollIntoView({ block: "start" });
  }
}
$$(".pin").forEach(p => p.addEventListener("click", () => show(p.dataset.id, false)));
$$("button.bul[data-pin]").forEach(b => b.addEventListener("click", () => show(b.dataset.pin, true)));
if (REG.h1) show("h1", false);

// shopping: filter the shop rows by reference shop (from the shop-scout profile)
(() => {
  const bar = document.getElementById("shop-refs"); if (!bar) return;
  let cur = "Tous";
  const apply = () => {
    bar.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.ref === cur)));
    $$("#shopping tr[data-refs]").forEach(tr => { tr.hidden = !(cur === "Tous" || tr.dataset.refs.split("|").includes(cur)); });
  };
  bar.querySelectorAll("button").forEach(b => b.addEventListener("click", () => { cur = b.dataset.ref; apply(); }));
  apply();
})();

// hotels: one list per tab (19.12.2026, « ajoute un onglet "<1000 CHF" »)
(() => {
  const bar = document.getElementById("hotel-tabs"); if (!bar) return;
  bar.querySelectorAll("button").forEach(b => b.addEventListener("click", () => {
    bar.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", String(x === b)));
    $$("#hotels .htab").forEach(p => { p.hidden = p.dataset.tab !== b.dataset.tab; });
  }));
})();
