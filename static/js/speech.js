(function (global) {
  "use strict";

  const PRIMARY_CODES = {
    en: "en-IN",
    ta: "ta-IN",
    hi: "hi-IN",
  };

  const DEBUG_VOICE = new URLSearchParams(window.location.search).get("debugvoice") === "1";

  let audioCtx = null;
  let voices = [];
  let voicesLoadedOnce = false;
  let missingVoiceCb = null;
  let currentTtsAudio = null;

  function ensureAudioContext() {
    if (!audioCtx) {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (Ctx) audioCtx = new Ctx();
    }
    if (audioCtx && audioCtx.state === "suspended") {
      audioCtx.resume().catch(() => {});
    }
    return audioCtx;
  }

  function _playChimeOnce(theme, startOffset) {
    const ctx = ensureAudioContext();
    if (!ctx) return;
    const base = ctx.currentTime + (startOffset || 0);
    let notes = [523.25, 659.25, 783.99];
    let peak = 0.22;
    let wave = "sine";

    if (theme === "morning") {
      notes = [587.33, 739.99, 880.0, 1046.5];
      peak = 0.24;
      wave = "triangle";
    } else if (theme === "night") {
      notes = [329.63, 392.0, 440.0];
      peak = 0.14;
      wave = "sine";
    }

    notes.forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = wave;
      const t0 = base + idx * 0.14;
      osc.frequency.setValueAtTime(freq, t0);
      gain.gain.setValueAtTime(0.0001, t0);
      gain.gain.exponentialRampToValueAtTime(peak, t0 + 0.03);
      gain.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.42);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(t0);
      osc.stop(t0 + 0.44);
    });
  }

  function playThemedChime(theme, repeatCount) {
    const count = Math.max(1, Math.min(3, Number(repeatCount) || 1));
    for (let i = 0; i < count; i += 1) {
      _playChimeOnce(theme || "afternoon", i * 0.72);
    }
  }

  function playChime() {
    playThemedChime("afternoon", 1);
  }

  function playSuccessTone() {
    const ctx = ensureAudioContext();
    if (!ctx) return;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "triangle";
    osc.frequency.setValueAtTime(660, now);
    osc.frequency.exponentialRampToValueAtTime(880, now + 0.12);
    gain.gain.setValueAtTime(0.16, now);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.2);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.22);
  }

  function stopCurrentSpeech() {
    if ("speechSynthesis" in window) {
      try {
        window.speechSynthesis.cancel();
      } catch (_e) {}
    }
    if (currentTtsAudio) {
      try {
        currentTtsAudio.pause();
        currentTtsAudio.currentTime = 0;
      } catch (_e) {}
      currentTtsAudio = null;
    }
  }

  function refreshVoices() {
    if (!("speechSynthesis" in window)) return;
    const list = window.speechSynthesis.getVoices() || [];
    if (list.length > 0) {
      voices = list;
      voicesLoadedOnce = true;
      if (DEBUG_VOICE) {
        console.log(
          "[PicRx Voice] Available voices:",
          voices.map((v) => `${v.name} (${v.lang})`)
        );
      }
      if (missingVoiceCb) missingVoiceCb();
    }
  }

  if ("speechSynthesis" in window) {
    refreshVoices();
    window.speechSynthesis.onvoiceschanged = refreshVoices;
    // Retry a few times at startup because some browsers populate getVoices() asynchronously
    [150, 400, 900, 1800].forEach((ms) => setTimeout(refreshVoices, ms));
  }

  function findVoice(lang) {
    if (voices.length === 0 && "speechSynthesis" in window) {
      voices = window.speechSynthesis.getVoices() || [];
    }
    if (voices.length === 0) return null;

    if (lang === "en") {
      return (
        voices.find((v) => v.lang.toLowerCase() === "en-in") ||
        voices.find((v) => v.lang.toLowerCase() === "en-us") ||
        voices.find((v) => v.lang.toLowerCase() === "en-gb") ||
        voices.find((v) => v.lang.toLowerCase().startsWith("en")) ||
        null
      );
    }

    const primary = (PRIMARY_CODES[lang] || "en-IN").toLowerCase();
    const prefix = primary.split("-")[0];
    return (
      voices.find((v) => v.lang.toLowerCase() === primary) ||
      voices.find((v) => v.lang.toLowerCase().startsWith(prefix)) ||
      null
    );
  }

  function hasVoiceForLang(lang) {
    if (!("speechSynthesis" in window)) return false;
    if (!voicesLoadedOnce && voices.length === 0) return true;
    return Boolean(findVoice(lang));
  }

  function playServerTtsFallback(lang, ttsKey, nParam, onMissing) {
    if (!ttsKey) {
      playChime();
      if (onMissing) onMissing(true);
      return;
    }

    const qs = new URLSearchParams({ lang: lang || "en", key: ttsKey });
    if (nParam !== undefined && nParam !== null && nParam !== "") {
      qs.set("n", String(nParam));
    }
    const url = `/api/tts?${qs.toString()}`;
    if (DEBUG_VOICE) {
      console.log("[PicRx Voice] Using server gTTS fallback:", url);
    }

    try {
      const audio = new Audio(url);
      currentTtsAudio = audio;
      audio.oncanplaythrough = () => {
        if (onMissing) onMissing(false);
      };
      audio.onerror = () => {
        playChime();
        if (onMissing) onMissing(true);
      };
      const playPromise = audio.play();
      if (playPromise && typeof playPromise.catch === "function") {
        playPromise.catch(() => {
          playChime();
          if (onMissing) onMissing(true);
        });
      }
    } catch (_e) {
      playChime();
      if (onMissing) onMissing(true);
    }
  }

  /**
   * Speak raw text (or server-side dictionary ttsKey fallback when browser voice is missing).
   */
  function speakText(text, lang, onMissing, options) {
    const opts = options || {};
    const targetLang = lang || localStorage.getItem("picrx_lang") || "en";
    const code = PRIMARY_CODES[targetLang] || "en-IN";
    const allowServerTts = opts.allowServerTts !== false && Boolean(document.body.dataset.patientId);

    stopCurrentSpeech();

    if (!("speechSynthesis" in window)) {
      if (allowServerTts && opts.ttsKey) {
        playServerTtsFallback(targetLang, opts.ttsKey, opts.n, onMissing);
      } else {
        playChime();
        if (onMissing) onMissing(true);
      }
      return;
    }

    const voice = findVoice(targetLang);
    if (DEBUG_VOICE) {
      console.log(
        `[PicRx Voice] lang=${targetLang} (${code}) -> chosen:`,
        voice ? `${voice.name} (${voice.lang})` : "NONE (using fallback)"
      );
    }

    // If voices finished loading and no voice matches this language, use gTTS fallback (or chime)
    if (voices.length > 0 && !voice) {
      if (allowServerTts && opts.ttsKey) {
        playServerTtsFallback(targetLang, opts.ttsKey, opts.n, onMissing);
      } else {
        playChime();
        if (onMissing) onMissing(true);
      }
      return;
    }

    if (!text) return;

    try {
      if (onMissing) onMissing(false);
      const utt = new SpeechSynthesisUtterance(text);
      utt.lang = code;
      if (voice) utt.voice = voice;
      utt.rate = 0.9;
      utt.onerror = () => {
        if (allowServerTts && opts.ttsKey) {
          playServerTtsFallback(targetLang, opts.ttsKey, opts.n, onMissing);
        } else {
          playChime();
          if (onMissing) onMissing(true);
        }
      };
      window.speechSynthesis.speak(utt);
    } catch (_e) {
      if (allowServerTts && opts.ttsKey) {
        playServerTtsFallback(targetLang, opts.ttsKey, opts.n, onMissing);
      } else {
        playChime();
        if (onMissing) onMissing(true);
      }
    }
  }

  function speakKey(key, lang, onMissing, params) {
    const targetLang = lang || localStorage.getItem("picrx_lang") || "en";
    const dict = global.PicRxI18n.getDict(targetLang);
    let text = dict[key] || global.PicRxI18n.getDict("en")[key] || "";
    const nVal = params && params.n !== undefined ? params.n : undefined;
    if (nVal !== undefined) {
      text = text.replace(/\{n\}/g, String(nVal));
    }
    speakText(text, targetLang, onMissing, { ttsKey: key, n: nVal });
  }

  function onVoicesReady(cb) {
    missingVoiceCb = cb;
  }

  global.PicRxSpeech = {
    ensureAudioContext,
    playChime,
    playThemedChime,
    playSuccessTone,
    hasVoiceForLang,
    speakText,
    speakKey,
    onVoicesReady,
    findVoice,
  };
})(window);
