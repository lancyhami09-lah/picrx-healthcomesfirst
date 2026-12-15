(function () {
  "use strict";

  const { getLabel, retranslatePage } = window.PicRxI18n;
  const { speakKey, ensureAudioContext, playChime, playSuccessTone } = window.PicRxSpeech;

  let currentLang = document.body.dataset.initialLang || localStorage.getItem("picrx_lang") || "en";
  if (!["en", "ta", "hi"].includes(currentLang)) currentLang = "en";

  (function applyScanTheme() {
    const params = new URLSearchParams(window.location.search);
    const preview = (params.get("theme") || "").toLowerCase();
    const hour = new Date().getHours();
    const theme =
      preview === "morning" || preview === "afternoon" || preview === "night"
        ? preview
        : hour >= 5 && hour < 12
        ? "morning"
        : hour >= 12 && hour < 17
        ? "afternoon"
        : "night";
    document.body.setAttribute("data-theme", theme);
  })();

  let step = "rx"; // 'rx' | 'tablets' | 'done'
  let prescriptionId = null;
  let stream = null;
  let liveCameraReady = false;
  let busy = false;

  const video = document.getElementById("camera-video");
  const canvas = document.getElementById("capture-canvas");
  const fallbackImg = document.getElementById("fallback-preview-img");
  const cameraCaptureInput = document.getElementById("camera-capture-input");
  const galleryFileInput = document.getElementById("gallery-file-input");
  const frameGuide = document.getElementById("scan-frame-guide");
  const errorBanner = document.getElementById("scan-error-banner");
  const errorLabel = document.getElementById("scan-error-label");

  const stepRxEl = document.getElementById("step-rx");
  const stepTabletsEl = document.getElementById("step-tablets");
  const stepDoneEl = document.getElementById("step-done");

  const thumbsStrip = document.getElementById("tablet-thumbs-strip");
  const shutterBtn = document.getElementById("shutter-btn");
  const pickGalleryBtn = document.getElementById("pick-gallery-btn");
  const finishBtn = document.getElementById("finish-tablets-btn");
  const voiceBtn = document.getElementById("scan-voice-btn");
  const backBtn = document.getElementById("scan-back-btn");
  const analysingOverlay = document.getElementById("scan-analysing-overlay");
  const analysingVisual = document.getElementById("scan-analysing-visual");
  const retryVisual = document.getElementById("scan-retry-visual");
  const analysingHeadline = document.getElementById("scan-analysing-headline");
  const retryBtn = document.getElementById("scan-retry-btn");

  let retryAutoTimer = null;
  let lastUploadStatus = null;

  function applyFlagSelection() {
    document.querySelectorAll(".scan-topbar .flag-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.lang === currentLang);
    });
    retranslatePage(currentLang);
  }

  document.querySelectorAll(".scan-topbar .flag-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      currentLang = btn.dataset.lang;
      localStorage.setItem("picrx_lang", currentLang);
      applyFlagSelection();
      ensureAudioContext();
      speakKey("voice_confirmed", currentLang);
      try {
        await fetch("/api/patient/language", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ language: currentLang }),
        });
      } catch (_e) {}
    });
  });

  voiceBtn.addEventListener("click", () => {
    ensureAudioContext();
    speakKey(step === "rx" ? "scan_rx_guide" : "scan_tablet_guide", currentLang);
  });

  function showCameraError(labelKey, speechKey) {
    if (errorLabel) {
      errorLabel.setAttribute("data-i18n", labelKey);
      errorLabel.textContent = getLabel(currentLang, labelKey);
    }
    errorBanner.classList.remove("hidden");
    playChime();
    speakKey(speechKey, currentLang);
  }

  function clearError() {
    errorBanner.classList.add("hidden");
  }

  function stopCamera() {
    liveCameraReady = false;
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      stream = null;
    }
    if (video) {
      video.srcObject = null;
    }
  }

  async function startCamera() {
    if (!window.isSecureContext || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      video.classList.add("hidden");
      liveCameraReady = false;
      showCameraError("err_no_camera", "camera_not_available");
      return;
    }

    video.setAttribute("playsinline", "");
    video.setAttribute("muted", "");
    video.setAttribute("autoplay", "");
    video.muted = true;

    try {
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: { ideal: "environment" },
            width: { ideal: 1920 },
            height: { ideal: 1080 },
          },
          audio: false,
        });
      } catch (firstErr) {
        if (firstErr && (firstErr.name === "NotAllowedError" || firstErr.name === "PermissionDeniedError")) {
          throw firstErr;
        }
        stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      }

      video.srcObject = stream;
      await video.play();
      video.classList.remove("hidden");
      fallbackImg.classList.add("hidden");
      liveCameraReady = true;
      clearError();
      speakKey("scan_rx_guide", currentLang);
    } catch (err) {
      video.classList.add("hidden");
      liveCameraReady = false;
      const blocked = err && (err.name === "NotAllowedError" || err.name === "PermissionDeniedError");
      showCameraError(
        blocked ? "err_camera_blocked" : "err_no_camera",
        blocked ? "camera_blocked" : "camera_not_available"
      );
    }
  }

  function enhanceCanvasGrayscaleContrast(source, width, height, applyOcrEnhance) {
    const maxDim = 1600;
    const scale = Math.min(1, maxDim / Math.max(width, height));
    const w = Math.max(1, Math.round(width * scale));
    const h = Math.max(1, Math.round(height * scale));
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(source, 0, 0, w, h);

    if (applyOcrEnhance) {
      const imgData = ctx.getImageData(0, 0, w, h);
      const data = imgData.data;
      const contrast = 1.25;
      const intercept = 128 * (1 - contrast);
      for (let i = 0; i < data.length; i += 4) {
        const gray = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
        const adj = Math.max(0, Math.min(255, gray * contrast + intercept));
        data[i] = adj;
        data[i + 1] = adj;
        data[i + 2] = adj;
      }
      ctx.putImageData(imgData, 0, 0);
    }

    return new Promise((resolve) => {
      canvas.toBlob((blob) => resolve(blob), "image/jpeg", 0.9);
    });
  }

  function resetAnalysingOverlayToAnalysing() {
    if (retryAutoTimer) {
      clearTimeout(retryAutoTimer);
      retryAutoTimer = null;
    }
    analysingVisual.classList.remove("hidden");
    retryVisual.classList.add("hidden");
    retryBtn.classList.add("hidden");
    analysingHeadline.setAttribute("data-i18n", "analysing_label");
    analysingHeadline.textContent = getLabel(currentLang, "analysing_label");
  }

  function resetToRxStepAndReopenCamera(keepBanner) {
    if (retryAutoTimer) {
      clearTimeout(retryAutoTimer);
      retryAutoTimer = null;
    }
    analysingOverlay.classList.add("hidden");
    step = "rx";
    prescriptionId = null;
    lastUploadStatus = null;
    stepRxEl.classList.add("active");
    stepRxEl.classList.remove("done");
    stepTabletsEl.classList.remove("active", "done");
    stepDoneEl.classList.remove("done");
    frameGuide.classList.remove("tablet-mode");
    finishBtn.classList.add("hidden");
    thumbsStrip.innerHTML = "";
    thumbsStrip.classList.add("hidden");
    if (keepBanner) {
      if (errorLabel) {
        errorLabel.setAttribute("data-i18n", "scan_again_label");
        errorLabel.textContent = getLabel(currentLang, "scan_again_label");
      }
      errorBanner.classList.remove("hidden");
    }
    startCamera();
  }

  retryBtn.addEventListener("click", () => {
    ensureAudioContext();
    resetToRxStepAndReopenCamera(false);
  });

  async function processImageBlob(blob, previewDataUrl) {
    if (!blob || busy) return;
    busy = true;
    clearError();

    try {
      const fd = new FormData();
      if (step === "rx") {
        resetAnalysingOverlayToAnalysing();
        analysingOverlay.classList.remove("hidden");
        speakKey("analysing_rx", currentLang);

        fd.append("image", blob, "prescription.jpg");
        const resp = await fetch("/api/patient/prescriptions/upload", {
          method: "POST",
          body: fd,
        });
        const data = await resp.json();
        if (!resp.ok) throw new Error(data.error || "Upload failed");

        prescriptionId = data.prescription_id;
        lastUploadStatus = data.status || "unclear";

        if (lastUploadStatus !== "published") {
          // Safeguard: unclear/incomplete prescription must NEVER be published -> scan again clearly
          analysingVisual.classList.add("hidden");
          retryVisual.classList.remove("hidden");
          retryBtn.classList.remove("hidden");
          analysingHeadline.setAttribute("data-i18n", "scan_again_label");
          analysingHeadline.textContent = getLabel(currentLang, "scan_again_label");
          stopCamera();
          playChime();
          speakKey("scan_again", currentLang);
          retryAutoTimer = setTimeout(() => {
            resetToRxStepAndReopenCamera(true);
          }, 2600);
          return;
        }

        analysingOverlay.classList.add("hidden");
        step = "tablets";
        stepRxEl.classList.remove("active");
        stepRxEl.classList.add("done");
        stepTabletsEl.classList.add("active");
        frameGuide.classList.add("tablet-mode");
        finishBtn.classList.remove("hidden");
        thumbsStrip.classList.remove("hidden");

        playSuccessTone();
        speakKey("scan_tablet_guide", currentLang);
      } else if (step === "tablets" && prescriptionId) {
        fd.append("image", blob, "tablet.jpg");
        const resp = await fetch(`/api/patient/prescriptions/${prescriptionId}/tablet-photo`, {
          method: "POST",
          body: fd,
        });
        const data = await resp.json();
        if (!resp.ok) throw new Error(data.error || "Tablet upload failed");

        const img = document.createElement("img");
        img.className = "scan-thumb";
        img.src = previewDataUrl || `/uploads/${data.tablet_photo.image_path}`;
        img.alt = "";
        thumbsStrip.appendChild(img);

        playSuccessTone();
        speakKey("tablet_saved", currentLang);
      }
    } catch (_err) {
      analysingOverlay.classList.add("hidden");
      showCameraError("err_no_camera", "error_generic");
    } finally {
      busy = false;
    }
  }

  function handleSelectedFile(inputEl) {
    const file = inputEl.files && inputEl.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = function (ev) {
      const img = new Image();
      img.onload = async function () {
        if (!liveCameraReady) {
          fallbackImg.src = ev.target.result;
          fallbackImg.classList.remove("hidden");
        }
        const blob = await enhanceCanvasGrayscaleContrast(
          img,
          img.naturalWidth,
          img.naturalHeight,
          step === "rx"
        );
        await processImageBlob(blob, ev.target.result);
      };
      img.src = ev.target.result;
    };
    reader.readAsDataURL(file);
    inputEl.value = "";
  }

  // Main shutter button: captures live frame if camera open, or opens native camera capture input directly
  shutterBtn.addEventListener("click", async () => {
    ensureAudioContext();
    if (!liveCameraReady || video.videoWidth === 0) {
      cameraCaptureInput.click();
      return;
    }
    const blob = await enhanceCanvasGrayscaleContrast(
      video,
      video.videoWidth,
      video.videoHeight,
      step === "rx"
    );
    const previewUrl = canvas.toDataURL("image/jpeg", 0.7);
    await processImageBlob(blob, previewUrl);
  });

  // Minor secondary gallery option
  pickGalleryBtn.addEventListener("click", () => {
    ensureAudioContext();
    galleryFileInput.click();
  });

  cameraCaptureInput.addEventListener("change", () => handleSelectedFile(cameraCaptureInput));
  galleryFileInput.addEventListener("change", () => handleSelectedFile(galleryFileInput));

  finishBtn.addEventListener("click", () => {
    ensureAudioContext();
    step = "done";
    stopCamera();
    stepTabletsEl.classList.remove("active");
    stepTabletsEl.classList.add("done");
    stepDoneEl.classList.add("done");
    resetAnalysingOverlayToAnalysing();
    analysingOverlay.classList.remove("hidden");
    playChime();
    speakKey("analysing_rx", currentLang);

    setTimeout(() => {
      if (lastUploadStatus === "published") {
        playSuccessTone();
        speakKey("schedule_ready", currentLang);
        setTimeout(() => {
          window.location.href = "/patient";
        }, 1200);
      } else {
        analysingVisual.classList.add("hidden");
        retryVisual.classList.remove("hidden");
        retryBtn.classList.remove("hidden");
        analysingHeadline.setAttribute("data-i18n", "scan_again_label");
        analysingHeadline.textContent = getLabel(currentLang, "scan_again_label");
        playChime();
        speakKey("scan_again", currentLang);
      }
    }, 1400);
  });

  backBtn.addEventListener("click", stopCamera);
  window.addEventListener("pagehide", stopCamera);
  window.addEventListener("beforeunload", stopCamera);

  applyFlagSelection();
  startCamera();
})();
