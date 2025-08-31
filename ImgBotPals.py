import os, sys, json, textwrap
from PIL import Image
from rich import print as rprint
from rich.table import Table
import google.generativeai as genai

# === 1) CONFIG ===
API_KEY = "AIzaSyDym3m9_ThrdIMzT9kbmKSW5U-rA5DKpqw"  # Replace with your valid API key
MODEL_ID = "gemini-1.5-flash"

# === 2) API INIT ===
key = os.environ.get("AIzaSyDym3m9_ThrdIMzT9kbmKSW5U-rA5DKpqw") or API_KEY
if not key or key == "PASTE_YOUR_VALID_GEMINI_KEY_HERE":
    rprint("[bold red]✖ Please set a valid GEMINI_API_KEY.[/bold red]")
    sys.exit(1)

genai.configure(api_key=key)
model = genai.GenerativeModel(MODEL_ID)

# === 3) IMAGE ANALYSIS FUNCTION (single-line issue) ===
def analyze_image(image_path):
    try:
        img = Image.open(image_path).convert("RGB")
    except Exception as e:
        rprint(f"[yellow]⚠ Could not load image {image_path}: {e}[/yellow]")
        return None

    response = model.generate_content([
        "Look at this image. Identify the main problem or issue shown. "
        "Give somewhat detailed explanation like what happened and what it could cause in simple way. "
        "Reply in one line only as:\nIssue is: <your answer>",
        img
    ])
    return response.text.strip()

# === 4) GET IMAGE PATH ===
img_path = input("Enter the image path: ").strip()
image_issue = analyze_image(img_path)
if not image_issue:
    rprint("[bold red]✖ Image analysis failed. Exiting.[/bold red]")
    sys.exit(1)

rprint(f"\n✅ Image Analysis Result: [green]{image_issue}[/green]")

# === 5) ASK GEMINI FOR 5 POSSIBLE ISSUES ===
prompt_5_issues = textwrap.dedent(f"""
The image was analyzed and gave the following issue: "{image_issue}".
Based on this, give the top 5 possible medical or problem-related issues it could represent.
Provide probabilities as integers summing to 100, severity (low/moderate/high), and urgency (see doctor immediately / monitor 2-3 days).
Output STRICT JSON only, no explanations, like this format:
{{
  "conditions": [
    {{"name": "...", "prob": 0-100, "severity": "...", "urgency": "..."}},
    {{"name": "...", "prob": 0-100, "severity": "...", "urgency": "..."}},
    {{"name": "...", "prob": 0-100, "severity": "...", "urgency": "..."}},
    {{"name": "...", "prob": 0-100, "severity": "...", "urgency": "..."}},
    {{"name": "...", "prob": 0-100, "severity": "...", "urgency": "..."}}
  ]
}}
""").strip()

try:
    resp = model.generate_content([prompt_5_issues])
    raw = resp.text.strip()
except Exception as e:
    rprint(f"[bold red]API error:[/bold red] {e}")
    sys.exit(1)

# === 6) PARSE JSON ===
def parse_json_strict(s: str):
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
    rprint("[yellow]⚠ Could not parse JSON strictly. Showing raw output:[/yellow]")
    rprint(raw)
    sys.exit(0)

# === 7) DISPLAY TABLE ===
if not conditions or len(conditions) < 1:
    rprint("[yellow]⚠ No conditions returned.[/yellow]")
    sys.exit(0)

letters = "abcde"
table = Table(title="ImgBotPals – Top 5 Possible Issues", show_lines=True)
table.add_column("Rank", justify="left", style="bold")
table.add_column("Issue", justify="left")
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
rprint("[dim]Note: This is informational support only. Seek professional advice for urgent issues.[/dim]")