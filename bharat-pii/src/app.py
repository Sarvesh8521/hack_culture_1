"""Redaction API.  uvicorn app:app --app-dir src"""
import os
from fastapi import FastAPI
from pydantic import BaseModel
from pii import make_prompt, parse, regex_extract

app = FastAPI(title="BharatPII redaction API")
ADAPTER = os.getenv("ADAPTER_DIR")
if ADAPTER:
    from transformers import AutoModelForImageTextToText, AutoTokenizer
    from peft import PeftModel
    tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-4B")
    model = PeftModel.from_pretrained(AutoModelForImageTextToText.from_pretrained("Qwen/Qwen3.5-4B"), ADAPTER).eval()

class Req(BaseModel):
    text: str

def extract(text):
    if not ADAPTER: return regex_extract(text), "regex"
    x = tok.apply_chat_template([{"role":"user","content":make_prompt(text)}], add_generation_prompt=True,
                                enable_thinking=False, return_tensors="pt", return_dict=True)
    y = model.generate(**x, max_new_tokens=256, do_sample=False)
    found = parse(tok.decode(y[0, x["input_ids"].shape[1]:], skip_special_tokens=True))
    return (regex_extract(text), "regex-fallback") if found is None else (found, "model")

@app.post("/redact")
def redact(req: Req):
    found, engine = extract(req.text)
    out = req.text
    for t, v in sorted(found, key=lambda e: -len(e[1])):
        if v: out = out.replace(v, f"[{t}]")
    return {"redacted": out, "entities": [{"type":t,"value":v} for t,v in sorted(found)], "engine": engine}
