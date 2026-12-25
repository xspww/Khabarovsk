const SELECTORS = [
  "#process-priority",
  "#cpu-mode",
  "#ram-limit-preset",
  "#executor-selected",
  "#window-size-preset",
  "#cronus-theme",
];
const enhanced = new WeakMap();

function selectedOption(select) {
  return select.options[select.selectedIndex] || select.options[0] || null;
}

function optionLabel(option) {
  return String(option?.textContent || "").trim();
}

function closeSelect(state) {
  state.root.classList.remove("is-open");
  state.button.setAttribute("aria-expanded", "false");
  syncCardMenuClass();
}

// Keeps an open menu visible: .queue-card clips with overflow:hidden and a
// following card would otherwise paint over the absolute-positioned menu.
function syncCardMenuClass() {
  document.querySelectorAll(".queue-card.card-menu-open").forEach((card) => {
    if (!card.querySelector(".custom-select.is-open")) {
      card.classList.remove("card-menu-open");
    }
  });
  const openRoot = document.querySelector(".custom-select.is-open");
  const openCard = openRoot ? openRoot.closest(".queue-card") : null;
  if (openCard) openCard.classList.add("card-menu-open");
}

function closeOthers(current) {
  document.querySelectorAll(".custom-select.is-open").forEach((root) => {
    if (root !== current.root) {
      root.classList.remove("is-open");
      root.querySelector(".custom-select-button")?.setAttribute("aria-expanded", "false");
    }
  });
  syncCardMenuClass();
}

function syncSelect(select) {
  const state = enhanced.get(select);
  if (!state) return;
  const nativeOptions = Array.from(select.options).map(optionLabel);
  const customOptions = state.options.map((button) => String(button.textContent || "").trim());
  if (nativeOptions.length !== customOptions.length || nativeOptions.some((label, index) => label !== customOptions[index])) {
    buildOptions(select, state);
  }
  const option = selectedOption(select);
  state.label.textContent = optionLabel(option);
  state.options.forEach((button) => {
    const active = button.dataset.value === select.value;
    button.classList.toggle("is-selected", active);
    button.setAttribute("aria-selected", String(active));
  });
}

function chooseValue(select, value) {
  if (select.value !== value) {
    select.value = value;
    select.dispatchEvent(new Event("change", { bubbles: true }));
  }
  syncSelect(select);
}

function buildOptions(select, state) {
  state.menu.innerHTML = "";
  state.options = Array.from(select.options).map((option) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "custom-select-option";
    button.dataset.value = option.value;
    button.setAttribute("role", "option");
    button.textContent = optionLabel(option);
    button.addEventListener("click", () => {
      chooseValue(select, option.value);
      closeSelect(state);
      state.button.focus();
    });
    state.menu.appendChild(button);
    return button;
  });
}

function moveSelection(select, state, direction) {
  const options = Array.from(select.options);
  if (!options.length) return;
  const current = Math.max(0, select.selectedIndex);
  const next = Math.max(0, Math.min(options.length - 1, current + direction));
  chooseValue(select, options[next].value);
}

function createSelectShell(select) {
  const root = document.createElement("div");
  root.className = "custom-select";
  root.dataset.nativeSelect = select.id || "";

  const button = document.createElement("button");
  button.type = "button";
  button.className = "custom-select-button";
  button.setAttribute("aria-haspopup", "listbox");
  button.setAttribute("aria-expanded", "false");

  const label = document.createElement("span");
  label.className = "custom-select-label";

  const caret = document.createElement("span");
  caret.className = "custom-select-caret";
  caret.setAttribute("aria-hidden", "true");

  const menu = document.createElement("div");
  menu.className = "custom-select-menu";
  menu.setAttribute("role", "listbox");

  button.append(label, caret);
  root.append(button, menu);
  select.insertAdjacentElement("afterend", root);
  select.classList.add("native-select-hidden");
  select.setAttribute("aria-hidden", "true");
  select.tabIndex = -1;
  return { root, button, label, caret, menu, options: [] };
}

function toggleMenu(select, state) {
  const open = state.root.classList.contains("is-open");
  closeOthers(state);
  state.root.classList.toggle("is-open", !open);
  state.button.setAttribute("aria-expanded", String(!open));
  syncSelect(select);
  syncCardMenuClass();
}

function handleButtonClick(select, state, event) {
  event.stopPropagation();
  toggleMenu(select, state);
}

function handleSelectKeydown(select, state, event) {
  if (event.key === "Escape") {
    closeSelect(state);
    return;
  }
  if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    event.preventDefault();
    moveSelection(select, state, event.key === "ArrowDown" ? 1 : -1);
    state.root.classList.add("is-open");
    state.button.setAttribute("aria-expanded", "true");
    syncCardMenuClass();
  }
  if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    state.button.click();
  }
}

function enhanceSelect(select) {
  if (!select || enhanced.has(select)) return;
  const state = createSelectShell(select);
  enhanced.set(select, state);
  buildOptions(select, state);
  syncSelect(select);
  state.button.addEventListener("click", (event) => {
    handleButtonClick(select, state, event);
  });
  state.button.addEventListener("keydown", (event) => {
    handleSelectKeydown(select, state, event);
  });
  select.addEventListener("change", () => syncSelect(select));
}

function syncAll() {
  if (document.hidden) return;
  SELECTORS.forEach((selector) => {
    document.querySelectorAll(selector).forEach((select) => {
      enhanceSelect(select);
      syncSelect(select);
    });
  });
}

document.addEventListener("click", () => {
  document.querySelectorAll(".custom-select.is-open").forEach((root) => {
    root.classList.remove("is-open");
    root.querySelector(".custom-select-button")?.setAttribute("aria-expanded", "false");
  });
  syncCardMenuClass();
});

window.CronusCustomSelectSync = (id) => {
  const select = document.getElementById(id);
  if (!select) return;
  enhanceSelect(select);
  syncSelect(select);
};

syncAll();
// Was 400ms forever (150 DOM walks/min even when idle/hidden).
// 2000ms + hidden-skip + refocus resync: no visual change.
setInterval(syncAll, 2000);
document.addEventListener("visibilitychange", function () {
  if (!document.hidden) syncAll();
});
