"""PERSON 3: makes ~500 labelled synthetic prescriptions -> data/train.jsonl and data/test.jsonl.
Run:  python adaption/make_dataset.py
Then upload the JSONL to Adaption and train. Add more drugs, formats and handwriting-style noise to improve it."""
import json, random, os
random.seed(7)
DRUGS = ["Paracetamol", "Pantoprazole", "Metformin", "Amoxicillin", "Cetirizine", "Azithromycin", "Ibuprofen",
         "Omeprazole", "Atorvastatin", "Amlodipine", "Telmisartan", "Levothyroxine", "Dolo", "Ondansetron",
         "Vitamin D3", "Calcium", "Domperidone", "Montelukast", "Aspirin", "Glimepiride"]
DOSES = ["250 mg", "500 mg", "650 mg", "40 mg", "10 mg", "5 mg", "1 tab", "2 tab"]
FREQ = {"OD": ["morning"], "BD": ["morning", "night"], "TDS": ["morning", "afternoon", "night"], "HS": ["night"],
        "1-0-1": ["morning", "night"], "1-1-1": ["morning", "afternoon", "night"], "0-0-1": ["night"], "1-0-0": ["morning"]}
FOOD = {"AC": "before", "PC": "after", "after food": "after", "before food": "before", "with food": "with", "": "unknown"}


def make():
    d, dose, fr, fd = random.choice(DRUGS), random.choice(DOSES), random.choice(list(FREQ)), random.choice(list(FOOD))
    days = random.choice([3, 5, 7, 10, 14, 30])
    fmt = random.choice(["Tab {d} {dose} {fr} {fd} x {days}d", "{d} {dose} - {fr} - {fd} for {days} days", "Rx: {d} ({dose}) {fr} {fd} {days}D"])
    text = " ".join(fmt.format(d=d, dose=dose, fr=fr, fd=fd, days=days).split())
    unsure = FOOD[fd] == "unknown"
    out = {"medicines": [{"name": d, "dose": dose, "times": FREQ[fr], "food": FOOD[fd], "days": days, "uncertain": unsure}]}
    return {"input": text, "output": out}


rows = [make() for _ in range(500)]
os.makedirs("data", exist_ok=True)
for name, part in (("train", rows[:400]), ("test", rows[400:])):
    with open(f"data/{name}.jsonl", "w") as f:
        for r in part:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("wrote data/train.jsonl (400) and data/test.jsonl (100)")
