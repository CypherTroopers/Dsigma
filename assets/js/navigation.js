(() => {
  "use strict";

  const main = document.querySelector("main");
  const toc = document.getElementById("toc");
  const toggle = document.querySelector(".menuBtn");
  const narrow = matchMedia("(max-width: 910px)");
  const links = new Map();
  for (const link of toc.querySelectorAll('a[href^="#"]')) {
    links.set(link.hash.slice(1), link);
    if (link.dataset.icon) {
      link.insertAdjacentHTML("afterbegin",
        '<svg class="ico" aria-hidden="true"><use href="#i-' + link.dataset.icon + '"/></svg>');
    }
  }
  const sections = Array.from(main.children).filter(section => links.has(section.id));
  let current;

  // Scroll only the contents panel. scrollIntoView here could move the whole page.
  function revealLink(link) {
    if (link === links.get("summary")) {
      toc.scrollTop = 0;
    } else if (link.offsetTop < toc.scrollTop ||
               link.offsetTop + link.offsetHeight > toc.scrollTop + toc.clientHeight) {
      toc.scrollTop = link.offsetTop - (toc.clientHeight - link.offsetHeight) / 2;
    }
  }

  function updateCurrent() {
    const root = document.documentElement;
    const marker = (parseFloat(getComputedStyle(root).scrollPaddingTop) || 0) + 1;
    const bottom = window.scrollY + root.clientHeight >= root.scrollHeight - 1;
    let active = sections[0];
    for (const section of sections) {
      if (!bottom && section.getBoundingClientRect().top > marker) break;
      active = section;
    }
    const link = links.get(active.id);
    if (current === link) return;
    if (current) current.removeAttribute("aria-current");
    current = link;
    current.setAttribute("aria-current", "location");
    if (!narrow.matches) revealLink(current);
  }

  function setMenu(open) {
    document.body.classList.toggle("open", open);
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    main.inert = open;
    if (open) {
      updateCurrent();
      current.focus({preventScroll: true});
      revealLink(current);
    }
  }

  function dismissMenu() {
    setMenu(false);
    toggle.focus({preventScroll: true});
  }

  toggle.onclick = () => setMenu(!document.body.classList.contains("open"));
  document.getElementById("shade").onclick = dismissMenu;
  document.addEventListener("keydown", event => {
    if (!document.body.classList.contains("open")) return;
    if (event.key === "Escape") {
      dismissMenu();
    } else if (event.key === "Tab") {
      const items = [toggle, ...links.values()];
      const index = items.indexOf(document.activeElement);
      event.preventDefault();
      const next = items[(index + (event.shiftKey ? -1 : 1) + items.length) % items.length];
      next.focus({preventScroll: true});
      if (next !== toggle) revealLink(next);
    }
  });

  // Keep old bookmarks working without rewriting the URL during ordinary scrolling.
  const aliases = new Map([
    ["#the-market-opportunity", "#market"],
    ["#the-problem", "#problem"],
    ["#the-solution", "#solution"],
    ["#competitive-advantage", "#advantage"],
    ["#the-consensus-protocol-advantage", "#consensus"],
    ["#business-model", "#business"],
    ["#deal-terms", "#terms"],
    ["#pitch", "#summary"]
  ]);

  function followHash() {
    setMenu(false);
    const alias = aliases.get(location.hash);
    if (alias) location.replace(alias);
    else if (current && location.hash !== "#checkout") {
      // Clear private details on navigation, never on a scroll past checkout.
      document.getElementById("checkout")?.dispatchEvent(new Event("leave"));
    }
  }

  document.addEventListener("click", event => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    // Release the inert content before the browser follows the anchor.
    if (link.hash === location.hash) followHash();
    else setMenu(false);
  });
  document.documentElement.classList.add("js");
  window.addEventListener("hashchange", followHash);
  window.addEventListener("scroll", updateCurrent, {passive: true});
  window.addEventListener("resize", () => {
    updateCurrent();
    if (!narrow.matches) revealLink(current);
  });
  if (narrow.addEventListener) narrow.addEventListener("change", () => setMenu(false));
  else narrow.addListener(() => setMenu(false));
  window.addEventListener("pageshow", () => {
    setMenu(false);
    updateCurrent();
  });
  followHash();
  updateCurrent();
})();
