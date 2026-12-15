# PicRx — AI-Powered Visual Medication Assistant

PicRx converts doctors' prescriptions into visual and voice-guided medication schedules for patients who cannot read, styled in an accessible mauve and dusty pink palette with automatic safety-guarded publishing and a hospital record-viewing portal.

## 1. Visual Theme, Auto-Publish Safeguards & Record Editing

- **Mauve & Dusty Pink Palette**: Shared CSS tokens (`--mauve`, `--mauve-dark`, `--mauve-deep`, `--dusty-pink`, `--dusty-pink-light`, `--blush-bg`, `--text`, `--muted`, `--line`) across both portals, keeping soft green (`#6FA987`) for dose confirmation ticks and soft rose-red (`#C8606E`) for alerts/errors with high contrast for elderly users.
- **In-Family Time-of-Day Patient Themes**: Morning (`#F3DDE2` to `#F6CFC4`), Afternoon (`#E6D5EA` to `#D3BFDD`), and Night (`#3B2A45` to `#5A4166` with stars and light icons).
- **Removed Staff Verification Queue**: Staff no longer approve prescriptions in a queue. Clear, verified-safe prescriptions publish directly to the patient after scanning.
- **Auto-Publish "Never Guess" Safeguard**:
  - After OCR + Gemini extraction, a prescription is auto-published (`status = 'published'`, `start_date = today`, `follow_up = 'both'`, doctor matched by name or assigned doctor) **only if** extraction succeeds and **every** medicine has a name, valid form, non-negative slot quantities (`morning + afternoon + night > 0`), valid `duration_days` (or `ongoing`), an empty `uncertain` list, and passes the OCR fuzzy hallucination guard.
  - If anything is unclear, missing, or flagged, PicRx never guesses and never publishes: the patient sees `"Please scan the prescription again clearly"` (with retry visual + voice in English/தமிழ்/हिन्दी) and the camera reopens automatically. The prescription is saved as `status = 'unclear'` for staff inspection.
- **Staff Record Viewing & Medicine Edit Audit**: Staff view patients, 7-day adherence, food-check logs, and original images, and can edit any medicine row inline from the Patient Record page. Every edit is recorded in `edit_log`, updates the patient's schedule immediately, and auto-publishes an `unclear` prescription once all fields are complete.

## 2. Environment Configuration (Gemini API Key)

Copy `.env.example` to `.env` inside `picrx/`:

```powershell
cd "d:\My projects\HackHive\picrx"
Copy-Item .env.example .env
```

