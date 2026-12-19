/* Runs before first paint: applies the saved (or system) theme without flicker. */
(function () {
  "use strict";
  var root = document.documentElement;
  var themes = ["porcelain", "sand", "mint", "slate", "aurora"];
  var saved = null;
  try { saved = window.localStorage.getItem("lm-theme"); } catch (e) { /* storage may be blocked */ }
  var dark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  var fallback = dark ? root.getAttribute("data-default-dark") : root.getAttribute("data-default-light");
  root.setAttribute("data-theme", themes.indexOf(saved) !== -1 ? saved : (fallback || "porcelain"));
})();
