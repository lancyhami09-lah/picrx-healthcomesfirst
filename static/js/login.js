(function () {
  "use strict";

  const { apiRequest } = window.PicRx;
  const { retranslatePage } = window.PicRxI18n;
  const { speakKey, ensureAudioContext, playChime } = window.PicRxSpeech;

  let currentLang = localStorage.getItem("picrx_lang") || "en";
  if (!["en", "ta", "hi"].includes(currentLang)) currentLang = "en";

  let mode = "login"; // 'login' | 'register'
  let activeField = "phone"; // 'phone' | 'pin'
  let phoneDigits = "";
  let pinDigits = "";

  const choosePatientBtn = document.getElementById("choose-patient-btn");
  const chooseHospitalBtn = document.getElementById("choose-hospital-btn");
  const patientPanel = document.getElementById("patient-login-panel");
  const hospitalPanel = document.getElementById("hospital-login-panel");

  const phoneBox = document.getElementById("phone-box");
  const pinBox = document.getElementById("pin-box");
  const phoneDisplay = document.getElementById("phone-display");
  const pinDisplay = document.getElementById("pin-display");
  const errorBanner = document.getElementById("patient-error-banner");

  const modeLoginBtn = document.getElementById("mode-login-btn");
  const modeRegisterBtn = document.getElementById("mode-register-btn");
  const loginSpeakBtn = document.getElementById("login-speak-btn");

  function setLang(lang, announce) {
    currentLang = lang;
    localStorage.setItem("picrx_lang", lang);
    document.querySelectorAll("#login-flags .flag-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.lang === lang);
    });
    retranslatePage(currentLang);
    if (announce) {
      ensureAudioContext();
      speakKey("voice_confirmed", currentLang);
    }
  }

  document.querySelectorAll("#login-flags .flag-btn").forEach((btn) => {
    btn.addEventListener("click", () => setLang(btn.dataset.lang, true));
  });
  setLang(currentLang, false);

  choosePatientBtn.addEventListener("click", () => {
    choosePatientBtn.classList.add("active");
    chooseHospitalBtn.classList.remove("active");
    patientPanel.classList.remove("hidden");
    hospitalPanel.classList.add("hidden");
    ensureAudioContext();
    speakKey("login_welcome", currentLang);
  });

  chooseHospitalBtn.addEventListener("click", () => {
    chooseHospitalBtn.classList.add("active");
    choosePatientBtn.classList.remove("active");
    hospitalPanel.classList.remove("hidden");
    patientPanel.classList.add("hidden");
  });

  function renderKeypadDisplays() {
    phoneDisplay.textContent = phoneDigits;
    pinDisplay.textContent = "\u2022".repeat(pinDigits.length);
    phoneBox.classList.toggle("active-field", activeField === "phone");
    pinBox.classList.toggle("active-field", activeField === "pin");
  }

  function showPatientError(speechKey) {
    errorBanner.classList.remove("hidden");
    patientPanel.classList.remove("shake");
    void patientPanel.offsetWidth;
    patientPanel.classList.add("shake");
    playChime();
    speakKey(speechKey || "login_error", currentLang);
  }

  function clearPatientError() {
    errorBanner.classList.add("hidden");
  }

  phoneBox.addEventListener("click", () => {
    activeField = "phone";
    renderKeypadDisplays();
    ensureAudioContext();
    speakKey("enter_phone", currentLang);
  });

  pinBox.addEventListener("click", () => {
    activeField = "pin";
    renderKeypadDisplays();
    ensureAudioContext();
    speakKey("enter_pin", currentLang);
  });

  modeLoginBtn.addEventListener("click", () => {
    mode = "login";
    modeLoginBtn.classList.add("active");
    modeRegisterBtn.classList.remove("active");
    clearPatientError();
    ensureAudioContext();
    speakKey("login_mode", currentLang);
  });

  modeRegisterBtn.addEventListener("click", () => {
    mode = "register";
    modeRegisterBtn.classList.add("active");
    modeLoginBtn.classList.remove("active");
    clearPatientError();
    ensureAudioContext();
    speakKey("register_mode", currentLang);
  });

  loginSpeakBtn.addEventListener("click", () => {
    ensureAudioContext();
    speakKey(activeField === "phone" ? "enter_phone" : "enter_pin", currentLang);
  });

  document.querySelectorAll("#patient-keypad [data-digit]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ensureAudioContext();
      clearPatientError();
      const d = btn.dataset.digit;
      if (activeField === "phone") {
        if (phoneDigits.length < 13) phoneDigits += d;
      } else {
        if (pinDigits.length < 4) pinDigits += d;
      }
      renderKeypadDisplays();
    });
  });

  document.getElementById("kp-back-btn").addEventListener("click", () => {
    ensureAudioContext();
    clearPatientError();
    if (activeField === "pin") {
      if (pinDigits.length > 0) {
        pinDigits = pinDigits.slice(0, -1);
      } else {
        activeField = "phone";
      }
    } else if (phoneDigits.length > 0) {
      phoneDigits = phoneDigits.slice(0, -1);
    }
    renderKeypadDisplays();
  });

  document.getElementById("kp-ok-btn").addEventListener("click", async () => {
    ensureAudioContext();
    clearPatientError();

    if (phoneDigits.length < 6) {
      activeField = "phone";
      renderKeypadDisplays();
      showPatientError("enter_phone");
      return;
    }

    if (activeField === "phone" && pinDigits.length < 4) {
      activeField = "pin";
      renderKeypadDisplays();
      speakKey("enter_pin", currentLang);
      return;
    }

    if (pinDigits.length !== 4) {
      activeField = "pin";
      renderKeypadDisplays();
      showPatientError("enter_pin");
      return;
    }

    const endpoint =
      mode === "register" ? "/api/auth/patient/register" : "/api/auth/patient/login";
    try {
      const res = await apiRequest(endpoint, {
        method: "POST",
        body: {
          phone: phoneDigits,
          pin: pinDigits,
          language: currentLang,
        },
      });
      window.location.href = res.redirect || "/patient";
    } catch (_err) {
      showPatientError(mode === "register" ? "register_error" : "login_error");
    }
  });

  // Staff English form
  const staffForm = document.getElementById("staff-login-form");
  const staffErrEl = document.getElementById("staff-login-error");
  staffForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    staffErrEl.classList.add("hidden");
    try {
      const res = await apiRequest("/api/auth/staff/login", {
        method: "POST",
        body: {
          username: document.getElementById("staff-username").value.trim(),
          password: document.getElementById("staff-password").value,
        },
      });
      window.location.href = res.redirect || "/staff";
    } catch (err) {
      staffErrEl.textContent = err.message;
      staffErrEl.classList.remove("hidden");
    }
  });

  renderKeypadDisplays();
})();
