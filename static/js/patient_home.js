(function () {
  "use strict";

  const {
    escapeHtml,
    apiRequest,
    formatQuantityNumeral,
    getFormSvg,
    getHalfPillSvg,
    getSlotIconSvg,
    getFoodDiagramSvg,
  } = window.PicRx;
  const {
    getLabel,
    retranslatePage,
    buildMedicineInstructionText,
    buildSlotInstructionText,
    buildCourseAlertSpeech,
    getCourseAlertTtsKey,
  } = window.PicRxI18n;
  const {
    ensureAudioContext,
    playThemedChime,
    playSuccessTone,
    speakText,
    speakKey,
    onVoicesReady,
    hasVoiceForLang,
  } = window.PicRxSpeech;

  const urlParams = new URLSearchParams(window.location.search);
  const simtimeParam = urlParams.get("simtime") || "";
  const fastParam = urlParams.get("fast") === "1";

  const slotsGrid = document.getElementById("patient-slots-grid");
  const callBar = document.getElementById("patient-call-bar");
  const analysingBanner = document.getElementById("patient-analysing-banner");
  const enableAudioBtn = document.getElementById("enable-audio-btn");
  const bellLabelEl = document.getElementById("bell-label");
  const voiceFallbackIcon = document.getElementById("voice-fallback-icon");

  const foodOverlay = document.getElementById("patient-food-overlay");
  const foodOverlayCard = document.getElementById("food-overlay-card");
  const foodSlotIcon = document.getElementById("food-slot-icon");
  const foodHeadline = document.getElementById("food-headline");
  const foodSpeakBtn = document.getElementById("food-speak-btn");
  const foodVisualBody = document.getElementById("food-visual-body");
  const foodActionsRow = document.getElementById("food-actions-row");

  const courseOverlay = document.getElementById("patient-course-overlay");
  const courseOverlayCard = document.getElementById("course-overlay-card");
  const courseAlertBadge = document.getElementById("course-alert-badge");
  const courseHeadline = document.getElementById("course-headline");
  const courseSpeakBtn = document.getElementById("course-speak-btn");
  const courseAlertMeds = document.getElementById("course-alert-meds");
  const courseFollowUpVisual = document.getElementById("course-follow-up-visual");
  const courseCallButtons = document.getElementById("course-call-buttons");
  const courseDismissBtn = document.getElementById("course-dismiss-btn");

  let state = {
    lang: document.body.dataset.initialLang || localStorage.getItem("picrx_lang") || "en",
    patient: null,
    today: "",
    unclearCount: 0,
    latestPublishedId: null,
    activeMedicines: [],
    takenKeys: new Set(),
    courseAlerts: [],
    foodCheck: null,
    slotFoodStatus: {},
    callContacts: { doctor_phone: "", pharmacy_phone: "" },
    activeCourseAlert: null,
    audioEnabled: false,
    currentTheme: "afternoon",
    lastFoodPhaseKey: null,
    initialized: false,
  };

  const shownCourseKeys = new Set();
  let finishedRepeatTimer = null;
  let foodCountdownTimer = null;
  let mealReaskTimer = null;

  function activeLang() {
    return (state.patient && state.patient.language) || state.lang || localStorage.getItem("picrx_lang") || "en";
  }

  function resolveTimeTheme() {
    const preview = (urlParams.get("theme") || "").toLowerCase();
    if (preview === "morning" || preview === "afternoon" || preview === "night") {
      return preview;
    }
    let hour = new Date().getHours();
    if (simtimeParam && /^\d{1,2}:\d{2}$/.test(simtimeParam)) {
      const h = parseInt(simtimeParam.split(":")[0], 10);
      if (h >= 0 && h <= 23) hour = h;
    }
    if (hour >= 5 && hour < 12) return "morning";
    if (hour >= 12 && hour < 17) return "afternoon";
    return "night";
  }

  function applyCurrentTimeTheme() {
    const theme = resolveTimeTheme();
    state.currentTheme = theme;
    document.body.setAttribute("data-theme", theme);
    if (courseOverlayCard) {
      courseOverlayCard.setAttribute("data-theme", theme);
    }
  }

  applyCurrentTimeTheme();
  setInterval(applyCurrentTimeTheme, 60000);

  function handleMissingVoice(isMissing) {
    if (!voiceFallbackIcon) return;
    voiceFallbackIcon.classList.toggle("hidden", !isMissing);
  }

  onVoicesReady(() => {
    handleMissingVoice(!hasVoiceForLang(activeLang()));
  });

  function applyLanguageToUi() {
    const lang = activeLang();
    document.querySelectorAll(".patient-topbar .flag-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.lang === lang);
    });
    retranslatePage(lang);
    if (bellLabelEl) {
      bellLabelEl.setAttribute("data-i18n", state.audioEnabled ? "bell_on" : "bell_tap");
      bellLabelEl.textContent = getLabel(lang, state.audioEnabled ? "bell_on" : "bell_tap");
    }
    renderSchedule();
    renderCallButtons(callBar, state.callContacts.doctor_phone, state.callContacts.pharmacy_phone);
    if (state.foodCheck && !foodOverlay.classList.contains("hidden")) {
      renderFoodCheckOverlay(state.foodCheck, false);
    }
    if (state.activeCourseAlert && !courseOverlay.classList.contains("hidden")) {
      renderCourseOverlayContent(state.activeCourseAlert);
    }
    handleMissingVoice(!hasVoiceForLang(lang));
  }

  document.querySelectorAll(".patient-topbar .flag-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const nextLang = btn.dataset.lang;
      state.lang = nextLang;
      if (state.patient) state.patient.language = nextLang;
      localStorage.setItem("picrx_lang", nextLang);
      applyLanguageToUi();
      ensureAudioContext();
      speakKey("voice_confirmed", nextLang, handleMissingVoice);
      try {
        await apiRequest("/api/patient/language", {
          method: "POST",
          body: { language: nextLang },
        });
      } catch (_e) {}
    });
  });

  enableAudioBtn.addEventListener("click", () => {
    const lang = activeLang();
    ensureAudioContext();
    state.audioEnabled = true;
    enableAudioBtn.classList.add("enabled");
    if (bellLabelEl) {
      bellLabelEl.setAttribute("data-i18n", "bell_on");
      bellLabelEl.textContent = getLabel(lang, "bell_on");
    }
    playThemedChime(state.currentTheme, 1);
    speakKey("audio_enabled", lang, handleMissingVoice);
  });

  function speakerSvg() {
    return `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/>
      <path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>
    </svg>`;
  }

  function tickSvg() {
    return `<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <polyline points="20 6 9 17 4 12"/>
    </svg>`;
  }

  function mealSvg(size) {
    const s = size || 64;
    return `<svg width="${s}" height="${s}" viewBox="0 0 64 64" aria-hidden="true">
      <circle cx="32" cy="34" r="22" fill="#ffffff" stroke="#4A3548" stroke-width="3"/>
      <circle cx="32" cy="34" r="14" fill="#F3DDE2" stroke="#D8A7B1" stroke-width="2.5"/>
      <path d="M12 14V26M9 14V21M15 14V21M12 26V48" stroke="#5E4260" stroke-width="2.6" stroke-linecap="round"/>
      <path d="M52 14C54 20 54 26 52 30V48" stroke="#5E4260" stroke-width="3" stroke-linecap="round"/>
    </svg>`;
  }

  function beforeFoodCueSvg() {
    return `<div style="display:flex; align-items:center; gap:8px; background:var(--dusty-pink-light); padding:6px 12px; border-radius:14px; border:2px solid var(--mauve);">
      ${getFormSvg("tablet", 30)}
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#5E4260" stroke-width="3" stroke-linecap="round" aria-hidden="true"><line x1="4" y1="12" x2="20" y2="12"/><polyline points="14 6 20 12 14 18"/></svg>
      ${mealSvg(34)}
    </div>`;
  }

  function calendarBadgeHtml(med, lang) {
    if (med.ongoing || med.days_remaining === null || med.days_remaining === undefined || med.days_remaining > 3) {
      return "";
    }
    const label =
      med.days_remaining <= 1
        ? getLabel(lang, "last_day_short")
        : getLabel(lang, "days_left_short", { n: med.days_remaining });
    const bg = med.days_remaining <= 1 ? "#F6D8D0" : "#F9E9DF";
    const border = med.days_remaining <= 1 ? "#B56054" : "#B07860";
    return `<span class="p-days-badge" style="background:${bg}; border-color:${border};">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="${border}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <rect x="3" y="4" width="18" height="18" rx="2" ry="2"/>
        <line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/>
        <line x1="3" y1="10" x2="21" y2="10"/>
      </svg>
      <span>${escapeHtml(label)}</span>
    </span>`;
  }

  function renderFoodChip(med, lang) {
    const f = (med.food || "").toLowerCase();
    const diagram = getFoodDiagramSvg(f);
    let labelKey = "no_food_rule";
    if (f === "before") labelKey = "before_food";
    else if (f === "after") labelKey = "after_food";
    else if (f === "with") labelKey = "with_food";
    if (!diagram && f !== "none") return "";
    return `<span class="p-food-chip">${diagram}<span>${escapeHtml(getLabel(lang, labelKey))}</span></span>`;
  }

  function renderQuantityVisual(med, qty) {
    const form = (med.form || "tablet").toLowerCase();
    const num = Number(qty);
    const numeral = formatQuantityNumeral(num);
    if (form === "tablet" || form === "capsule") {
      const whole = Math.floor(num);
      const hasHalf = Math.abs(num - whole - 0.5) < 0.05;
      let icons = "";
      if (whole <= 3) {
        for (let i = 0; i < whole; i += 1) icons += getFormSvg(form, 24);
        if (hasHalf) icons += getHalfPillSvg(24);
      }
      return `<div class="p-qty-visual">${icons}<span class="p-qty-numeral">${numeral}</span></div>`;
    }
    return `<div class="p-qty-visual"><span class="p-qty-numeral">${numeral}</span></div>`;
  }

  function getCurrentSlot() {
    let nowMin = new Date().getHours() * 60 + new Date().getMinutes();
    if (simtimeParam && /^\d{1,2}:\d{2}$/.test(simtimeParam)) {
      const [hh, mm] = simtimeParam.split(":").map((v) => parseInt(v, 10));
      nowMin = hh * 60 + mm;
    }
    if (nowMin < 12 * 60) return "morning";
    if (nowMin < 17 * 60) return "afternoon";
    return "night";
  }

  function buildMedTile(med, slot) {
    const lang = activeLang();
    const key = `${med.id}:${slot}`;
    const isTaken = state.takenKeys.has(key);

    const tile = document.createElement("div");
    tile.className = `p-med-tile${isTaken ? " is-taken" : ""}`;

    const thumbHtml = med.tablet_photo_url
      ? `<img src="${escapeHtml(med.tablet_photo_url)}" alt="" />`
      : getFormSvg(med.form, 46);

    const tickLabel = isTaken ? getLabel(lang, "taken") : getLabel(lang, "take_dose");

    tile.innerHTML = `
      <div class="p-med-left">
        <div class="p-med-thumb-box">${thumbHtml}</div>
        <div class="p-med-info-col">
          <div class="p-med-name">${escapeHtml(med.name || "")}</div>
          <div class="p-med-sub-row">
            ${renderQuantityVisual(med, med[slot])}
            ${renderFoodChip(med, lang)}
            ${calendarBadgeHtml(med, lang)}
          </div>
        </div>
      </div>
      <button type="button" class="p-tick-btn">
        ${tickSvg()}
        <span>${escapeHtml(tickLabel)}</span>
      </button>
    `;

    tile.addEventListener("click", (ev) => {
      if (ev.target.closest(".p-tick-btn")) return;
      ensureAudioContext();
      const l = activeLang();
      speakText(buildMedicineInstructionText(l, slot, med), l, handleMissingVoice, {
        ttsKey: `slot_${slot}`,
      });
    });

    tile.querySelector(".p-tick-btn").addEventListener("click", async (ev) => {
      ev.stopPropagation();
      ensureAudioContext();
      const l = activeLang();
      const action = state.takenKeys.has(key) ? "undo" : "take";
      try {
        await apiRequest("/api/patient/intake", {
          method: "POST",
          body: {
            prescription_id: med.prescription_id,
            medicine_id: med.id,
            slot,
            log_date: state.today,
            action,
          },
        });
        if (action === "take") {
          state.takenKeys.add(key);
          playSuccessTone();
          speakKey("well_done", l, handleMissingVoice);
        } else {
          state.takenKeys.delete(key);
          speakKey("dose_undone", l, handleMissingVoice);
        }
        await fetchState(false);
      } catch (_err) {
        playThemedChime(state.currentTheme, 1);
        speakKey("error_generic", l, handleMissingVoice);
      }
    });

    return tile;
  }

  function renderSchedule() {
    const lang = activeLang();
    analysingBanner.classList.toggle("hidden", state.unclearCount <= 0);
    slotsGrid.innerHTML = "";
    if (!state.activeMedicines || state.activeMedicines.length === 0) {
      return;
    }

    const currentSlot = getCurrentSlot();
    ["morning", "afternoon", "night"].forEach((slot) => {
      const slotStatus = state.slotFoodStatus[slot] || "upcoming";
      // After-food and with-food tablets appear only after Yes for an active/passed food-check slot
      const meds = state.activeMedicines.filter((m) => {
        if (m[slot] === null || m[slot] === undefined || Number(m[slot]) <= 0) return false;
        const f = (m.food || "").toLowerCase();
        if (f === "before") return true;
        if (slotStatus === "yes" || slotStatus === "upcoming" || slotStatus === "completed") return true;
        return false;
      });
      if (meds.length === 0) return;

      const card = document.createElement("section");
      card.className = `p-slot-card p-slot-${slot}${slot === currentSlot ? " is-current-slot" : ""}`;

      const header = document.createElement("div");
      header.className = "p-slot-header";
      header.innerHTML = `
        <div class="p-slot-title-wrap">
          <div class="p-slot-icon-badge">${getSlotIconSvg(slot, 38)}</div>
          <span class="p-slot-label">${escapeHtml(getLabel(lang, slot))}</span>
        </div>
        <button type="button" class="p-speak-btn">${speakerSvg()}</button>
      `;
      header.querySelector(".p-speak-btn").addEventListener("click", () => {
        ensureAudioContext();
        const l = activeLang();
        const txt = buildSlotInstructionText(l, slot, meds);
        if (txt) speakText(txt, l, handleMissingVoice, { ttsKey: `slot_${slot}` });
      });
      card.appendChild(header);

      meds.forEach((m) => card.appendChild(buildMedTile(m, slot)));
      slotsGrid.appendChild(card);
    });
  }

  function phoneIconSvg() {
    return `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>
    </svg>`;
  }

  function doctorSvg(size, color) {
    return `<svg width="${size || 30}" height="${size || 30}" viewBox="0 0 24 24" fill="none" stroke="${color || "currentColor"}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M4.8 2.3A.3.3 0 1 0 5 2H4a2 2 0 0 0-2 2v5a6 6 0 0 0 6 6v0a6 6 0 0 0 6-6V4a2 2 0 0 0-2-2h-1a.2.2 0 1 0 .3.3"/>
      <path d="M8 15v1a6 6 0 0 0 6 6v0a6 6 0 0 0 6-6v-4"/>
      <circle cx="20" cy="10" r="2"/>
    </svg>`;
  }

  function pharmacySvg(size, color) {
    return `<svg width="${size || 30}" height="${size || 30}" viewBox="0 0 24 24" fill="none" stroke="${color || "currentColor"}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>
      <path d="M12 11v6M9 14h6"/>
    </svg>`;
  }

  function renderCallButtons(targetEl, doctorPhone, pharmacyPhone) {
    const lang = activeLang();
    targetEl.innerHTML = "";
    if (doctorPhone) {
      const a = document.createElement("a");
      a.href = `tel:${doctorPhone}`;
      a.className = "p-call-btn";
      a.innerHTML = `${doctorSvg(24)}${phoneIconSvg()}<span>${escapeHtml(getLabel(lang, "call_doctor"))}</span>`;
      targetEl.appendChild(a);
    }
    if (pharmacyPhone) {
      const a = document.createElement("a");
      a.href = `tel:${pharmacyPhone}`;
      a.className = "p-call-btn p-call-btn-pharmacy";
      a.innerHTML = `${pharmacySvg(24)}${phoneIconSvg()}<span>${escapeHtml(getLabel(lang, "call_pharmacy"))}</span>`;
      targetEl.appendChild(a);
    }
  }

  // ---------------------------
  // Meal Check Flow Overlay
  // ---------------------------
  function clearFoodTimers() {
    if (foodCountdownTimer) {
      clearInterval(foodCountdownTimer);
      foodCountdownTimer = null;
    }
    if (mealReaskTimer) {
      clearInterval(mealReaskTimer);
      mealReaskTimer = null;
    }
  }

  async function submitFoodAnswer(slot, answer) {
    ensureAudioContext();
    try {
      await apiRequest("/api/patient/food-check", {
        method: "POST",
        body: { slot, answer, fast: fastParam },
      });
      await fetchState(false);
    } catch (_e) {
      speakKey("error_generic", activeLang(), handleMissingVoice);
    }
  }

  function renderFoodCheckOverlay(fc, announce) {
    clearFoodTimers();
    if (!fc) {
      foodOverlay.classList.add("hidden");
      state.lastFoodPhaseKey = null;
      return;
    }

    const lang = activeLang();
    const slot = fc.slot;
    const phase = fc.phase;
    foodOverlayCard.setAttribute("data-theme", slot);
    foodSlotIcon.innerHTML = getSlotIconSvg(slot, 38);
    foodVisualBody.innerHTML = "";
    foodActionsRow.innerHTML = "";

    let speechKeyToPlay = null;
    let customSpeechText = null;

    if (phase === "before_food") {
      foodHeadline.textContent = getLabel(lang, "take_before_food_headline");
      const cueWrap = document.createElement("div");
      cueWrap.innerHTML = beforeFoodCueSvg();
      foodVisualBody.appendChild(cueWrap);
      (fc.medicines || []).forEach((m) => foodVisualBody.appendChild(buildMedTile(m, slot)));
      speechKeyToPlay = "take_before_food";
    } else if (phase === "meal_question") {
      foodHeadline.textContent = getLabel(lang, "food_question_headline");
      foodVisualBody.innerHTML = `<div style="display:flex; flex-direction:column; align-items:center; gap:6px;">${mealSvg(64)}</div>`;

      const yesBtn = document.createElement("button");
      yesBtn.type = "button";
      yesBtn.className = "p-tick-btn";
      yesBtn.style.cssText = "flex:1; min-height:64px; flex-direction:row; gap:8px; background:var(--green); color:#143322; border-color:var(--green-dark); font-size:16px;";
      yesBtn.innerHTML = `${tickSvg()}<span>${escapeHtml(getLabel(lang, "yes_label"))}</span>`;
      yesBtn.addEventListener("click", () => submitFoodAnswer(slot, "yes"));

      const noBtn = document.createElement("button");
      noBtn.type = "button";
      noBtn.className = "p-tick-btn";
      noBtn.style.cssText = "flex:1; min-height:64px; flex-direction:row; gap:8px; background:var(--red); color:#ffffff; border-color:var(--red-dark); font-size:16px;";
      noBtn.innerHTML = `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.4" stroke-linecap="round" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg><span>${escapeHtml(getLabel(lang, "no_label"))}</span>`;
      noBtn.addEventListener("click", () => submitFoodAnswer(slot, "no"));

      foodActionsRow.appendChild(yesBtn);
      foodActionsRow.appendChild(noBtn);
      speechKeyToPlay = `food_question_${slot}`;

      // Repeat question every retry_seconds if unanswered
      const repeatMs = Math.max(15000, (fc.retry_seconds || 600) * 1000);
      mealReaskTimer = setInterval(() => {
        if (!foodOverlay.classList.contains("hidden") && state.foodCheck && state.foodCheck.phase === "meal_question") {
          playThemedChime(slot, 1);
          speakKey(`food_question_${slot}`, activeLang(), handleMissingVoice);
        }
      }, repeatMs);
    } else if (phase === "wait_eat") {
      foodHeadline.textContent = getLabel(lang, "eat_now_headline");
      let secsLeft = Math.max(1, Number(fc.seconds_until_next_ask || 15));
      const waitBox = document.createElement("div");
      waitBox.style.cssText = "display:flex; flex-direction:column; align-items:center; gap:8px;";
      waitBox.innerHTML = `
        ${mealSvg(64)}
        <div class="p-days-badge" style="font-size:15px;">
          <svg class="p-hourglass-anim" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#b45309" stroke-width="2.4"><path d="M5 22h14M5 2h14"/><path d="M17 22v-4l-5-6-5 6v4"/><path d="M7 2v4l5 6 5-6V2"/></svg>
          <span>${escapeHtml(getLabel(lang, "asking_again_soon"))}</span>
          <span id="food-countdown-num">(${secsLeft}s)</span>
        </div>`;
      foodVisualBody.appendChild(waitBox);
      speechKeyToPlay = "eat_now";

      foodCountdownTimer = setInterval(() => {
        secsLeft -= 1;
        const numEl = document.getElementById("food-countdown-num");
        if (numEl) numEl.textContent = `(${Math.max(0, secsLeft)}s)`;
        if (secsLeft <= 0) {
          clearFoodTimers();
          fetchState(false);
        }
      }, 1000);
    } else if (phase === "stopped_eat_only") {
      foodHeadline.textContent = getLabel(lang, "eat_now_headline");
      foodVisualBody.innerHTML = `<div style="display:flex; flex-direction:column; align-items:center; gap:8px;">${mealSvg(64)}</div>`;
      speechKeyToPlay = "eat_now";
    } else if (phase === "take_after_tablets") {
      foodHeadline.textContent = getLabel(lang, "take_tablets_now_headline");
      (fc.medicines || []).forEach((m) => foodVisualBody.appendChild(buildMedTile(m, slot)));
      speechKeyToPlay = "take_tablets_now";
      customSpeechText = `${getLabel(lang, "take_tablets_now_headline")}. ${buildSlotInstructionText(lang, slot, fc.medicines || [])}`;
    }

    foodSpeakBtn.onclick = () => {
      ensureAudioContext();
      const l = activeLang();
      if (customSpeechText) {
        speakText(customSpeechText, l, handleMissingVoice, { ttsKey: speechKeyToPlay });
      } else if (speechKeyToPlay) {
        speakKey(speechKeyToPlay, l, handleMissingVoice);
      }
    };

    foodOverlay.classList.remove("hidden");

    const phaseKey = `${slot}:${phase}:${fc.attempts || 0}`;
    if (announce && phaseKey !== state.lastFoodPhaseKey) {
      state.lastFoodPhaseKey = phaseKey;
      playThemedChime(slot, 1);
      if (customSpeechText) {
        speakText(customSpeechText, lang, handleMissingVoice, { ttsKey: speechKeyToPlay });
      } else if (speechKeyToPlay) {
        speakKey(speechKeyToPlay, lang, handleMissingVoice);
      }
    }
  }

  // ---------------------------
  // Course End Alerts Overlay
  // ---------------------------
  function buildBigUrgencyCalendar(tier, daysVal) {
    const cls =
      tier === "finished"
        ? "cal-alert-finished"
        : tier === "1day"
        ? "cal-alert-1day"
        : "cal-alert-3day";

    const crossSvg =
      tier === "finished"
        ? `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#C8606E" stroke-width="4" stroke-linecap="round" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>`
        : "";

    return `
      <div class="p-alert-cal-big ${cls}">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <rect x="3" y="4" width="18" height="18" rx="2" ry="2"/>
          <line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/>
          <line x1="3" y1="10" x2="21" y2="10"/>
        </svg>
        <div style="display:flex; align-items:center; gap:4px; line-height:1;">
          <span>${daysVal}</span>${crossSvg}
        </div>
      </div>`;
  }

  function courseHeadlineForAlert(lang, alertItem) {
    const tier = alertItem.tier;
    const fu = alertItem.follow_up || "none";
    if (tier === "finished") {
      if (fu === "doctor") return getLabel(lang, "finished_doctor_headline");
      if (fu === "pharmacy") return getLabel(lang, "finished_pharmacy_headline");
      return getLabel(lang, "finished_both_headline");
    }
    if (tier === "1day") {
      return getLabel(lang, "last_day_headline");
    }
    return getLabel(lang, "days_left_headline", { n: alertItem.days_remaining ?? 3 });
  }

  function renderCourseOverlayContent(alertItem) {
    const lang = activeLang();
    applyCurrentTimeTheme();
    courseAlertBadge.innerHTML = getSlotIconSvg(state.currentTheme, 36);
    if (courseHeadline) {
      courseHeadline.textContent = courseHeadlineForAlert(lang, alertItem);
    }

    courseAlertMeds.innerHTML = (alertItem.medicines || [])
      .map((m) => {
        const thumbHtml = m.tablet_photo_url
          ? `<img src="${escapeHtml(m.tablet_photo_url)}" alt="" />`
          : getFormSvg(m.form, 44);
        return `
          <div class="p-alert-med-row">
            <div style="display:flex; align-items:center; gap:10px; min-width:0; flex:1;">
              <div class="p-med-thumb-box">${thumbHtml}</div>
              <div class="p-med-name">${escapeHtml(m.name || "")}</div>
            </div>
            ${buildBigUrgencyCalendar(alertItem.tier, m.days_remaining ?? 0)}
          </div>`;
      })
      .join("");

    courseFollowUpVisual.innerHTML = "";
    const fu = alertItem.follow_up || "none";
    if (fu === "doctor" || fu === "both") {
      courseFollowUpVisual.innerHTML += `
        <div class="p-follow-up-chip" style="background:var(--green-soft); border:2px solid var(--green);">
          ${doctorSvg(34, "#4A7D60")}
          <span>${escapeHtml(getLabel(lang, "visit_doctor"))}</span>
        </div>`;
    }
    if (fu === "pharmacy" || fu === "both") {
      courseFollowUpVisual.innerHTML += `
        <div class="p-follow-up-chip" style="background:var(--dusty-pink-light); border:2px solid var(--mauve);">
          ${pharmacySvg(34, "#5E4260")}
          <span>${escapeHtml(getLabel(lang, "visit_pharmacy"))}</span>
        </div>`;
    }

    renderCallButtons(courseCallButtons, alertItem.doctor_phone, alertItem.pharmacy_phone);

    const ttsMeta = getCourseAlertTtsKey(alertItem);
    courseSpeakBtn.onclick = () => {
      ensureAudioContext();
      const l = activeLang();
      speakText(buildCourseAlertSpeech(l, alertItem), l, handleMissingVoice, {
        ttsKey: ttsMeta.key,
        n: ttsMeta.n,
      });
    };
  }

  function stopFinishedRepeat() {
    if (finishedRepeatTimer) {
      clearInterval(finishedRepeatTimer);
      finishedRepeatTimer = null;
    }
  }

  function checkCourseAlerts() {
    if (!state.courseAlerts || state.courseAlerts.length === 0) return;
    // If meal check overlay is currently active on screen, hold course alert until meal check closes or show after
    const alertItem = state.courseAlerts.find(
      (a) => !shownCourseKeys.has(`${a.prescription_id}:${a.tier}`)
    );
    if (!alertItem) return;

    const alertKey = `${alertItem.prescription_id}:${alertItem.tier}`;
    shownCourseKeys.add(alertKey);
    state.activeCourseAlert = alertItem;

    renderCourseOverlayContent(alertItem);
    courseOverlay.classList.remove("hidden");

    const lang = activeLang();
    const ttsMeta = getCourseAlertTtsKey(alertItem);
    const chimeCount = alertItem.tier === "finished" ? 3 : alertItem.tier === "1day" ? 2 : 1;
    playThemedChime(state.currentTheme, chimeCount);
    speakText(buildCourseAlertSpeech(lang, alertItem), lang, handleMissingVoice, {
      ttsKey: ttsMeta.key,
      n: ttsMeta.n,
    });

    stopFinishedRepeat();
    if (alertItem.tier === "finished") {
      finishedRepeatTimer = setInterval(() => {
        if (!courseOverlay.classList.contains("hidden") && state.activeCourseAlert) {
          const l = activeLang();
          const meta = getCourseAlertTtsKey(state.activeCourseAlert);
          playThemedChime(state.currentTheme, 3);
          speakText(buildCourseAlertSpeech(l, state.activeCourseAlert), l, handleMissingVoice, {
            ttsKey: meta.key,
            n: meta.n,
          });
        }
      }, 60000);
    }
  }

  courseDismissBtn.addEventListener("click", async () => {
    stopFinishedRepeat();
    const item = state.activeCourseAlert;
    state.activeCourseAlert = null;
    courseOverlay.classList.add("hidden");
    if (item) {
      try {
        await apiRequest(`/api/patient/alerts/${item.prescription_id}/dismiss`, {
          method: "POST",
          body: { tier: item.tier },
        });
      } catch (_e) {}
    }
    if (state.foodCheck) {
      renderFoodCheckOverlay(state.foodCheck, true);
    }
  });

  async function fetchState(fromPoll) {
    try {
      const qs = new URLSearchParams();
      if (simtimeParam) qs.set("simtime", simtimeParam);
      if (fastParam) qs.set("fast", "1");
      const queryStr = qs.toString() ? `?${qs.toString()}` : "";

      const data = await apiRequest(`/api/patient/state${queryStr}`);
      const prevPublishedId = state.latestPublishedId;

      state.patient = data.patient;
      state.today = data.today;
      state.unclearCount = data.unclear_count || 0;
      state.latestPublishedId = data.latest_published_id || null;
      state.activeMedicines = data.active_medicines || [];
      state.takenKeys = new Set(data.taken_keys || []);
      state.courseAlerts = data.course_alerts || [];
      state.foodCheck = data.food_check || null;
      state.slotFoodStatus = data.slot_food_status || {};
      state.callContacts = data.call_contacts || { doctor_phone: "", pharmacy_phone: "" };

      if (data.patient?.language) {
        state.lang = data.patient.language;
        localStorage.setItem("picrx_lang", state.lang);
      }

      applyLanguageToUi();

      if (fromPoll && state.latestPublishedId && state.latestPublishedId !== prevPublishedId) {
        const l = activeLang();
        playThemedChime(state.currentTheme, 1);
        speakKey("schedule_ready", l, handleMissingVoice);
      }

      checkCourseAlerts();

      // Show meal-check flow if no course alert overlay is covering the screen
      if (courseOverlay.classList.contains("hidden")) {
        renderFoodCheckOverlay(state.foodCheck, true);
      }

      state.initialized = true;
    } catch (err) {
      if (err.status === 401 || err.status === 403) {
        window.location.href = "/login";
      }
    }
  }

  applyLanguageToUi();
  fetchState(false);

  // Poll every 10 seconds for newly verified schedules & food checks
  setInterval(() => fetchState(true), 10000);
  window.addEventListener("focus", () => fetchState(true));
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") fetchState(true);
  });
})();
