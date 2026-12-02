import os, json, requests, gradio as gr, pandas as pd, spaces
import pytesseract, pdfplumber
from PIL import Image

DEEPSEEK = os.getenv("DEEPSEEK_API_KEY")
HF_TOKEN = os.getenv("HF_TOKEN")
PROMPT = open("prompt.txt", encoding="utf-8").read()

CSS = """
:root { --navy:#14284B; --blue:#2C69B4; --teal:#2A9D8F; --gold:#E2A52E; }
.gradio-container { background: linear-gradient(135deg,#F8FAFD 0%,#E7EFF8 100%) !important; font-family: 'Segoe UI', Arial, sans-serif !important; }
.hero { background: linear-gradient(120deg,#14284B 0%,#1E3A6B 100%); color:#fff; padding:28px 34px; border-radius:18px; box-shadow:0 10px 28px rgba(20,40,75,.18); margin-bottom:18px; }
.hero h1 { margin:0; font-size:34px; letter-spacing:.5px; }
.hero p { margin:8px 0 0; color:#CFDDF0; font-size:15px; }
.badge { display:inline-block; background:#E2A52E; color:#14284B; font-weight:700; font-size:12px; padding:4px 12px; border-radius:999px; margin-bottom:10px; }
.card { background:#fff; border:1px solid #DDE6F2; border-radius:16px; padding:20px; box-shadow:0 6px 18px rgba(20,40,75,.07); }
.card h3 { color:#14284B; margin-top:0; font-size:18px; border-bottom:2px solid #E2A52E; padding-bottom:8px; }
footer { display:none !important; }
.gr-button { border-radius:10px !important; font-weight:600 !important; }
"""


def extract(path):
    if str(path).lower().endswith(".pdf"):
        with pdfplumber.open(path) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    return pytesseract.image_to_string(Image.open(path))


@spaces.GPU
def ask_model(key, rubric, answers):
    messages = [
        {"role": "system", "content": PROMPT},
        {"role": "user", "content": f"KEY:\n{key}\nRUBRIC:\n{rubric}\nANSWERS:\n{answers}"},
    ]
    if DEEPSEEK:
        url = "https://api.deepseek.com/chat/completions"
        model, token = "deepseek-chat", DEEPSEEK
    else:
        url = "https://api-inference.huggingface.co/models/Qwen/Qwen2.5-7B-Instruct/v1/chat/completions"
        model, token = "Qwen/Qwen2.5-7B-Instruct", HF_TOKEN
    response = requests.post(
        url,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"model": model, "messages": messages, "temperature": 0},
        timeout=120,
    )
    response.raise_for_status()
    text = response.json()["choices"][0]["message"]["content"]
    start, end = text.find("["), text.rfind("]")
    return json.loads(text[start:end + 1])


def run(key, rubric, files):
    if not files:
        raise gr.Error("Please upload at least one answer sheet.")
    if not key.strip() or not rubric.strip():
        raise gr.Error("Answer key and rubric are required.")
    rows = []
    for file in files:
        path = file if isinstance(file, str) else file.name
        data = ask_model(key, rubric, extract(path))
        marks, feedback = [], []
        for item in data:
            marks.append(max(0, min(int(item.get("marks", 0)), int(item.get("max", 0)))))
            feedback.append(item.get("feedback", ""))
        rows.append({
            "student": os.path.basename(path),
            "total": sum(marks),
            "detail": "; ".join(feedback),
        })
    df = pd.DataFrame(rows)
    csv_path = "/tmp/marksheet.csv"
    df.to_csv(csv_path, index=False)
    return df, csv_path


with gr.Blocks(theme=gr.themes.Soft(), css=CSS, title="MarkMate") as demo:
    gr.HTML("""
    <div class="hero">
      <span class="badge">AI MARKING ASSISTANT</span>
      <h1>MarkMate</h1>
      <p>Rubric-based answer sheet checking. Upload once, review suggested marks, download the marksheet.</p>
    </div>
    """)

    with gr.Row(equal_height=False):
        with gr.Column(scale=1, elem_classes="card"):
            gr.Markdown("### 1. Provide the marking scheme")
            key = gr.Textbox(label="Answer key", lines=5, placeholder="Paste the correct answers here...")
            rubric = gr.Textbox(label="Rubric", lines=5, placeholder="Paste per-question marking points here...")
            gr.Markdown("### 2. Upload answer sheets")
            files = gr.Files(label="PDF / image / TXT", file_count="multiple")
            check = gr.Button("Check answer sheets", variant="primary", size="lg")

        with gr.Column(scale=1, elem_classes="card"):
            gr.Markdown("### 3. Review & export")
            gr.Markdown("AI marks are suggestions. The teacher approves every final mark.")
            out = gr.Dataframe(label="Marksheet", interactive=True)
            csv = gr.File(label="Download CSV")

    with gr.Accordion("Usage notes", open=False):
        gr.Markdown("""
        - Supported: typed, printed and English handwritten answers.
        - Not supported in v1: handwritten Urdu and unclear handwriting.
        - For routine class tests only, not board exams.
        - Answer sheets are processed without permanent storage.
        """)

    check.click(fn=run, inputs=[key, rubric, files], outputs=[out, csv])

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860, ssr_mode=False)
