/**
 * main.js — Client-side enhancements for WorkoutTracker.
 * No frameworks; plain ES6 for simplicity and criteria 1.7 compliance.
 */

"use strict";

// ---------------------------------------------------------------------------
// Auto-dismiss flash alerts after 4 seconds
// ---------------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", () => {
  const alerts = document.querySelectorAll(".alert.alert-dismissible");

  alerts.forEach((alert) => {
    setTimeout(() => {
      // Use Bootstrap's dismiss API if available, else just hide
      const bsAlert = window.bootstrap
        ? bootstrap.Alert.getOrCreateInstance(alert)
        : null;
      if (bsAlert) {
        bsAlert.close();
      } else {
        alert.style.display = "none";
      }
    }, 4000);
  });
});

// ---------------------------------------------------------------------------
// Highlight the current nav link based on the URL
// ---------------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", () => {
  const currentPath = window.location.pathname;
  const navLinks = document.querySelectorAll(".navbar-nav .nav-link");

  navLinks.forEach((link) => {
    if (link.getAttribute("href") === currentPath) {
      link.classList.add("active");
      link.setAttribute("aria-current", "page");
    }
  });
});

// ---------------------------------------------------------------------------
// Confirm before submitting any form with data-confirm attribute
// (fallback for browsers that don't support the onsubmit inline attribute)
// ---------------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (e) => {
      const message = form.dataset.confirm || "Are you sure?";
      if (!window.confirm(message)) {
        e.preventDefault();
      }
    });
  });
});
