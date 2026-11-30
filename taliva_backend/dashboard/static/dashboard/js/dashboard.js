(() => {
  const root = document.documentElement;
  const themeToggle = document.querySelector("[data-theme-toggle]");
  const setTheme = (theme) => {
    root.dataset.theme = theme;
    if (themeToggle) {
      const dark = theme === "dark";
      themeToggle.setAttribute("aria-pressed", String(dark));
      themeToggle.setAttribute("aria-label", `Switch to ${dark ? "light" : "dark"} mode`);
      const label = themeToggle.querySelector(".theme-label");
      if (label) label.textContent = dark ? "Light" : "Dark";
      const glyph = themeToggle.querySelector(".theme-glyph");
      if (glyph) glyph.textContent = dark ? "☼" : "☾";
    }
  };
  setTheme(root.dataset.theme || "dark");
  themeToggle?.addEventListener("click", () => {
    const next = root.dataset.theme === "dark" ? "light" : "dark";
    setTheme(next);
    try { localStorage.setItem("taliva-theme", next); } catch (_) { /* Storage may be disabled. */ }
  });

  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!window.confirm(form.dataset.confirm || "Continue with this action?")) {
        event.preventDefault();
        return;
      }
      const submitter = event.submitter || form.querySelector("button[type=submit]");
      if (submitter) {
        submitter.disabled = true;
        submitter.setAttribute("aria-busy", "true");
        submitter.dataset.originalText = submitter.textContent.trim();
        submitter.textContent = "Working…";
      }
    });
  });
  document.querySelectorAll("form:not([data-confirm])").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!form.checkValidity()) return;
      const submitter = event.submitter;
      if (submitter && submitter.type === "submit") {
        submitter.disabled = true;
        submitter.setAttribute("aria-busy", "true");
        submitter.textContent = "Working…";
      }
    });
  });

  const roleSelect = document.querySelector("[data-user-role]");
  const operatorFields = document.querySelector("[data-operator-fields]");
  if (roleSelect && operatorFields) {
    const updateOperatorFields = () => {
      operatorFields.hidden = roleSelect.value !== "operator";
    };
    roleSelect.addEventListener("change", updateOperatorFields);
    updateOperatorFields();
  }

  const sidebar = document.getElementById("dashboard-sidebar");
  const toggle = document.querySelector("[data-menu-toggle]");
  const scrim = document.querySelector("[data-menu-close]");
  if (!sidebar || !toggle || !scrim) return;

  const closeMenu = () => {
    sidebar.classList.remove("is-open");
    scrim.classList.remove("is-visible");
    toggle.setAttribute("aria-expanded", "false");
  };

  toggle.addEventListener("click", () => {
    const open = !sidebar.classList.contains("is-open");
    sidebar.classList.toggle("is-open", open);
    scrim.classList.toggle("is-visible", open);
    toggle.setAttribute("aria-expanded", String(open));
  });
  scrim.addEventListener("click", closeMenu);
  sidebar.querySelectorAll("a").forEach((link) => link.addEventListener("click", closeMenu));
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeMenu();
  });
})();
