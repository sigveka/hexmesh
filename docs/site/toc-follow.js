// "On this page": Essens (0.1.7) marks the section being read with
// aria-current="location" (task 0232).  This only keeps that entry in sight
// when the list is taller than its column: it scrolls the column, never the
// page.  Remove it once an Essens release scrolls its own TOC
// (docs/integrations/essens.md).
(() => {
  const toc = document.querySelector(".site-toc"), nav = document.getElementById("essens-toc");
  if (!toc || !nav) return;
  const smooth = matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
  const follow = () => {
    const a = nav.querySelector('a[aria-current="location"]');
    if (!a) return;
    const t = toc.getBoundingClientRect(), r = a.getBoundingClientRect();
    const by = r.top < t.top ? r.top - t.top - 16 : r.bottom > t.bottom ? r.bottom - t.bottom + 16 : 0;
    if (by) toc.scrollBy({ top: by, behavior: smooth });
  };
  new MutationObserver(follow).observe(nav, { subtree: true, attributeFilter: ["aria-current"] });
  follow();
})();
