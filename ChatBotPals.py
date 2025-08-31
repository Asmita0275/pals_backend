import os, sys, json, argparse, textwrap
from typing import List
from rich import print as rprint
from rich.panel import Panel
from rich.table import Table
from PIL import Image
import google.generativeai as genai

# === 1) CONFIG ===
API_KEY = "AIzaSyDym3m9_ThrdIMzT9kbmKSW5U-rA5DKpqw"  # <-- paste your Gemini API key here
MODEL_ID = "gemini-1.5-flash"  # fast + multimodal; switch to newer if desired

# === 2) CLI ARGS ===
parser = argparse.ArgumentParser(description="Diagnosure CLI (Gemini-powered)")
parser.add_argument("--img", nargs="*", default=[], help="Optional image file paths (jpg/png)")
args = parser.parse_args()

# === 3) API INIT ===
key = os.environ.get("GEMINI_API_KEY") or API_KEY
if not key or key == "PASTE_HERE":
    rprint("[bold red]✖ Please set GEMINI_API_KEY env var or paste your key into API_KEY.[/bold red]")
    sys.exit(1)

genai.configure(api_key=key)
model = genai.GenerativeModel(MODEL_ID)

# === 4) INPUT FLOW: Patient Info + Symptoms ===
rprint(Panel.fit("[bold]Diagnosure – Patient Info & Symptom Intake[/bold]\nEnter your basic info first."))

# Basic patient info
patient_name = input("Enter your Name: ").strip()
while not patient_name:
    patient_name = input("Name cannot be empty. Enter your Name: ").strip()

patient_age = input("Enter your Age: ").strip()
while not patient_age.isdigit():
    patient_age = input("Please enter a valid numeric Age: ").strip()

patient_sex = input("Enter your Sex (Male/Female/Other): ").strip()
while patient_sex.lower() not in {"male", "female", "other"}:
    patient_sex = input("Invalid input. Enter Sex (Male/Female/Other): ").strip()

# Symptoms input
rprint(Panel.fit("[bold]Symptom Intake[/bold]\nType symptoms one per line in any language. Type [bold]done[/bold] when finished."))
symptoms: List[str] = []
while True:
    line = input("> ").strip()
    if not line:
        continue
    if line.lower() in {"done", "that's it", "that’s it", "end", "stop"}:
        break
    symptoms.append(line)

if not symptoms:
    rprint("[bold yellow]No symptoms entered. Exiting.[/bold yellow]")
    sys.exit(0)

# Mandatory questions
rprint(Panel.fit("[bold]Mandatory Questions[/bold]"))
taking_pills = input("Are you taking any pills/medications? (yes/no): ").strip()
duration = input("For how long have these symptoms been present?: ").strip()
conditions = input("Any known medical conditions? (e.g., diabetes, hypertension; else 'none'): ").strip()

# === 5) IMAGE LOADING (optional) ===
images = []
for p in args.img:
    try:
        images.append(Image.open(p).convert("RGB"))
    except Exception as e:
        rprint(f"[yellow]⚠ Could not load image {p}: {e}[/yellow]")

# === 6) PROMPT (strict JSON output) ===
SYS_INSTRUCTIONS = textwrap.dedent("""
You are a medical triage assistant. The user will provide symptoms in Tamil, Hindi, English, or Malayalam.
Detect the language automatically and reason clinically. Combine text symptoms and optional images to estimate likely conditions.

CRITICAL RULES:
- Use only the medical inputs below; ignore any personal identifiers.
- Produce EXACTLY this JSON, no prose, no extra keys:
{
  "conditions": [
    {"name": "...", "prob": 0-100 integer, "severity": "low|moderate|high", "urgency": "see doctor immediately|monitor 2-3 days"},
    {"name": "...", "prob": ...},
    {"name": "...", "prob": ...},
    {"name": "...", "prob": ...},
    {"name": "...", "prob": ...}
  ]
}
- The five probabilities must be integers that sum to 100.
- Order conditions from most to least likely.
- Base severity/urgency on risk (e.g., red flags like chest pain, severe dehydration, high fever, neck stiffness, GI bleeding, etc.).
""").strip()

user_payload = {
    "patient_info": {
        "name": patient_name,
        "age": patient_age,
        "sex": patient_sex
    },
    "symptoms": symptoms,
    "mandatory": {
        "taking_pills": taking_pills,
        "duration": duration,
        "known_conditions": conditions
    }
}

prompt = textwrap.dedent(f"""
MEDICAL INPUT (ANONYMIZED):
{json.dumps(user_payload, ensure_ascii=False, indent=2)}

TASK:
Return the top five differential diagnoses with probabilities (must sum to 100), severity, and urgency.
Output STRICT JSON only (no markdown, no comments).
""").strip()

# === 7) CALL GEMINI ===
parts = [SYS_INSTRUCTIONS, prompt]
for img in images:
    parts.append(img)

try:
    resp = model.generate_content(parts)
    raw = resp.text.strip()
except Exception as e:
    rprint(f"[bold red]API error:[/bold red] {e}")
    sys.exit(1)

# === 8) PARSE JSON (fallback to raw if needed) ===
def parse_json_strict(s: str):
    s = s.strip()
    try:
        return json.loads(s)
    except:
        start = s.find("{")
        end = s.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(s[start:end+1])
            except:
                pass
    raise ValueError("Failed to parse JSON")

try:
    data = parse_json_strict(raw)
    conditions = data.get("conditions", [])
except Exception as e:
    rprint("[yellow]⚠ Could not parse JSON strictly. Showing raw model output:[/yellow]")
    rprint(raw)
    sys.exit(0)

if not conditions or len(conditions) < 1:
    rprint("[yellow]⚠ No conditions returned.[/yellow]")
    sys.exit(0)

# === 9) PRINT TOP 5 CONDITIONS (a–e format) ===
letters = "abcdefghijklmnopqrstuvwxyz"
table = Table(title="Diagnosure – Top 5 Possible Conditions", show_lines=False)
table.add_column("Rank", justify="left", style="bold")
table.add_column("Condition", justify="left")
table.add_column("Probability", justify="right")
table.add_column("Severity", justify="center")
table.add_column("Urgency", justify="left")

for i, item in enumerate(conditions[:5]):
    name = str(item.get("name", "Unknown")).strip()
    prob = int(item.get("prob", 0))
    sev = str(item.get("severity", "")).capitalize()
    urg = str(item.get("urgency", "")).capitalize()
    table.add_row(f"{letters[i]})", name, f"{prob}%", sev, urg)

rprint(table)
rprint("[dim]Note: This is informational triage support, not a medical diagnosis. Seek professional care for urgent symptoms.[/dim]")