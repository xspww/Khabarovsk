/* Sidebar compact mode: one button collapses the rail to its logo + icons,
   and hovering an icon opens a flyout with the label and its sub-items. */
"use strict";

(function () {
  const app = document.querySelector(".app");
  const sidebar = document.querySelector(".sidebar");
  const toggle = document.getElementById("sidebar-collapse-btn");
  const nav = document.getElementById("nav");
  if (!app || !sidebar || !toggle || !nav) return;

  const STORAGE_KEY = "cronus_sidebar_collapsed";
  let collapsed = false;
  let flyout = null;
  let activeButton = null;
  let hideTimer = null;

  try {
    collapsed = localStorage.getItem(STORAGE_KEY) === "1";
  } catch (error) {
    collapsed = false;
  }

  function clearHide() {
    if (hideTimer) {
      clearTimeout(hideTimer);
      hideTimer = null;
    }
  }

  function hideFlyout() {
    clearHide();
    if (flyout) flyout.remove();
    flyout = null;
    activeButton = null;
  }

  function scheduleHide() {
    clearHide();
    hideTimer = setTimeout(hideFlyout, 140);
  }

  function setCollapsed(next) {
    collapsed = Boolean(next);
    app.classList.toggle("is-sidebar-collapsed", collapsed);
    toggle.setAttribute("aria-expanded", collapsed ? "false" : "true");
    try {
      localStorage.setItem(STORAGE_KEY, collapsed ? "1" : "0");
    } catch (error) {
      /* storage can be unavailable; the toggle still works for this session */
    }
    hideFlyout();
  }

  toggle.addEventListener("click", function (event) {
    event.stopPropagation();
    setCollapsed(!collapsed);
  });

  function labelOf(button) {
    const label = button.querySelector(".nav-text");
    return label ? label.textContent.trim() : "";
  }

  function place(element, button) {
    const buttonRect = button.getBoundingClientRect();
    const barRect = sidebar.getBoundingClientRect();
    const height = element.offsetHeight;
    let top = buttonRect.top + buttonRect.height / 2 - height / 2;
    const maxTop = window.innerHeight - height - 8;
    if (top > maxTop) top = maxTop;
    if (top < 8) top = 8;
    element.style.left = Math.round(barRect.right + 8) + "px";
    element.style.top = Math.round(top) + "px";
  }

  function showFlyout(button) {
    hideFlyout();

    const element = document.createElement("div");
    element.className = "sidebar-flyout";
    element.setAttribute("role", "menu");

    const title = document.createElement("div");
    title.className = "side-flyout-title";
    title.textContent = labelOf(button);
    element.appendChild(title);

    element.addEventListener("mouseenter", clearHide);
    element.addEventListener("mouseleave", scheduleHide);
    document.body.appendChild(element);
    flyout = element;
    activeButton = button;
    place(element, button);
  }

  nav.addEventListener("mouseover", function (event) {
    if (!collapsed) return;
    const button = event.target.closest(".nav-item");
    if (!button) return;
    clearHide();
    if (button === activeButton) return;
    showFlyout(button);
  });

  nav.addEventListener("mouseleave", scheduleHide);
  nav.addEventListener("click", hideFlyout);
  window.addEventListener("scroll", hideFlyout, true);
  window.addEventListener("resize", hideFlyout);
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" || event.key === "Esc") hideFlyout();
  });

  setCollapsed(collapsed);
})();
