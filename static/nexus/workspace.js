(() => {
  const root = document.documentElement;
  const themeOptions = document.querySelector("#theme-options");
  function applyTheme(theme) {
    if (theme === "light" || theme === "dark") root.dataset.theme = theme;
    else delete root.dataset.theme;
  }
  let preference = "system";
  try { preference = localStorage.getItem("medistock.theme") || "system"; } catch {}
  applyTheme(preference);
  if (!themeOptions) return;
  for (const radio of themeOptions.querySelectorAll("input")) {
    radio.checked = radio.value === (root.dataset.theme || "system");
    radio.addEventListener("change", () => {
      applyTheme(radio.value);
      try { localStorage.setItem("medistock.theme", radio.value); } catch {}
    });
  }
  themeOptions.hidden = false;

  const sidebar = document.querySelector("#sidebar");
  const toggle = document.querySelector("#nav-toggle");
  if (sidebar && toggle) {
    function showSidebar(open) {
      sidebar.hidden = !open;
      toggle.setAttribute("aria-expanded", String(open));
    }
    const compact = matchMedia("(max-width: 56rem)");
    showSidebar(!compact.matches);
    compact.addEventListener("change", () => showSidebar(!compact.matches));
    toggle.hidden = false;
    toggle.addEventListener("click", () => showSidebar(sidebar.hidden));
  }

  const preferences = document.querySelector(".preferences");
  preferences.addEventListener("focusout", event => {
    if (event.relatedTarget && !preferences.contains(event.relatedTarget)) preferences.open = false;
  });
  document.addEventListener("click", event => {
    if (!preferences.contains(event.target)) preferences.open = false;
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && preferences.open) {
      preferences.open = false;
      preferences.querySelector("summary").focus();
    }
  });

  const dialog = document.querySelector("#quick-dialog");
  const quickOpen = document.querySelector("#quick-open");
  const recordInput = document.querySelector(".entry-form :is(#id_batch, #id_item)");
  const recordSummary = document.querySelector(".summary-card .record-fields");
  if (recordInput && recordSummary) {
    function syncSummary() {
      recordSummary.hidden = recordInput.value !== recordInput.defaultValue;
    }
    recordInput.addEventListener("input", syncSummary);
    window.addEventListener("pageshow", syncSummary);
  }
  if (dialog && typeof dialog.showModal === "function") {
    quickOpen.hidden = false;
    function openQuickDialog() {
      if (!dialog.open) dialog.showModal();
      dialog.querySelector("input[type=search]")?.focus();
    }
    quickOpen.addEventListener("click", openQuickDialog);
    document.addEventListener("keydown", event => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        openQuickDialog();
      }
    });
  }
  const visibility = document.querySelector("#password-toggle");
  if (visibility) {
    const password = document.getElementById(visibility.getAttribute("aria-controls"));
    visibility.hidden = false;
    visibility.addEventListener("click", () => {
      const reveal = password.type === "password";
      password.type = reveal ? "text" : "password";
      visibility.setAttribute("aria-pressed", String(reveal));
    });
  }
  document.querySelector("#form-errors, #receipt-preview, #operation-status, #preview-title")?.focus();
  document.addEventListener("submit", event => event.target.setAttribute("aria-busy", "true"));
  window.addEventListener("pageshow", () => {
    for (const form of document.querySelectorAll("form[aria-busy]")) form.removeAttribute("aria-busy");
  });
})();