Update `.env` with your Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
SECRET_KEY=replace-with-a-random-secret
```

*(If `GEMINI_API_KEY` is omitted or extraction is unclear, the patient is prompted to scan again clearly and the `unclear` prescription is saved on the Patient Record page so staff can complete it using the Edit button.)*

## 3. Voice Support (Browser Voices + gTTS Fallback) & Tesseract OCR

- **Browser SpeechSynthesis (`en-IN`, `ta-IN`, `hi-IN`)**: On Chrome for Android and devices with local Indian language TTS packs installed, `speechSynthesis` speaks directly offline.
- **Automatic Server Fallback (`gTTS`)**: If a device/desktop browser has no Tamil (`ta-IN`) or Hindi (`hi-IN`) voice installed, the patient portal automatically falls back to `/api/tts` using `gTTS` (cached in `uploads/tts_cache/`). This fallback requires an internet connection on first playback of each message; if offline, it falls back cleanly to a chime + flashing indicator.
- **Voice Debugging**: Append `?debugvoice=1` to `/patient` to log available browser voices and the chosen voice in the browser console.

### Tesseract OCR (Optional)

Tesseract OCR is optional. If unavailable, PicRx skips OCR text extraction gracefully without crashing.

- **Windows**: Install Tesseract OCR (e.g. UB Mannheim installer) and either add it to `PATH` or set `TESSERACT_CMD` in `.env`:
  ```env
  TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
  ```

## 4. Meal Check Flow & Before-Food Medicines

- **Slot Start Windows**: Morning `07:00` (ends `11:59`), Afternoon `12:00` (ends `16:59`), Night `19:00` (ends `23:59`). Staff can customize slot start times and retry interval (`10–15` min) on each Patient Record page.
- **Before-Food Medicines**: Any medicine with `food = before` is shown **first** (`💊 ➜ 🍽️` + `"Take this tablet before your food"`) before the meal question.
- **Meal Question (`"Did you eat your food?"`)**:
  - **✅ Yes**: Unlocks and displays that slot's after-food / with-food / no-rule tablets with `"Please take these tablets now"`.
  - **❌ No**: Shows `"Please eat your food now"` with a countdown and retries after `FOOD_RETRY_MINUTES` (default 10 min). After 3 `"No"` answers in a slot, tablets remain hidden and the eat prompt stays visible. Unanswered checks at period end are logged as `missed`.
- **Persistence**: All answers, attempts, and retry timestamps are persisted in SQLite (`food_logs`) and survive page refreshes. Staff can review the **Food Check Log** on the Patient Record page.

## 5. Demo Logins (Auto-Seeded & Resettable)

### Hospital Staff Portal (English)

| Role | Name | Username | Password | Status / Notes |
| --- | --- | --- | --- | --- |
| Admin | Admin User | `admin` | `admin123` | Full access + Doctors/Staff Edit + Access Log |
| Doctor | Dr. Priya Raman | `dr.priya` | `doctor123` | General Physician (+91 98400 11111), Available |
| Doctor | Dr. Arun Kumar | `dr.arun` | `doctor123` | Cardiologist (+91 98400 22222), **Unavailable** (on leave) |
| Doctor | Dr. Meena Sharma | `dr.meena` | `doctor123` | Diabetologist (+91 98400 33333), Available |
| Pharmacist | Ravi | `pharma.ravi` | `pharma123` | Pharmacist (+91 98400 44444) |

Hospital Pharmacy Phone: `+91 98400 55555`

### Patient Portal (Icons + Native Language Labels)

| Patient | Phone | 4-Digit PIN | Language | Demo Scenario |
| --- | --- | --- | --- | --- |
| Lakshmi Ammal | `9999999999` | `1234` | தமிழ் (`ta`) | Paracetamol ends in 2 days (**3-day alert due**, follow-up: doctor) |
| Murugan S | `9888888888` | `1111` | தமிழ் (`ta`) | Aspirin ends tomorrow (**1-day urgent alert**, follow-up: both), assigned Dr. Arun (Unavailable) |
| Sunita Devi | `9777777777` | `2222` | हिन्दी (`hi`) | Cough syrup finished today (**finished alert**, follow-up: pharmacy) |
| John Peter | `9666666666` | `3333` | English (`en`) | Unclear prescription + tablet photo (staff can complete via Edit button to auto-publish) |
| Fatima B | `9555555555` | `4444` | English (`en`) | Before-food (`Pantoprazole`) + After-food (`Zincovit`), multi-doctor history |

## 6. Installation, HTTPS & Run Commands

```powershell
cd "d:\My projects\HackHive\picrx"
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt

# Wipe and re-seed relative dates, food logs & placeholder images
.\.venv\Scripts\python.exe seed.py --reset

# Run with HTTPS by default (required for phone getUserMedia camera)
.\.venv\Scripts\python.exe app.py
```

`app.py` prints both `https://localhost:5000` and `https://<LAN-IP>:5000` on startup (using Flask ad-hoc self-signed HTTPS; accept the browser warning once for local testing).

- **Plain HTTP mode** (triggers native `<input capture="environment">` camera fallback on non-localhost):
  ```powershell
  .\.venv\Scripts\python.exe app.py --http
  ```
- **Alternative HTTPS via ngrok** (for clean trusted TLS on phones):
  ```powershell
  .\.venv\Scripts\python.exe app.py --http
  # In another terminal:
  ngrok http 5000
  ```

### Developer Demo Parameters (Ignored when `PICRX_ENV=production`)
- `?simtime=07:15` (or `12:15`, `19:15`): Simulate time of day on `/patient` for morning, afternoon, or night meal checks.
- `?fast=1`: Shorten the meal-check retry timer from 10 minutes to **15 seconds**.
- `?theme=morning|afternoon|night`: Preview time-of-day themes.
- `?debugvoice=1`: Log browser voices and chosen voice to console.
