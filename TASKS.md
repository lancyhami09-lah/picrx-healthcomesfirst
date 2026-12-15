# Task list (tick as you go)

## Day 1 (13 Dec): set up
- [ ] **All:** clone repo, run `python app.py`, see the mock plan at http://localhost:5000
- [ ] **1:** create GitHub repo, add the 4 teammates, push this starter
- [ ] **2:** get a Gemini API key; run `read_prescription` on 3 photos
- [ ] **3:** sign up on Adaption (link in the brief); run `python adaption/make_dataset.py`
- [ ] **4:** sketch the 3 patient screens on paper (scan, cards, meal question)
- [ ] **5:** get an ElevenLabs key + voice ID; make one Tamil and one English clip
- [ ] **All:** each person adds 3 sample prescriptions to `samples/` (clear + messy)

## Day 2 (14 Dec): build your piece with fake data
- [ ] **1:** make `/api/scan` return real Gemini output; keep mock as fallback
- [ ] **2:** reach 90% correct on 15 samples; set `uncertain` correctly on messy ones
- [ ] **3:** upload dataset, train, record the test accuracy on 100 rows (needed for the PPT)
- [ ] **4:** better icons, big buttons; add the doctor adherence table (fake data)
- [ ] **5:** verify Tamil lines with a Tamil speaker; extend `WORDS` for voice replies
- [ ] **All:** one full run-through in the evening: photo -> cards -> voice -> meal -> reminder

## Day 3 (15 Dec): venue
- [ ] Fix only what breaks the demo. No new features after hour 5.
- [ ] Record a 60-second backup video
- [ ] Practise the pitch twice: problem, demo, how Gemini / ElevenLabs / Adaption are used
