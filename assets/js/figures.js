// Use the original HTML and SVG in the viewer so text stays selectable and IDs stay unique.
(() => {
  "use strict";
  const viewer = document.createElement("dialog");
  if (typeof viewer.showModal !== "function") return;

  viewer.id = "viewer";
  viewer.setAttribute("aria-label", "Enlarged figure");
  viewer.innerHTML = `
    <div class="viewbar">
      <button type="button" id="zoom">Zoom in</button>
      <button type="button" id="closePhoto" autofocus>
        Close <svg class="ico" aria-hidden="true"><use href="#i-close"/></svg>
      </button>
    </div>
    <div class="canvas prose"></div>`;
  document.body.appendChild(viewer);
  const canvas = viewer.querySelector(".canvas");
  const zoom = viewer.querySelector("#zoom");
  let frame;

  function setSize(large) {
    canvas.classList.toggle("fullsize", large);
    zoom.textContent = large ? "Fit to screen" : "Zoom in";
    canvas.scrollTo(0, 0);
  }

  for (const figure of document.querySelectorAll("figure.graphic")) {
    const wrapper = document.createElement("div");
    wrapper.className = "figure-frame";
    const button = document.createElement("button");
    button.className = "expand";
    button.type = "button";
    button.setAttribute("aria-label", "Enlarge figure");
    button.innerHTML = '<svg class="ico" aria-hidden="true"><use href="#i-expand"/></svg>';
    figure.before(wrapper);
    wrapper.append(figure, button);

    wrapper.addEventListener("click", event => {
      if (event.target.closest("a")) return;
      if (figure.contains(event.target) && !window.getSelection().isCollapsed) return;
      frame = wrapper;
      frame.style.minHeight = frame.offsetHeight + "px";
      canvas.appendChild(figure);
      viewer.showModal();
      setSize(false);
    });
  }

  zoom.onclick = () => setSize(!canvas.classList.contains("fullsize"));
  viewer.querySelector("#closePhoto").onclick = () => viewer.close();
  viewer.addEventListener("click", event => {
    if (event.target === viewer) viewer.close();
  });
  function restoreFigure() {
    if (!frame || viewer.open) return;
    frame.prepend(canvas.firstElementChild);
    frame.style.minHeight = "";
    frame = null;
  }

  viewer.addEventListener("close", restoreFigure);
  window.addEventListener("beforeprint", () => {
    if (viewer.open) viewer.close();
    restoreFigure();
  });
  window.addEventListener("hashchange", () => {
    if (viewer.open) viewer.close();
  });
})();
