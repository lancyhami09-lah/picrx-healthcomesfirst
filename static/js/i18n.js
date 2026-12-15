(function (global) {
  "use strict";

  const MESSAGES = {
    en: {
      voice_confirmed: "English selected.",
      login_welcome: "Welcome to PicRx. Enter your phone number using the keypad, then tap the green tick.",
      enter_phone: "Please enter your phone number.",
      enter_pin: "Now enter your 4 digit PIN, then tap the green tick.",
      register_mode: "New account mode. Enter your phone number and choose a 4 digit PIN.",
      login_mode: "Sign in mode. Enter your phone number and 4 digit PIN.",
      login_error: "Incorrect phone number or PIN. Please try again.",
      register_error: "Could not create account. Check your phone number and 4 digit PIN.",
      audio_enabled: "Voice and reminders are enabled.",
      scan_rx_guide: "Place the prescription inside the frame and tap the camera button.",
      scan_tablet_guide: "Prescription uploaded. Now take a photo of each tablet, or tap the green check mark to finish.",
      tablet_saved: "Tablet photo saved. Take a photo of the next tablet, or tap the green check mark to finish.",
      analysing_rx: "Analysing your prescription, please wait.",
      schedule_ready: "Your medicines are ready.",
      well_done: "Well done. Medicine recorded.",
      dose_undone: "Medicine tick removed.",
      course_ending: "One day left in your medicine course.",
      course_finished: "Your medicine course is finished.",
      days_left: "{n} days left for this medicine.",
      last_day: "Last day for this medicine.",
      finished_visit_doctor: "Medicine finished, please visit the doctor.",
      finished_visit_pharmacy: "Medicine finished, please visit the pharmacy.",
      visit_doctor_or_pharmacy: "Please visit the doctor or the pharmacy.",
      visit_doctor: "Please visit your doctor.",
      visit_pharmacy: "Please visit the pharmacy.",
      visit_both: "Please visit the doctor or the pharmacy.",
      error_generic: "Could not complete that action. Please try again.",
      slot_morning: "Time for your morning medicines.",
      slot_afternoon: "Time for your afternoon medicines.",
      slot_night: "Time for your night medicines.",
      food_question_morning: "Good morning. Did you eat your food?",
      food_question_afternoon: "Good afternoon. Did you eat your food?",
      food_question_night: "Good evening. Did you eat your food?",
      eat_now: "Please eat your food now.",
      asking_again_soon: "We will ask you again soon.",
      take_tablets_now: "Please take these tablets now.",
      take_before_food: "Take this tablet before your food.",
      camera_blocked: "Camera permission blocked. Please allow camera access or tap the camera button.",
      camera_not_available: "Live camera not available. Tap the camera button to take a photo.",
      scan_again: "Please scan the prescription again clearly.",
      slots: { morning: "Morning", afternoon: "Afternoon", night: "Night" },
      forms: {
        tablet: "tablet",
        capsule: "capsule",
        syrup: "syrup",
        drops: "drops",
        injection: "injection",
        ointment: "ointment",
        inhaler: "inhaler",
      },
      foods: { before: "before food", after: "after food", with: "with food", none: "" },
    },
    ta: {
      voice_confirmed: "தமிழ் தேர்ந்தெடுக்கப்பட்டது.",
      login_welcome: "பிக்-ஆர்-எக்ஸ் வரவேற்கிறது. உங்கள் தொலைபேசி எண்ணை உள்ளிட்டு பச்சை டிக் அழுத்தவும்.",
      enter_phone: "உங்கள் தொலைபேசி எண்ணை உள்ளிடவும்.",
      enter_pin: "இப்போது உங்கள் 4 இலக்க பின் எண்ணை உள்ளிட்டு பச்சை டிக் அழுத்தவும்.",
      register_mode: "புதிய கணக்கு. தொலைபேசி எண் மற்றும் 4 இலக்க பின் எண்ணை உள்ளிடவும்.",
      login_mode: "உள்நுழைவு. தொலைபேசி எண் மற்றும் 4 இலக்க பின் எண்ணை உள்ளிடவும்.",
      login_error: "தொலைபேசி எண் அல்லது பின் தவறானது. மீண்டும் முயற்சிக்கவும்.",
      register_error: "கணக்கை உருவாக்க முடியவில்லை. எண் மற்றும் 4 இலக்க பின் சரிபார்க்கவும்.",
      audio_enabled: "குரல் மற்றும் நினைவூட்டல் இயக்கப்பட்டது.",
      scan_rx_guide: "மருந்துச் சீட்டை கட்டத்திற்குள் வைத்து கேமரா பொத்தானை அழுத்தவும்.",
      scan_tablet_guide: "மருந்துச் சீட்டு அனுப்பப்பட்டது. இப்போது ஒவ்வொரு மாத்திரையையும் படம் எடுக்கவும் அல்லது பச்சை டிக் அழுத்தவும்.",
      tablet_saved: "மாத்திரை படம் சேமிக்கப்பட்டது. அடுத்த மாத்திரையை படம் எடுக்கவும் அல்லது பச்சை டிக் அழுத்தவும்.",
      analysing_rx: "உங்கள் மருந்துச் சீட்டை ஆய்வு செய்கிறோம், தயவுசெய்து காத்திருக்கவும்.",
      schedule_ready: "உங்கள் மருந்து அட்டவணை தயாராக உள்ளது.",
      well_done: "நன்று. மருந்து எடுத்துக்கொண்டதாக பதிவு செய்யப்பட்டது.",
      dose_undone: "மருந்து பதிவு நீக்கப்பட்டது.",
      course_ending: "உங்கள் மருந்து காலம் முடிய இன்னும் ஒரு நாள் உள்ளது.",
      course_finished: "உங்கள் மருந்து காலம் முடிந்துவிட்டது.",
      days_left: "இந்த மருந்துக்கு இன்னும் {n} நாட்கள் உள்ளன.",
      last_day: "இந்த மருந்துக்கு இன்று கடைசி நாள்.",
      finished_visit_doctor: "மருந்து முடிந்துவிட்டது, தயவுசெய்து மருத்துவரைச் சந்திக்கவும்.",
      finished_visit_pharmacy: "மருந்து முடிந்துவிட்டது, தயவுசெய்து மருந்தகத்திற்குச் செல்லவும்.",
      visit_doctor_or_pharmacy: "தயவுசெய்து மருத்துவரை அல்லது மருந்தகத்தைச் சந்திக்கவும்.",
      visit_doctor: "தயவுசெய்து மருத்துவரைச் சந்திக்கவும்.",
      visit_pharmacy: "தயவுசெய்து மருந்தகத்திற்குச் செல்லவும்.",
      visit_both: "தயவுசெய்து மருத்துவரை அல்லது மருந்தகத்தைச் சந்திக்கவும்.",
      error_generic: "செயல்பாடு தோல்வியடைந்தது. மீண்டும் முயற்சிக்கவும்.",
      slot_morning: "காலை மருந்து எடுத்துக்கொள்ளும் நேரம்.",
      slot_afternoon: "மதியம் மருந்து எடுத்துக்கொள்ளும் நேரம்.",
      slot_night: "இரவு மருந்து எடுத்துக்கொள்ளும் நேரம்.",
      food_question_morning: "காலை வணக்கம். சாப்பிட்டீர்களா?",
      food_question_afternoon: "மதிய வணக்கம். சாப்பிட்டீர்களா?",
      food_question_night: "மாலை வணக்கம். சாப்பிட்டீர்களா?",
      eat_now: "தயவுசெய்து இப்போது சாப்பிடுங்கள்.",
      asking_again_soon: "சிறிது நேரத்தில் மீண்டும் கேட்கிறோம்.",
      take_tablets_now: "இப்போது இந்த மாத்திரைகளை எடுத்துக்கொள்ளுங்கள்.",
      take_before_food: "சாப்பிடுவதற்கு முன் இந்த மாத்திரையை எடுத்துக்கொள்ளுங்கள்.",
      camera_blocked: "கேமரா அனுமதி மறுக்கப்பட்டது. கேமரா பொத்தானை அழுத்தவும்.",
      camera_not_available: "நேரடி கேமரா இல்லை. படம் எடுக்க கேமரா பொத்தானை அழுத்தவும்.",
      scan_again: "மருந்துச் சீட்டை மீண்டும் தெளிவாகப் படம் எடுக்கவும்.",
      slots: { morning: "காலை", afternoon: "மதியம்", night: "இரவு" },
      forms: {
        tablet: "மாத்திரை",
        capsule: "கேப்சூல்",
        syrup: "சிரப்",
        drops: "சொட்டு மருந்து",
        injection: "ஊசி",
        ointment: "களிம்பு",
        inhaler: "இன்ஹேலர்",
      },
      foods: { before: "சாப்பிடுவதற்கு முன்", after: "சாப்பிட்ட பிறகு", with: "உணவுடன்", none: "" },
    },
    hi: {
      voice_confirmed: "हिन्दी चुनी गई।",
      login_welcome: "पिक-आर-एक्स में आपका स्वागत है। अपना फोन नंबर डालें और हरा टिक दबाएं।",
      enter_phone: "कृपया अपना फोन नंबर डालें।",
      enter_pin: "अब अपना 4 अंकों का पिन डालें और हरा टिक दबाएं।",
      register_mode: "नया खाता। अपना फोन नंबर और 4 अंकों का पिन डालें।",
      login_mode: "लॉगिन। अपना फोन नंबर और 4 अंकों का पिन डालें।",
      login_error: "गलत फोन नंबर या पिन। कृपया फिर कोशिश करें।",
      register_error: "खाता नहीं बन सका। फोन नंबर और 4 अंकों का पिन जांचें।",
      audio_enabled: "आवाज और रिमाइंडर चालू हो गए हैं।",
      scan_rx_guide: "प्रिस्क्रिप्शन को फ्रेम के अंदर रखें और कैमरा बटन दबाएं।",
      scan_tablet_guide: "प्रिस्क्रिप्शन भेज दिया गया। अब हर गोली की फोटो लें या पूरा करने के लिए हरा टिक दबाएं।",
      tablet_saved: "गोली की फोटो सेव हो गई। अगली गोली की फोटो लें या हरा टिक दबाएं।",
      analysing_rx: "आपकी पर्ची की जांच हो रही है, कृपया प्रतीक्षा करें।",
      schedule_ready: "आपकी दवाइयों की सूची तैयार है।",
      well_done: "बहुत बढ़िया। दवाई दर्ज हो गई।",
      dose_undone: "दवाई का निशान हटा दिया गया।",
      course_ending: "आपका दवाई कोर्स समाप्त होने में एक दिन बाकी है।",
      course_finished: "आपका दवाई कोर्स पूरा हो गया है।",
      days_left: "इस दवाई के लिए {n} दिन बाकी हैं।",
      last_day: "इस दवाई का आज आखिरी दिन है।",
      finished_visit_doctor: "दवाई समाप्त हो गई है, कृपया डॉक्टर से मिलें।",
      finished_visit_pharmacy: "दवाई समाप्त हो गई है, कृपया फार्मेसी पर जाएं।",
      visit_doctor_or_pharmacy: "कृपया डॉक्टर या फार्मेसी पर जाएं।",
      visit_doctor: "कृपया अपने डॉक्टर से मिलें।",
      visit_pharmacy: "कृपया फार्मेसी पर जाएं।",
      visit_both: "कृपया डॉक्टर या फार्मेसी पर जाएं।",
      error_generic: "यह कार्य पूरा नहीं हो सका। कृपया फिर कोशिश करें।",
      slot_morning: "सुबह की दवाई लेने का समय हो गया है।",
      slot_afternoon: "दोपहर की दवाई लेने का समय हो गया है।",
      slot_night: "रात की दवाई लेने का समय हो गया है।",
      food_question_morning: "सुप्रभात। क्या आपने खाना खा लिया?",
      food_question_afternoon: "नमस्ते। क्या आपने दोपहर का खाना खा लिया?",
      food_question_night: "शुभ संध्या। क्या आपने रात का खाना खा लिया?",
      eat_now: "कृपया अभी खाना खा लीजिए।",
      asking_again_soon: "हम थोड़ी देर में फिर पूछेंगे।",
      take_tablets_now: "कृपया अभी ये दवाइयाँ ले लीजिए।",
      take_before_food: "खाना खाने से पहले यह दवाई लें।",
      camera_blocked: "कैमरा अनुमति बंद है। कृपया अनुमति दें या कैमरा बटन दबाएं।",
      camera_not_available: "लाइव कैमरा उपलब्ध नहीं है। फोटो लेने के लिए कैमरा बटन दबाएं।",
      scan_again: "कृपया पर्चे की स्पष्ट फोटो दोबारा लें।",
      slots: { morning: "सुबह", afternoon: "दोपहर", night: "रात" },
      forms: {
        tablet: "गोली",
        capsule: "कैप्सूल",
        syrup: "सिरप",
        drops: "बूंदें",
        injection: "इंजेक्शन",
        ointment: "मरहम",
        inhaler: "इनहेलर",
      },
      foods: { before: "खाने से पहले", after: "खाने के बाद", with: "खाने के साथ", none: "" },
    },
  };

  const LABELS = {
    en: {
      login_patient: "Patient",
      login_hospital: "Hospital",
      sign_in: "Sign in",
      new_account: "New account",
      phone_label: "Phone number",
      pin_label: "PIN",
      ok_btn: "OK",
      err_wrong_pin: "Wrong PIN — try again",
      err_no_camera: "Camera not available",
      err_camera_blocked: "Camera blocked — tap camera",
      scan_rx: "Scan prescription",
      step_rx: "Prescription",
      step_tablet: "Tablet photo",
      step_done: "Finish",
      add_another_tablet: "Add tablet",
      gallery_pick: "Gallery",
      analysing_label: "Analysing your prescription...",
      back: "Back",
      close: "Close",
      done: "Done",
      bell_tap: "Audio",
      bell_on: "Reminders on",
      logout: "Log out",
      morning: "Morning",
      afternoon: "Afternoon",
      night: "Night",
      before_food: "Before food",
      after_food: "After food",
      with_food: "With food",
      no_food_rule: "Anytime",
      take_dose: "Take",
      taken: "Taken",
      undo: "Undo",
      days_left_short: "{n} days left",
      last_day_short: "Last day",
      finished_short: "Finished",
      ongoing_short: "Ongoing",
      visit_doctor: "Visit doctor",
      visit_pharmacy: "Visit pharmacy",
      call_doctor: "Call doctor",
      call_pharmacy: "Call pharmacy",
      days_left_headline: "{n} days left for your medicine",
      last_day_headline: "Last day for this medicine",
      finished_doctor_headline: "Medicine finished, please visit the doctor",
      finished_pharmacy_headline: "Medicine finished, please visit the pharmacy",
      finished_both_headline: "Please visit the doctor or the pharmacy",
      food_question_headline: "Did you eat your food?",
      yes_label: "Yes",
      no_label: "No",
      eat_now_headline: "Please eat your food now",
      asking_again_soon: "Asking again soon",
      take_tablets_now_headline: "Please take these tablets now",
      take_before_food_headline: "Take this tablet before your food",
      scan_again_label: "Please scan the prescription again clearly",
    },
    ta: {
      login_patient: "நோயாளி",
      login_hospital: "மருத்துவமனை",
      sign_in: "உள்நுழைக",
      new_account: "புதிய கணக்கு",
      phone_label: "தொலைபேசி எண்",
      pin_label: "பின்",
      ok_btn: "சரி",
      err_wrong_pin: "தவறான பின் — மீண்டும் முயற்சிக்கவும்",
      err_no_camera: "கேமரா கிடைக்கவில்லை",
      err_camera_blocked: "கேமரா அனுமதி இல்லை — கேமராவை அழுத்தவும்",
      scan_rx: "மருந்துச் சீட்டு எடு",
      step_rx: "மருந்துச் சீட்டு",
      step_tablet: "மாத்திரை படம்",
      step_done: "முடி",
      add_another_tablet: "மற்றொரு மாத்திரை",
      gallery_pick: "படங்கள்",
      analysing_label: "உங்கள் மருந்துச் சீட்டை ஆய்வு செய்கிறது...",
      back: "பின்",
      close: "மூடு",
      done: "முடிந்தது",
      bell_tap: "ஒலி",
      bell_on: "நினைவூட்டல் சரி",
      logout: "வெளியேறு",
      morning: "காலை",
      afternoon: "மதியம்",
      night: "இரவு",
      before_food: "சாப்பாட்டிற்கு முன்",
      after_food: "சாப்பிட்ட பிறகு",
      with_food: "சாப்பாட்டுடன்",
      no_food_rule: "எப்போதும்",
      take_dose: "எடு",
      taken: "எடுத்தாச்சு",
      undo: "மாற்று",
      days_left_short: "{n} நாட்கள்",
      last_day_short: "கடைசி நாள்",
      finished_short: "முடிந்தது",
      ongoing_short: "தொடரும்",
      visit_doctor: "மருத்துவரைச் சந்தி",
      visit_pharmacy: "மருந்தகம் செல்",
      call_doctor: "மருத்துவர் அழை",
      call_pharmacy: "மருந்தகம் அழை",
      days_left_headline: "இந்த மருந்துக்கு இன்னும் {n} நாட்கள் உள்ளன",
      last_day_headline: "இந்த மருந்துக்கு இன்று கடைசி நாள்",
      finished_doctor_headline: "மருந்து முடிந்துவிட்டது, மருத்துவரைச் சந்திக்கவும்",
      finished_pharmacy_headline: "மருந்து முடிந்துவிட்டது, மருந்தகத்திற்குச் செல்லவும்",
      finished_both_headline: "மருத்துவரை அல்லது மருந்தகத்தைச் சந்திக்கவும்",
      food_question_headline: "சாப்பிட்டீர்களா?",
      yes_label: "ஆம்",
      no_label: "இல்லை",
      eat_now_headline: "தயவுசெய்து இப்போது சாப்பிடுங்கள்",
      asking_again_soon: "சிறிது நேரத்தில் மீண்டும் கேட்கிறோம்",
      take_tablets_now_headline: "இப்போது இந்த மாத்திரைகளை எடுத்துக்கொள்ளுங்கள்",
      take_before_food_headline: "சாப்பிடுவதற்கு முன் இந்த மாத்திரையை எடுத்துக்கொள்ளுங்கள்",
      scan_again_label: "மருந்துச் சீட்டை மீண்டும் தெளிவாகப் படம் எடுக்கவும்",
    },
    hi: {
      login_patient: "मरीज़",
      login_hospital: "अस्पताल",
      sign_in: "लॉगिन",
      new_account: "नया खाता",
      phone_label: "फोन नंबर",
      pin_label: "पिन",
      ok_btn: "ठीक है",
      err_wrong_pin: "गलत पिन — फिर कोशिश करें",
      err_no_camera: "कैमरा उपलब्ध नहीं है",
      err_camera_blocked: "कैमरा बंद है — कैमरा दबाएं",
      scan_rx: "प्रिस्क्रिप्शन स्कैन करें",
      step_rx: "पर्ची",
      step_tablet: "गोली की फोटो",
      step_done: "पूरा करें",
      add_another_tablet: "एक और गोली",
      gallery_pick: "गैलरी",
      analysing_label: "आपकी पर्ची की जांच हो रही है...",
      back: "वापस",
      close: "बंद करें",
      done: "हो गया",
      bell_tap: "आवाज़",
      bell_on: "रिमाइंडर चालू",
      logout: "बाहर निकलें",
      morning: "सुबह",
      afternoon: "दोपहर",
      night: "रात",
      before_food: "खाने से पहले",
      after_food: "खाने के बाद",
      with_food: "खाने के साथ",
      no_food_rule: "कभी भी",
      take_dose: "लें",
      taken: "ले ली",
      undo: "हटाएं",
      days_left_short: "{n} दिन बाकी",
      last_day_short: "आखिरी दिन",
      finished_short: "समाप्त",
      ongoing_short: "लगातार",
      visit_doctor: "डॉक्टर से मिलें",
      visit_pharmacy: "फार्मेसी जाएं",
      call_doctor: "डॉक्टर कॉल",
      call_pharmacy: "फार्मेसी कॉल",
      days_left_headline: "इस दवाई के लिए {n} दिन बाकी हैं",
      last_day_headline: "इस दवाई का आज आखिरी दिन है",
      finished_doctor_headline: "दवाई समाप्त हो गई, कृपया डॉक्टर से मिलें",
      finished_pharmacy_headline: "दवाई समाप्त हो गई, कृपया फार्मेसी जाएं",
      finished_both_headline: "कृपया डॉक्टर या फार्मेसी पर जाएं",
      food_question_headline: "क्या आपने खाना खा लिया?",
      yes_label: "हाँ",
      no_label: "नहीं",
      eat_now_headline: "कृपया अभी खाना खा लीजिए",
      asking_again_soon: "थोड़ी देर में फिर पूछेंगे",
      take_tablets_now_headline: "कृपया अभी ये दवाइयाँ ले लीजिए",
      take_before_food_headline: "खाना खाने से पहले यह दवाई लें",
      scan_again_label: "कृपया पर्चे की स्पष्ट फोटो दोबारा लें",
    },
  };

  function getDict(lang) {
    return MESSAGES[lang] || MESSAGES.en;
  }

  function getLabel(lang, key, params) {
    const table = LABELS[lang] || LABELS.en;
    let txt = table[key] || LABELS.en[key] || key;
    if (params && typeof params === "object") {
      Object.keys(params).forEach((k) => {
        txt = txt.replace(new RegExp(`\\{${k}\\}`, "g"), String(params[k]));
      });
    }
    return txt;
  }

  function retranslatePage(lang) {
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (key) el.textContent = getLabel(lang, key);
    });
  }

  function buildMedicineInstructionText(lang, slot, med) {
    const d = getDict(lang);
    const slotWord = d.slots[slot] || "";
    const formWord = d.forms[(med.form || "tablet").toLowerCase()] || d.forms.tablet;
    const foodWord = d.foods[(med.food || "").toLowerCase()] || "";
    const qtyNum = Number(med[slot]);
    const qtyDisplay = window.PicRx.formatQuantityNumeral(qtyNum);

    if (lang === "ta") {
      const qtySpoken = qtyNum === 0.5 ? "அரை" : qtyDisplay;
      return `${slotWord} மருந்து. ${med.name || ""}, ${qtySpoken} ${formWord} ${foodWord} எடுக்கவும்.`;
    }
    if (lang === "hi") {
      const qtySpoken = qtyNum === 0.5 ? "आधी" : qtyDisplay;
      return `${slotWord} की दवाई। ${med.name || ""}, ${qtySpoken} ${formWord} ${foodWord} लें।`;
    }
    const qtySpoken = qtyNum === 0.5 ? "half" : qtyDisplay;
    return `${slotWord} medicine. Take ${qtySpoken} ${formWord} of ${med.name || ""} ${foodWord}.`;
  }

  function buildSlotInstructionText(lang, slot, meds) {
    if (!meds || meds.length === 0) return "";
    return meds.map((m) => buildMedicineInstructionText(lang, slot, m)).join(" ");
  }

  function buildCourseAlertSpeech(lang, alertItem) {
    const d = getDict(lang);
    const tier = alertItem.tier;
    const fu = alertItem.follow_up || "none";
    const days = alertItem.days_remaining ?? 0;
    const medNames = (alertItem.medicines || []).map((m) => m.name).filter(Boolean).join(", ");

    if (tier === "finished") {
      let msg = "";
      if (fu === "doctor") msg = d.finished_visit_doctor;
      else if (fu === "pharmacy") msg = d.finished_visit_pharmacy;
      else if (fu === "both") msg = `${d.course_finished} ${d.visit_doctor_or_pharmacy}`;
      else msg = d.course_finished;
      return medNames ? `${medNames}. ${msg}` : msg;
    }

    if (tier === "1day") {
      let fuPart = "";
      if (fu === "doctor") fuPart = d.visit_doctor;
      else if (fu === "pharmacy") fuPart = d.visit_pharmacy;
      else if (fu === "both") fuPart = d.visit_doctor_or_pharmacy;
      return `${medNames ? medNames + ". " : ""}${d.last_day} ${fuPart}`.trim();
    }

    const daysPhrase = d.days_left.replace("{n}", String(days));
    let fuPart = "";
    if (fu === "doctor") fuPart = d.visit_doctor;
    else if (fu === "pharmacy") fuPart = d.visit_pharmacy;
    else if (fu === "both") fuPart = d.visit_doctor_or_pharmacy;
    return `${medNames ? medNames + ". " : ""}${daysPhrase} ${fuPart}`.trim();
  }

  function getCourseAlertTtsKey(alertItem) {
    const tier = alertItem.tier;
    const fu = alertItem.follow_up || "none";
    if (tier === "finished") {
      if (fu === "doctor") return { key: "finished_visit_doctor", n: 0 };
      if (fu === "pharmacy") return { key: "finished_visit_pharmacy", n: 0 };
      if (fu === "both") return { key: "visit_doctor_or_pharmacy", n: 0 };
      return { key: "course_finished", n: 0 };
    }
    if (tier === "1day") {
      return { key: "last_day", n: 1 };
    }
    return { key: "days_left", n: alertItem.days_remaining ?? 3 };
  }

  global.PicRxI18n = {
    MESSAGES,
    LABELS,
    getDict,
    getLabel,
    retranslatePage,
    buildMedicineInstructionText,
    buildSlotInstructionText,
    buildCourseAlertSpeech,
    getCourseAlertTtsKey,
  };
})(window);
