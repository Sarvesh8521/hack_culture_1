"""usage: publish.py <hf_user> <kaggle_user>   (needs HF_TOKEN and Kaggle credentials)"""
import json, shutil, sys, pathlib
from huggingface_hub import HfApi
import kagglehub

hf, kg = sys.argv[1], sys.argv[2]
res = json.load(open("results.json"))
table = "| System | F1 | Precision | Recall | Exact match | Valid JSON |\n|---|---|---|---|---|---|\n" + "".join(
    f"| {n} | {r['f1']} | {r['precision']} | {r['recall']} | {r['exact_match']} | {r['valid_json']} |\n"
    for n, r in [("Regex rules", res["regex"]), ("Base Qwen3.5-0.8B", res["base"]), ("BharatPII (tuned)", res["tuned"])])
for f in ("README.md", "MODEL_CARD.md"):
    p = pathlib.Path(f); p.write_text(p.read_text(encoding="utf-8").replace("{{RESULTS}}", table), encoding="utf-8")
out = pathlib.Path("release"); shutil.copytree("checkpoint", out, dirs_exist_ok=True)
for f in out.rglob("README.md"): f.unlink()
adapter = next(out.rglob("adapter_config.json")).parent
shutil.copy("MODEL_CARD.md", adapter/"README.md"); shutil.copy("results.json", adapter)
api = HfApi()
api.create_repo(f"{hf}/bharat-pii-qwen3.5-0.8b", exist_ok=True)
api.upload_folder(repo_id=f"{hf}/bharat-pii-qwen3.5-0.8b", folder_path=str(adapter))
api.create_repo(f"{hf}/bharat-pii-dataset", repo_type="dataset", exist_ok=True)
api.upload_folder(repo_id=f"{hf}/bharat-pii-dataset", repo_type="dataset", folder_path="data")
kagglehub.model_upload(f"{kg}/bharat-pii/transformers/qwen3.5-0.8b-lora", str(adapter), license_name="Apache 2.0")
print(f"https://huggingface.co/{hf}/bharat-pii-qwen3.5-0.8b\nhttps://www.kaggle.com/models/{kg}/bharat-pii")
