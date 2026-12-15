(function (global) {
  "use strict";

  const VALID_FORMS = [
    "tablet",
    "capsule",
    "syrup",
    "drops",
    "injection",
    "ointment",
    "inhaler",
  ];

  function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  async function apiRequest(url, options) {
    const opts = Object.assign({ headers: {} }, options || {});
    if (opts.body && !(opts.body instanceof FormData) && typeof opts.body !== "string") {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(opts.body);
    }
    const resp = await fetch(url, opts);
    let data = {};
    try {
      data = await resp.json();
    } catch (_e) {
      data = {};
    }
    if (!resp.ok) {
      const err = new Error(data.error || `Request failed (${resp.status})`);
      err.status = resp.status;
      err.data = data;
      throw err;
    }
    return data;
  }

  function showAlert(el, message, type) {
    if (!el) return;
    el.className = `alert alert-${type || "info"}`;
    el.textContent = message;
    el.classList.remove("hidden");
  }

  function hideAlert(el) {
    if (!el) return;
    el.classList.add("hidden");
  }

  function formatQuantityNumeral(qty) {
    if (qty === null || qty === undefined || qty === "") return "0";
    const num = Number(qty);
    if (Number.isNaN(num)) return String(qty);
    const whole = Math.floor(num);
    const frac = Math.round((num - whole) * 100) / 100;
    if (Math.abs(frac - 0.5) < 0.05) {
      return whole > 0 ? `${whole}\u00BD` : "\u00BD";
    }
    return Number.isInteger(num) ? String(num) : String(num);
  }

  function getFormSvg(form, size) {
    const s = size || 54;
    const f = (form || "tablet").toLowerCase();
    switch (f) {
      case "tablet":
        return `<svg width="${s}" height="${s}" viewBox="0 0 64 64" aria-hidden="true">
          <circle cx="32" cy="32" r="24" fill="#F3DDE2" stroke="#8E6B88" stroke-width="3.5"/>
          <line x1="14" y1="32" x2="50" y2="32" stroke="#8E6B88" stroke-width="3.5" stroke-linecap="round"/>
          <circle cx="24" cy="22" r="3" fill="#D8A7B1"/>
        </svg>`;
      case "capsule":
        return `<svg width="${s}" height="${s}" viewBox="0 0 64 64" aria-hidden="true">
          <g transform="rotate(-35 32 32)">
            <rect x="10" y="20" width="44" height="24" rx="12" fill="#F3DDE2" stroke="#4A3548" stroke-width="3"/>
            <path d="M32 20H42C48.6 20 54 25.4 54 32C54 38.6 48.6 44 42 44H32V20Z" fill="#8E6B88" stroke="#4A3548" stroke-width="3"/>
          </g>
        </svg>`;
      case "syrup":
        return `<svg width="${s}" height="${s}" viewBox="0 0 64 64" aria-hidden="true">
          <rect x="24" y="8" width="16" height="8" rx="2" fill="#5E4260"/>
          <path d="M25 16H39L44 24V52C44 54.2 42.2 56 40 56H24C21.8 56 20 54.2 20 52V24L25 16Z" fill="#F3DDE2" stroke="#4A3548" stroke-width="3"/>
          <rect x="22" y="34" width="20" height="14" fill="#D8A7B1" opacity="0.85"/>
          <path d="M32 26V34M28 30H36" stroke="#C8606E" stroke-width="3" stroke-linecap="round"/>
        </svg>`;
      case "drops":
        return `<svg width="${s}" height="${s}" viewBox="0 0 64 64" aria-hidden="true">
          <path d="M27 10H37L39 20H25L27 10Z" fill="#5E4260"/>
          <rect x="21" y="20" width="22" height="28" rx="6" fill="#F3DDE2" stroke="#8E6B88" stroke-width="3"/>
          <path d="M32 50C32 50 26 56 26 58.5C26 60.5 28.7 62 32 62C35.3 62 38 60.5 38 58.5C38 56 32 50 32 50Z" fill="#B08BA8"/>
        </svg>`;
      case "injection":
        return `<svg width="${s}" height="${s}" viewBox="0 0 64 64" aria-hidden="true">
          <g transform="rotate(-40 32 32)">
            <rect x="20" y="18" width="24" height="28" rx="4" fill="#F3DDE2" stroke="#4A3548" stroke-width="3"/>
            <line x1="32" y1="8" x2="32" y2="18" stroke="#4A3548" stroke-width="3"/>
            <line x1="25" y1="8" x2="39" y2="8" stroke="#4A3548" stroke-width="3.5" stroke-linecap="round"/>
            <line x1="32" y1="46" x2="32" y2="59" stroke="#8A7586" stroke-width="3" stroke-linecap="round"/>
          </g>
        </svg>`;
      case "ointment":
        return `<svg width="${s}" height="${s}" viewBox="0 0 64 64" aria-hidden="true">
          <g transform="rotate(-25 32 32)">
            <path d="M20 14H44L41 44H23L20 14Z" fill="#F3DDE2" stroke="#8E6B88" stroke-width="3"/>
            <rect x="27" y="44" width="10" height="8" rx="2" fill="#5E4260"/>
            <path d="M27 28H37M32 23V33" stroke="#8E6B88" stroke-width="3" stroke-linecap="round"/>
          </g>
        </svg>`;
      case "inhaler":
        return `<svg width="${s}" height="${s}" viewBox="0 0 64 64" aria-hidden="true">
          <rect x="22" y="10" width="14" height="14" rx="3" fill="#5E4260" stroke="#4A3548" stroke-width="2.5"/>
          <path d="M20 20H38V44H48V54H24C21.8 54 20 52.2 20 50V20Z" fill="#B08BA8" stroke="#4A3548" stroke-width="3" stroke-linejoin="round"/>
        </svg>`;
      default:
        return `<svg width="${s}" height="${s}" viewBox="0 0 64 64" aria-hidden="true">
          <circle cx="32" cy="32" r="22" fill="#F3DDE2" stroke="#8E6B88" stroke-width="3"/>
        </svg>`;
    }
  }

  function getHalfPillSvg(size) {
    const s = size || 38;
    return `<svg width="${s}" height="${s}" viewBox="0 0 48 48" aria-hidden="true">
      <path d="M24 6A18 18 0 0 0 24 42Z" fill="#D8A7B1" stroke="#8E6B88" stroke-width="3"/>
      <line x1="24" y1="6" x2="24" y2="42" stroke="#4A3548" stroke-width="3" stroke-dasharray="3 3"/>
    </svg>`;
  }

  function getSlotIconSvg(slot, size) {
    const s = size || 48;
    if (slot === "morning") {
      return `<svg width="${s}" height="${s}" viewBox="0 0 64 64" aria-hidden="true">
        <path d="M12 44H52" stroke="#8E6B88" stroke-width="4" stroke-linecap="round"/>
        <path d="M20 44A12 12 0 0 1 44 44" fill="#D8A7B1" stroke="#8E6B88" stroke-width="3"/>
        <line x1="32" y1="16" x2="32" y2="24" stroke="#B08BA8" stroke-width="4" stroke-linecap="round"/>
        <line x1="16" y1="24" x2="21" y2="29" stroke="#B08BA8" stroke-width="4" stroke-linecap="round"/>
        <line x1="48" y1="24" x2="43" y2="29" stroke="#B08BA8" stroke-width="4" stroke-linecap="round"/>
      </svg>`;
    }
    if (slot === "afternoon") {
      return `<svg width="${s}" height="${s}" viewBox="0 0 64 64" aria-hidden="true">
        <circle cx="32" cy="32" r="13" fill="#E6D5EA" stroke="#8E6B88" stroke-width="3.5"/>
        <line x1="32" y1="8" x2="32" y2="14" stroke="#8E6B88" stroke-width="4" stroke-linecap="round"/>
        <line x1="32" y1="50" x2="32" y2="56" stroke="#8E6B88" stroke-width="4" stroke-linecap="round"/>
        <line x1="8" y1="32" x2="14" y2="32" stroke="#8E6B88" stroke-width="4" stroke-linecap="round"/>
        <line x1="50" y1="32" x2="56" y2="32" stroke="#8E6B88" stroke-width="4" stroke-linecap="round"/>
        <line x1="15" y1="15" x2="20" y2="20" stroke="#8E6B88" stroke-width="4" stroke-linecap="round"/>
        <line x1="44" y1="44" x2="49" y2="49" stroke="#8E6B88" stroke-width="4" stroke-linecap="round"/>
        <line x1="49" y1="15" x2="44" y2="20" stroke="#8E6B88" stroke-width="4" stroke-linecap="round"/>
        <line x1="20" y1="44" x2="15" y2="49" stroke="#8E6B88" stroke-width="4" stroke-linecap="round"/>
      </svg>`;
    }
    return `<svg width="${s}" height="${s}" viewBox="0 0 64 64" aria-hidden="true">
      <path d="M40 14A18 18 0 1 0 50 44A14 14 0 1 1 40 14Z" fill="#5E4260" stroke="#4A3548" stroke-width="2.5"/>
      <circle cx="48" cy="20" r="3.5" fill="#D8A7B1"/>
      <circle cx="52" cy="30" r="2.2" fill="#F3DDE2"/>
    </svg>`;
  }

  function getFoodDiagramSvg(food) {
    const f = (food || "").toLowerCase();
    if (!f || f === "none") return "";

    const plateSvg = `<svg width="44" height="44" viewBox="0 0 48 48" aria-hidden="true">
      <circle cx="24" cy="24" r="18" fill="#ffffff" stroke="#8A7586" stroke-width="3"/>
      <circle cx="24" cy="24" r="11" fill="#F3DDE2" stroke="#D8A7B1" stroke-width="2"/>
    </svg>`;

    const pillSvg = `<svg width="32" height="32" viewBox="0 0 48 48" aria-hidden="true">
      <circle cx="24" cy="24" r="16" fill="#8E6B88" stroke="#4A3548" stroke-width="3"/>
      <line x1="12" y1="24" x2="36" y2="24" stroke="#ffffff" stroke-width="3"/>
    </svg>`;

    const arrowSvg = `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#5E4260" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <line x1="4" y1="12" x2="20" y2="12"/>
      <polyline points="14 6 20 12 14 18"/>
    </svg>`;

    if (f === "before") {
      return `<div class="p-food-diagram">${pillSvg}${arrowSvg}${plateSvg}</div>`;
    }
    if (f === "after") {
      return `<div class="p-food-diagram">${plateSvg}${arrowSvg}${pillSvg}</div>`;
    }
    if (f === "with") {
      const plusSvg = `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#6FA987" stroke-width="3.5" stroke-linecap="round" aria-hidden="true">
        <line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>
      </svg>`;
      return `<div class="p-food-diagram">${plateSvg}${plusSvg}${pillSvg}</div>`;
    }
    return "";
  }

  function showToast(message, type) {
    let stack = document.getElementById("picrx-toast-stack");
    if (!stack) {
      stack = document.createElement("div");
      stack.id = "picrx-toast-stack";
      stack.className = "toast-stack";
      document.body.appendChild(stack);
    }
    const item = document.createElement("div");
    item.className = `toast-item toast-${type || "info"}`;
    item.textContent = message;
    stack.appendChild(item);
    setTimeout(() => item.remove(), 3600);
  }

  global.PicRx = {
    VALID_FORMS,
    escapeHtml,
    apiRequest,
    showAlert,
    hideAlert,
    showToast,
    formatQuantityNumeral,
    getFormSvg,
    getHalfPillSvg,
    getSlotIconSvg,
    getFoodDiagramSvg,
  };
})(window);
