// Search (task 0249): the reader pages' titles and headings, the API's
// entries among them.  The index, _static/search-index.js, is built with the
// site and loaded on the box's first use, as a script so it works from a
// file:// folder too.  No request leaves the site (decision 0049).
(() => {
  const box = document.getElementById("site-search");
  const list = document.getElementById("site-search-results");
  if (!box || !list) return;
  const root = box.dataset.root || "";
  let index = null, loading = false;
  const load = () => {
    if (index || loading) return;
    loading = true;
    const s = document.createElement("script");
    s.src = root + "_static/search-index.js";
    s.onload = () => { index = window.HEXMESH_SEARCH || []; show(); };
    document.head.appendChild(s);
  };
  const item = (text, href, page) => {
    const li = document.createElement("li");
    if (!href) { li.textContent = text; return li; }
    const a = document.createElement("a");
    a.href = href; a.textContent = text;
    if (page) { const s = document.createElement("span"); s.textContent = page; a.append(" ", s); }
    li.append(a);
    return li;
  };
  const show = () => {
    const q = box.value.trim().toLowerCase();
    list.replaceChildren();
    if (!q || !index) { list.hidden = true; return; }
    // a match starts a word ("tee" finds Tee and tees, not volunteers); an
    // exact name first, then titles before headings
    const word = new RegExp("(^|[^\\p{L}\\p{N}_])" + q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "u");
    const rank = (text, base) => {
      const l = text.toLowerCase();
      if (l === q || l.replace(/^`|`$/g, "") === q) return base;
      if (l.startsWith(q)) return base + 1;
      return word.test(l) ? base + 2 : -1;
    };
    const hits = [];
    for (const [title, url, heads] of index) {
      const r = rank(title, 0);
      if (r >= 0) hits.push([r, title, url, ""]);
      for (const [h, id] of heads) {
        const k = rank(h, 3);
        if (k >= 0) hits.push([k === 3 ? 0 : k, h, url + "#" + id, title]);
      }
    }
    hits.sort((a, b) => a[0] - b[0] || a[1].length - b[1].length);
    for (const [, text, url, page] of hits.slice(0, 12)) list.append(item(text, root + url, page));
    if (!hits.length) list.append(item("Nothing found"));
    list.hidden = false;
  };
  box.addEventListener("focus", load);
  box.addEventListener("input", () => { load(); show(); });
  box.addEventListener("keydown", e => { if (e.key === "Escape") { box.value = ""; show(); } });
  box.form.addEventListener("submit", e => {
    e.preventDefault();
    const a = list.querySelector("a");
    if (a) location.href = a.href;
  });
  document.addEventListener("click", e => { if (!box.form.contains(e.target)) list.hidden = true; });
})();
