/* Custom web title bar: native drag + window controls via the qtwebview2
   JS bridge. Hidden/no-op in the plain browser fallback. */
"use strict";

(() => {
  const root = document.documentElement;
  const bar = document.getElementById("cronus-titlebar");
  if (!bar || !root.classList.contains("cronus-desktop")) return;

  const DRAG_THRESHOLD_PX = 4;

  const invokeWindowAction = (action) => {
    const api = window.qtwebview2 && window.qtwebview2.api;
    if (!api) return Promise.resolve(false);
    try {
      return Promise.resolve(api.windowAction(action)).catch(() => false);
    } catch (error) {
      return Promise.resolve(false);
    }
  };

  let press = null;

  bar.addEventListener("mousedown", (event) => {
    if (event.button !== 0) return;
    const target = event.target;
    if (target instanceof Element && target.closest("button")) return;
    event.preventDefault();
    press = { x: event.screenX, y: event.screenY, dragging: false };
  });

  window.addEventListener("mousemove", (event) => {
    if (!press || press.dragging) return;
    if (
      Math.abs(event.screenX - press.x) < DRAG_THRESHOLD_PX &&
      Math.abs(event.screenY - press.y) < DRAG_THRESHOLD_PX
    ) {
      return;
    }
    press.dragging = true;
    const activePress = press;
    invokeWindowAction("drag").finally(() => {
      if (press === activePress) press = null;
    });
  });

  window.addEventListener("mouseup", () => {
    if (press && !press.dragging) press = null;
  });

  bar.addEventListener("dblclick", (event) => {
    if (event.button !== 0) return;
    const target = event.target;
    if (target instanceof Element && target.closest("button")) return;
    event.preventDefault();
    invokeWindowAction("toggle-maximize");
  });

  const bindButton = (id, action) => {
    const button = document.getElementById(id);
    if (!button) return;
    button.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
      invokeWindowAction(action);
    });
  };
  bindButton("cronus-win-min", "minimize");
  bindButton("cronus-win-max", "toggle-maximize");
  bindButton("cronus-win-close", "close");

  const maxButton = document.getElementById("cronus-win-max");
  const syncMaximizedLabel = () => {
    if (!maxButton) return;
    const label = root.classList.contains("cronus-maximized")
      ? "Restore"
      : "Maximize";
    maxButton.title = label;
    maxButton.setAttribute("aria-label", label);
  };
  new MutationObserver(syncMaximizedLabel).observe(root, {
    attributes: true,
    attributeFilter: ["class"],
  });
  syncMaximizedLabel();

  window.CronusTitleBar = {
    setRunning: (running) => {
      bar.classList.toggle("is-running", Boolean(running));
      bar.dataset.running = running ? "true" : "false";
    },
  };
})();
