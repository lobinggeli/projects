// Shop Finder: filter the cards by reference shop, jump from a map pin to its card (NYC v8, 12.11.2026).
(() => {
const REFS = __REFS__;
let current = "Tous";
try { const saved = localStorage.getItem(__KEY__); if (saved && REFS.includes(saved)) current = saved; } catch (e) {}

function renderFilters() {
  const el = document.getElementById("filters");
  el.replaceChildren();
  REFS.forEach(r => {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = r; b.setAttribute("aria-pressed", String(r === current));
    b.addEventListener("click", () => {
      current = r;
      try { localStorage.setItem(__KEY__, current); } catch (e) {}
      renderFilters(); applyFilter();
    });
    el.append(b);
  });
}
function cardOn(card) { return current === "Tous" || (card.dataset.refs || "").split("|").includes(current); }
function applyFilter() {
  let n = 0;
  document.querySelectorAll(".sf-tag[data-refs]").forEach(c => { const on = cardOn(c); c.hidden = !on; if (on) n++; });
  document.getElementById("nomatch").hidden = n > 0;
  document.querySelectorAll(".sf-map [data-shop], .sf-legend [data-shop]").forEach(b => {
    const card = document.getElementById("shop-" + b.dataset.shop);
    const on = current === "Tous" || !card || !card.dataset.refs || cardOn(card);
    b.classList.toggle("sf-dim", !on);
  });
}
document.querySelectorAll("[data-shop]").forEach(b => b.addEventListener("click", () => {
  const card = document.getElementById("shop-" + b.dataset.shop);
  if (!card) return;
  if (card.hidden) { current = "Tous"; renderFilters(); applyFilter(); }
  card.scrollIntoView({ block: "center" });
  card.classList.add("sf-flash");
  setTimeout(() => card.classList.remove("sf-flash"), 1600);
}));
renderFilters();
applyFilter();
})();
