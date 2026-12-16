"""usage: pipeline.py prepare | merge <adaptive_data_export.csv> | train [file] | download <run_id>"""
import csv, random, sys, tarfile
from pii import parse, regex_extract, INSTRUCTION

def read(p): return list(csv.DictReader(open(p, encoding="utf-8")))
def write(p, rows):
    with open(p,"w",newline="",encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["prompt","completion"], extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    print(p, len(rows))

cmd = sys.argv[1]
if cmd == "prepare":            # small slice for Adaptive Data, to save credits
    write("data/adapt_input.csv", random.Random(1).sample(read("data/train.csv"), 500))
elif cmd == "merge":            # keep only adapted rows whose labels are still exact
    kept, rows = [], read(sys.argv[2])
    for r in rows:
        p = r.get("enhanced_prompt") or r.get("prompt") or ""
        c = r.get("enhanced_completion") or r.get("completion") or ""
        gold = parse(c)
        if gold is None: continue
        text = p.split("Text: ")[-1]
        labelled = {v for _, v in gold}
        if all(v in text for v in labelled) and all(v in labelled for t, v in regex_extract(text) if t not in ("AADHAAR","BANK_ACCOUNT","PHONE")):
            kept.append({"prompt": p if p.startswith(INSTRUCTION[:30]) else INSTRUCTION + text, "completion": c})
    print(f"Adaptive Data rows kept: {len(kept)}/{len(rows)}  <- put this in the model card")
    write("data/train_final.csv", read("data/train.csv") + kept)
else:
    from adaption import Adaption   # needs ADAPTION_API_KEY
    client = Adaption()
    if cmd == "train":
        path = sys.argv[2] if len(sys.argv) > 2 else "data/train_final.csv"
        ds = client.datasets.upload_file(path, processing_mode="raw",
                                         column_mapping={"prompt":"prompt","completion":"completion"})
        client.datasets.wait_for_completion(ds.dataset_id)
        run = client.autoscientist.create(dataset_id=ds.dataset_id, model="Qwen/Qwen3.5-0.8B")
        print("run id:", run.id)
        run = client.autoscientist.wait_for_completion(run.id)
        print(run.status, run.best_win_rate, getattr(run, "error", None))
    elif cmd == "download":
        with client.autoscientist.with_streaming_response.download(sys.argv[2]) as r:
            r.stream_to_file("checkpoint.tgz")
        tarfile.open("checkpoint.tgz").extractall("checkpoint")
        print("extracted to checkpoint/")
