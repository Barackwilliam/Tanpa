/* TANPA: show a spinner on the button that was pressed so people don't press twice.
   Used on the website and in the admin. No dependencies. */
(function () {
  "use strict";
  var d = document;
  var BTN = ".btn, .tp-btn, .hdr-btn, .msheet-btns a, button, [type=submit]";

  function busy(el, ms) {
    if (!el || el.classList.contains("is-busy")) return;
    el.classList.add("is-busy");
    el.setAttribute("aria-busy", "true");
    var s = d.createElement("span");
    s.className = "busy-spin";
    s.setAttribute("aria-hidden", "true");
    el.appendChild(s);
    // A download or new tab leaves us on the same page: give the button back.
    setTimeout(function () { idle(el); }, ms || 8000);
  }

  function idle(el) {
    el.classList.remove("is-busy");
    el.removeAttribute("aria-busy");
    if (el.tagName === "BUTTON" || el.tagName === "INPUT") el.disabled = false;
    var s = el.querySelector(":scope > .busy-spin");
    if (s) s.remove();
    var f = el.form || el.closest("form");
    if (f) delete f.dataset.busy;
  }

  // Forms: run last (bubble on document) so page scripts can cancel first.
  d.addEventListener("submit", function (e) {
    var f = e.target;
    if (e.defaultPrevented || f.hasAttribute("data-no-busy")) return;
    if (f.dataset.busy) { e.preventDefault(); return; } // second press while sending
    f.dataset.busy = "1";
    var b = e.submitter || f.querySelector("[type=submit], button:not([type])");
    if (!b) return;
    busy(b, f.target === "_blank" ? 3000 : 15000);
    // Disable after the browser has read the submitter's name/value.
    setTimeout(function () { if (b.classList.contains("is-busy")) b.disabled = true; }, 0);
  });

  // Links that look like buttons: show the spinner while the next page loads.
  d.addEventListener("click", function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a || !a.matches(BTN) || a.hasAttribute("data-no-busy")) return;
    var href = a.getAttribute("href");
    if (!href || href.charAt(0) === "#" || /^(javascript|mailto|tel):/i.test(href)) return;
    if (a.target === "_blank" || a.hasAttribute("download")) return;
    if (a.classList.contains("is-busy")) { e.preventDefault(); return; }
    busy(a, /\.pdf|download|\/card\//i.test(href) ? 3000 : 10000);
  });

  // Back button restores the page from cache: clear any spinners.
  window.addEventListener("pageshow", function (e) {
    if (e.persisted) d.querySelectorAll(".is-busy").forEach(idle);
  });
})();
