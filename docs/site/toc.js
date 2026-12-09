// "On this page" marks the section being read (task 0230): the last heading
// above a line 15 % down the viewport; at the page's end, the last heading
// (or the one clicked, if it is in view).  Only the TOC scrolls, never the page.
// A passive scroll listener, one update a frame, not an IntersectionObserver:
// a jump (End, the scrollbar, find) can carry every heading past the line
// between two frames, and the observer then reports nothing (task 0230).
(() => {
  const toc = document.querySelector(".site-toc"), nav = document.getElementById("essens-toc");
  if (!toc || !nav) return;
  const links = [...nav.querySelectorAll('a[href^="#"]')];
  const heads = links.map(a => document.getElementById(decodeURIComponent(a.hash.slice(1))));
  const smooth = matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
  let clicked = -1, current = -1;
  const mark = i => {
    if (i === current) return;
    current = i;
    links.forEach((a, j) => j === i ? a.setAttribute("aria-current", "location")
                                    : a.removeAttribute("aria-current"));
    if (i < 0) return;
    const t = toc.getBoundingClientRect(), r = links[i].getBoundingClientRect();
    const by = r.top < t.top ? r.top - t.top - 16 : r.bottom > t.bottom ? r.bottom - t.bottom + 16 : 0;
    if (by) toc.scrollBy({ top: by, behavior: smooth });
  };
  const update = () => {
    const line = innerHeight * 0.15, end = innerHeight + scrollY >= document.documentElement.scrollHeight - 2;
    let i = -1;
    heads.forEach((h, j) => { if (h && h.getBoundingClientRect().top <= line) i = j; });
    if (end) {
      const c = heads[clicked];
      i = c && c.getBoundingClientRect().top >= 0 && c.getBoundingClientRect().top < innerHeight ? clicked : heads.length - 1;
    } else clicked = -1;
    mark(i);
  };
  links.forEach((a, j) => a.addEventListener("click", () => { clicked = j; requestAnimationFrame(update); }));
  let queued = false;
  const later = () => { if (!queued) { queued = true; requestAnimationFrame(() => { queued = false; update(); }); } };
  addEventListener("scroll", later, { passive: true });
  addEventListener("resize", later, { passive: true });
  update();
})();
