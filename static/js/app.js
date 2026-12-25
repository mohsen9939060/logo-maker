/* UI behaviour: theme picker, popover menus, loading state. No user-facing strings here. */
(function () {
  "use strict";
  var root = document.documentElement;
  var themeButtons = [].slice.call(document.querySelectorAll("[data-theme-btn]"));
  var menus = [].slice.call(document.querySelectorAll("details[data-menu]"));

  function hasSavedTheme() {
    try { return !!window.localStorage.getItem("lm-theme"); } catch (e) { return false; }
  }

  function markActive() {
    var current = root.getAttribute("data-theme");
    themeButtons.forEach(function (btn) {
      btn.setAttribute("aria-pressed", String(btn.getAttribute("data-theme-btn") === current));
    });
  }

  function setTheme(name) {
    root.setAttribute("data-theme", name);
    try { window.localStorage.setItem("lm-theme", name); } catch (e) { /* ignore */ }
    markActive();
  }

  themeButtons.forEach(function (btn) {
    btn.addEventListener("click", function () { setTheme(btn.getAttribute("data-theme-btn")); });
  });

  /* Follow the system dark/light setting until the user picks a theme. */
  if (window.matchMedia) {
    var mq = window.matchMedia("(prefers-color-scheme: dark)");
    var onChange = function () {
      if (hasSavedTheme()) { return; }
      root.setAttribute("data-theme", mq.matches
        ? root.getAttribute("data-default-dark") : root.getAttribute("data-default-light"));
      markActive();
    };
    if (mq.addEventListener) { mq.addEventListener("change", onChange); }
  }

  /* Only one menu open at a time; close on outside click and Escape. */
  menus.forEach(function (menu) {
    menu.addEventListener("toggle", function () {
      if (!menu.open) { return; }
      menus.forEach(function (other) { if (other !== menu) { other.open = false; } });
    });
  });
  document.addEventListener("click", function (event) {
    menus.forEach(function (menu) { if (menu.open && !menu.contains(event.target)) { menu.open = false; } });
  });
  document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") { return; }
    menus.forEach(function (menu) {
      if (menu.open) { menu.open = false; menu.querySelector("summary").focus(); }
    });
  });

  /* Show skeleton tiles while the next batch of logos is being generated. */
  var form = document.querySelector("[data-generate-form]");
  var loading = document.querySelector("[data-loading]");
  var results = document.querySelector("[data-results]");
  function setBusy(busy) {
    if (!form || !loading) { return; }
    loading.hidden = !busy;
    if (results) { results.hidden = busy; }
    if (busy) { form.setAttribute("aria-busy", "true"); } else { form.removeAttribute("aria-busy"); }
  }
  if (form && loading) {
    form.addEventListener("submit", function () { setBusy(true); });
    document.addEventListener("click", function (event) {
      var link = event.target.closest && event.target.closest(".more a");
      if (link) { setBusy(true); }
    });
    window.addEventListener("pageshow", function (event) { if (event.persisted) { setBusy(false); } });
  }

  /* Forms with data-confirm ask before submitting (text comes from the server, translated). */
  [].slice.call(document.querySelectorAll("form[data-confirm]")).forEach(function (confirmForm) {
    confirmForm.addEventListener("submit", function (event) {
      if (!window.confirm(confirmForm.getAttribute("data-confirm"))) { event.preventDefault(); }
    });
  });

  /* Stars: toggle a favorite on the server; the CSRF token is read from its cookie. */
  function csrfToken() {
    var match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : "";
  }
  [].slice.call(document.querySelectorAll("[data-star]")).forEach(function (star) {
    star.addEventListener("click", function () {
      if (star.disabled) { return; }
      star.disabled = true;
      fetch(star.getAttribute("data-url"), {
        method: "POST", credentials: "same-origin",
        headers: { "X-CSRFToken": csrfToken(), "Content-Type": "application/x-www-form-urlencoded" },
        body: star.getAttribute("data-spec")
      }).then(function (response) {
        return response.json().then(function (data) { return { ok: response.ok, data: data }; });
      }).then(function (result) {
        if (!result.ok) { star.setAttribute("aria-invalid", "true"); return; }
        star.removeAttribute("aria-invalid");
        star.setAttribute("aria-pressed", String(result.data.starred));
        var tile = star.closest(".logo-tile");
        if (tile && !result.data.starred && star.closest("[data-favorites-list]")) { tile.remove(); syncPicks(); }
      }).catch(function () { star.setAttribute("aria-invalid", "true"); })
        .then(function () { star.disabled = false; });
    });
  });

  /* Editor: apply a change as soon as a control changes (the Apply button still works without JS). */
  [].slice.call(document.querySelectorAll("form[data-autosubmit]")).forEach(function (editorForm) {
    var timer = null;
    editorForm.addEventListener("change", function () {
      window.clearTimeout(timer);
      timer = window.setTimeout(function () {
        if (editorForm.requestSubmit) { editorForm.requestSubmit(); } else { editorForm.submit(); }
      }, 200);
    });
  });

  /* Favorites: exactly two logos can be picked for combining. */
  var combineForm = document.querySelector("[data-combine]");
  function syncPicks() {
    if (!combineForm) { return; }
    var picks = [].slice.call(document.querySelectorAll("[data-pick]"));
    var chosen = picks.filter(function (box) { return box.checked; }).length;
    combineForm.querySelector("[data-combine-button]").disabled = chosen !== 2;
    picks.forEach(function (box) { box.disabled = chosen >= 2 && !box.checked; });
  }
  if (combineForm) {
    document.addEventListener("change", function (event) {
      if (event.target.matches && event.target.matches("[data-pick]")) { syncPicks(); }
    });
    syncPicks();
  }

  markActive();
})();
