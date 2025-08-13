from flask import Flask, render_template, request
from datetime import datetime, timedelta, time

app = Flask(__name__)

# --- Symptom rules ---
EMERGENCY = {"chest_pain", "severe_bleeding", "loss_of_consciousness", "stroke_symptoms"}
RED_FLAGS = {"shortness_of_breath", "severe_abdominal_pain", "stiff_neck", "dehydration"}

APPT_OPTIONS = {
    "emergency": ["ED Referral"],
    "urgent": ["Urgent Care (In-Person)", "GP (Same-Day)"],
    "same_day": ["GP (Same-Day)", "Telehealth (Video)"],
    "routine": ["Telehealth (Video)", "GP (Routine)"],
}

PROVIDER_BY_TYPE = {
    "Urgent Care (In-Person)": "Urgent Care Desk A",
    "GP (Same-Day)": "Dr. Patel",
    "GP (Routine)": "Dr. Patel",
    "Telehealth (Video)": "Telehealth Team",
}

def classify_urgency(form):
    def to_int(v): 
        try: return int(v)
        except: return 0
    def to_float(v):
        try: return float(v)
        except: return 0.0

    age = to_int(form.get("age", 0))
    temp = to_float(form.get("temperature", 0))
    duration = to_int(form.get("duration", 0))
    symptoms = set(form.getlist("symptoms"))
    pregnant = form.get("pregnant") == "yes"

    if symptoms & EMERGENCY:
        return "emergency", "Emergency symptoms detected. Seek immediate care."
    if "chest_pain" in symptoms and "shortness_of_breath" in symptoms:
        return "emergency", "Chest pain with shortness of breath can be serious."
    if age < 1 and temp >= 38:
        return "urgent", "Infant with fever — needs same-day check."
    if temp >= 39 or (symptoms & RED_FLAGS):
        return "urgent", "Red-flag symptoms present. In-person evaluation today."
    if ("fever" in symptoms and duration >= 2 and temp >= 38) or ("cough" in symptoms and duration >= 3):
        return "same_day", "Same-day or next-day appointment advised."
    if pregnant and "abdominal_pain" in symptoms:
        return "same_day", "Pregnancy with abdominal pain — same-day evaluation."
    return "routine", "Suitable for telehealth or routine appointment in 3–7 days."

def generate_slots():
    now = datetime.now()
    slots_by_type = {}
    schedule = {
        "Urgent Care (In-Person)": [10, 12, 14, 16],
        "GP (Same-Day)": [11, 16],
        "GP (Routine)": [9, 13, 15],
        "Telehealth (Video)": [10, 17, 19],
    }
    for appt_type, hours in schedule.items():
        slots = []
        for d in range(0, 5):
            day = (now + timedelta(days=d)).date()
            for h in hours:
                dt = datetime.combine(day, time(h))
                if dt > now:
                    slots.append({
                        "when": dt.strftime("%a %d %b, %I:%M %p"),
                        "provider": PROVIDER_BY_TYPE[appt_type],
                        "type": appt_type
                    })
        slots_by_type[appt_type] = slots[:5]
    return slots_by_type

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/triage", methods=["POST"])
def triage():
    urgency, explanation = classify_urgency(request.form)
    options = APPT_OPTIONS[urgency]
    slots = generate_slots()
    recommended_slots = {opt: slots.get(opt, []) for opt in options}
    return render_template("result.html", urgency=urgency, explanation=explanation, options=options, recommended_slots=recommended_slots)

if __name__ == "__main__":
    app.run(debug=True)
