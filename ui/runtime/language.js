"use strict";
(function () {
  var STORAGE_KEY = "cronus_lang";
  var DEFAULT_CODE = "en";

  var REGISTRY = Object.freeze({
    en: Object.freeze({
      code: "en",
      label: "EN",
      htmlLang: "en",
      flag: "/assets/flags/gb.png",
      strings: Object.freeze({
        "nav.dashboard": "Dashboard",
        "nav.queue": "Queue",
        "nav.game": "Game",
        "title.dashboard": "Dashboard",
        "title.queue": "Queue",
        "title.game": "Game",
        "action.closeRoblox": "Close Roblox",
        "action.addAccounts": "Add Accounts",
        "action.reloadCookies": "Reload Cookies",
        "table.status": "STATUS",
        "table.username": "USERNAME",
        "table.game": "GAME",
        "table.description": "DESCRIPTION"
      })
    }),
    th: Object.freeze({
      code: "th",
      label: "TH",
      htmlLang: "th",
      flag: "/assets/flags/th.png",
      strings: Object.freeze({
        "nav.dashboard": "แดชบอร์ด",
        "nav.queue": "คิว",
        "nav.game": "เกม",
        "title.dashboard": "แดชบอร์ด",
        "title.queue": "คิว",
        "title.game": "เกม",
        "action.closeRoblox": "ปิด Roblox",
        "action.addAccounts": "เพิ่มบัญชี",
        "action.reloadCookies": "โหลดคุกกี้ใหม่",
        "table.status": "สถานะ",
        "table.username": "ชื่อผู้ใช้",
        "table.game": "เกม",
        "table.description": "คำอธิบาย"
      })
    })
  });

  var current = REGISTRY[DEFAULT_CODE];

  function isCode(value) {
    return Object.prototype.hasOwnProperty.call(REGISTRY, value);
  }

  function parseCode(raw) {
    return isCode(raw) ? raw : DEFAULT_CODE;
  }

  function readStoredCode() {
    var raw = null;
    try {
      raw = window.localStorage && window.localStorage.getItem(STORAGE_KEY);
    } catch (error) {
      raw = null;
    }
    return parseCode(raw);
  }

  function persist(code) {
    if (typeof window.__cronusStore === "function") {
      window.__cronusStore(STORAGE_KEY, code);
    }
  }

  function get() {
    return current;
  }

  function t(key) {
    if (Object.prototype.hasOwnProperty.call(current.strings, key)) {
      return current.strings[key];
    }
    if (Object.prototype.hasOwnProperty.call(REGISTRY[DEFAULT_CODE].strings, key)) {
      return REGISTRY[DEFAULT_CODE].strings[key];
    }
    return key;
  }

  function set(code) {
    if (!isCode(code)) return false;
    current = REGISTRY[code];
    persist(code);
    apply();
    return true;
  }

  function applyStrings() {
    var nodes = document.querySelectorAll("[data-i18n]");
    for (var i = 0; i < nodes.length; i += 1) {
      nodes[i].textContent = t(nodes[i].getAttribute("data-i18n"));
    }
  }

  function apply() {
    document.documentElement.lang = current.htmlLang;

    var flag = document.getElementById("cronus-lang-flag");
    if (flag) flag.src = current.flag;

    var code = document.getElementById("cronus-lang-code");
    if (code) code.textContent = current.label;

    var trigger = document.getElementById("cronus-lang-btn");
    if (trigger) {
      trigger.setAttribute("aria-label", current.code === "th" ? "เปลี่ยนภาษา" : "Language");
    }

    var options = document.querySelectorAll("#cronus-lang-menu [data-lang]");
    for (var i = 0; i < options.length; i += 1) {
      var selected = options[i].getAttribute("data-lang") === current.code;
      options[i].setAttribute("aria-checked", selected ? "true" : "false");
      options[i].classList.toggle("is-selected", selected);
    }

    applyStrings();
  }

  function wire() {
    var wrapper = document.getElementById("cronus-lang");
    var trigger = document.getElementById("cronus-lang-btn");
    var menu = document.getElementById("cronus-lang-menu");
    if (!wrapper || !trigger || !menu) return;

    function close() {
      menu.hidden = true;
      trigger.setAttribute("aria-expanded", "false");
    }

    trigger.addEventListener("click", function (event) {
      event.stopPropagation();
      var willOpen = menu.hidden;
      menu.hidden = !willOpen;
      trigger.setAttribute("aria-expanded", willOpen ? "true" : "false");
    });

    var options = menu.querySelectorAll("[data-lang]");
    for (var i = 0; i < options.length; i += 1) {
      options[i].addEventListener("click", function (event) {
        event.stopPropagation();
        set(this.getAttribute("data-lang"));
        close();
        trigger.focus();
      });
    }

    document.addEventListener("click", function (event) {
      if (!wrapper.contains(event.target)) close();
    });

    document.addEventListener("keydown", function (event) {
      if ((event.key === "Escape" || event.key === "Esc") && !menu.hidden) {
        close();
        trigger.focus();
      }
    });
  }

  function init() {
    if (document.documentElement.dataset.cronusLangInit === "1") return;
    document.documentElement.dataset.cronusLangInit = "1";
    current = REGISTRY[readStoredCode()];
    apply();
    wire();
  }

  window.CronusLanguage = Object.freeze({
    get: get,
    set: set,
    t: t
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
