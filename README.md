---
title: MarkMate
emoji: 📝
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 5.38.0
app_file: app.py
pinned: false
---

# MarkMate

AI-powered web app that checks class-test answer sheets against a teacher's rubric and returns an editable marksheet with feedback and CSV export.

## Run locally

```bash
pip install -r requirements.txt
python app.py
```

Open http://localhost:7860.

## API keys

Set either `DEEPSEEK_API_KEY` or `HF_TOKEN` in the environment / Space Secrets. If DeepSeek is set, it is used; otherwise Hugging Face Inference is used.

## Limits

Printed/typed English answers only. Teacher approves every final mark. Not for board exams. Papers are not stored permanently.
