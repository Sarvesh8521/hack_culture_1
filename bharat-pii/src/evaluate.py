"""usage (Kaggle GPU): python src/evaluate.py <adapter_dir>   -> results.json"""
import csv, json, sys, torch
from transformers import AutoModelForImageTextToText, AutoTokenizer
from peft import PeftModel
from pii import parse, score, regex_extract

BASE = "Qwen/Qwen3.5-4B"
rows = list(csv.DictReader(open("data/test.csv", encoding="utf-8")))
gold = [parse(r["completion"]) for r in rows]
tok = AutoTokenizer.from_pretrained(BASE); tok.padding_side = "left"
model = AutoModelForImageTextToText.from_pretrained(BASE, dtype="auto", device_map="auto").eval()

def run(m):
    out = []
    for i in range(0, len(rows), 16):
        chats = [tok.apply_chat_template([{"role":"user","content":r["prompt"]}], tokenize=False,
                 add_generation_prompt=True, enable_thinking=False) for r in rows[i:i+16]]
        x = tok(chats, return_tensors="pt", padding=True, add_special_tokens=False).to(m.device)
        with torch.no_grad(): y = m.generate(**x, max_new_tokens=256, do_sample=False)
        out += tok.batch_decode(y[:, x["input_ids"].shape[1]:], skip_special_tokens=True)
        print(i + len(chats), end=" ", flush=True)
    return out

base_out = run(model)
tuned = PeftModel.from_pretrained(model, sys.argv[1]).eval()
b = [p for n, p in tuned.named_parameters() if "lora_B" in n]
dead = sum(not bool(p.any()) for p in b)
print("LoRA layers:", len(b), "not loaded:", dead)
if not b or dead > 0.05 * len(b): sys.exit("Adapter did not load correctly")
tuned_out = run(tuned)
if base_out == tuned_out: sys.exit("Adapter had NO effect: it did not load. Do not report these numbers.")
res = {"regex": score(gold, [regex_extract(r["text"]) for r in rows]),
       "base": score(gold, [parse(o) for o in base_out]),
       "tuned": score(gold, [parse(o) for o in tuned_out])}
json.dump(res, open("results.json","w"), indent=2)
json.dump([{"text":r["text"],"gold":r["completion"],"base":b,"tuned":t} for r,b,t in zip(rows,base_out,tuned_out)],
          open("predictions.json","w"), ensure_ascii=False, indent=1)
for k,v in res.items(): print("\n", k, {m: v[m] for m in ("f1","precision","recall","exact_match","valid_json")})
