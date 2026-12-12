// LeaseFlow Lite — small progressive enhancements. No framework, no build step.
"use strict";

document.addEventListener("DOMContentLoaded", () => {
  // Close buttons on flash messages
  document.querySelectorAll(".flash-close").forEach((btn) => {
    btn.addEventListener("click", () => btn.closest(".flash").remove());
  });

  // Native confirm() before destructive form submits: <form data-confirm="Are you sure?">
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  // Filters that submit as soon as the selection changes
  document.querySelectorAll("select[data-autosubmit]").forEach((select) => {
    select.addEventListener("change", () => select.form.submit());
  });

  // <dialog> modals: [data-open-dialog="id"] opens, [data-close-dialog] closes
  document.querySelectorAll("[data-open-dialog]").forEach((btn) => {
    btn.addEventListener("click", () => document.getElementById(btn.dataset.openDialog).showModal());
  });
  document.querySelectorAll("[data-close-dialog]").forEach((btn) => {
    btn.addEventListener("click", () => btn.closest("dialog").close());
  });
  document.querySelectorAll("dialog[data-open-on-load]").forEach((dialog) => dialog.showModal());

  setupQuotePreview();
});

function formatMoney(value) {
  return "€" + Number(value).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

// Live monthly-rental preview on the quote form (POST /api/quotes/preview, debounced 300 ms)
function setupQuotePreview() {
  const panel = document.querySelector("[data-testid='preview-panel']");
  if (!panel) return;

  const vehicle = document.getElementById("vehicle_id");
  const term = document.getElementById("term_months");
  const km = document.getElementById("km_per_year");
  const part = (id) => panel.querySelector(`[data-testid='${id}']`);
  const show = (id) => {
    for (const name of ["preview-placeholder", "preview-loading", "preview-error", "preview-result"]) {
      part(name).hidden = name !== id;
    }
  };

  let timer = null;
  let controller = null;

  async function update() {
    const option = vehicle.selectedOptions[0];
    const price = option ? option.dataset.price : "";
    if (!price) {
      show("preview-placeholder");
      return;
    }
    if (controller) controller.abort();
    controller = new AbortController();
    show("preview-loading");
    try {
      const response = await fetch("/api/quotes/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ price, term_months: term.value, km_per_year: km.value }),
        signal: controller.signal,
      });
      const body = await response.json();
      if (!response.ok) {
        const message = body.errors ? Object.values(body.errors).join("; ") : body.detail;
        part("preview-error").textContent = message || "Could not calculate the rental";
        show("preview-error");
        return;
      }
      part("preview-rv").textContent = body.rv_percent;
      part("preview-residual").textContent = formatMoney(body.residual_value);
      part("preview-depreciation").textContent = formatMoney(body.depreciation);
      part("preview-interest").textContent = formatMoney(body.interest);
      part("preview-service").textContent = formatMoney(body.service);
      part("preview-monthly").textContent = formatMoney(body.monthly_rental);
      show("preview-result");
    } catch (err) {
      if (err.name === "AbortError") return;
      part("preview-error").textContent = "Could not calculate the rental";
      show("preview-error");
    }
  }

  const schedule = () => {
    clearTimeout(timer);
    timer = setTimeout(update, 300);
  };
  [vehicle, term].forEach((el) => el.addEventListener("change", schedule));
  km.addEventListener("input", schedule);
  update();
}
