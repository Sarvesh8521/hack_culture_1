"""Shared task definition, scorer and regex baseline."""
import json, re

TYPES = ["PERSON_NAME","AADHAAR","PAN","PHONE","EMAIL","UPI_ID","IFSC","BANK_ACCOUNT","VOTER_ID","VEHICLE_REG"]
INSTRUCTION = ('Extract all personal data from the text. Reply with JSON only: '
 '{"entities":[{"type":T,"value":V}]}. T is one of ' + ", ".join(TYPES) +
 '. Copy V exactly from the text. Order IDs, ticket numbers, tracking numbers, '
 'GST invoice numbers and amounts are not personal data.\n\nText: ')

def make_prompt(text): return INSTRUCTION + text

def parse(output):
    """Return set of (type, value); None if the output is not valid JSON."""
    output = re.sub(r"<think>.*?</think>", "", output, flags=re.S)
    m = re.search(r"\{.*\}", output, flags=re.S)
    if not m: return None
    try:
        return {(e["type"], e["value"]) for e in json.loads(m.group())["entities"]}
    except Exception:
        return None

def score(golds, preds):
    tp = fp = fn = exact = valid = 0
    per = {t: [0,0,0] for t in TYPES}
    for g, p in zip(golds, preds):
        valid += p is not None
        p = p or set()
        exact += g == p
        tp += len(g & p); fp += len(p - g); fn += len(g - p)
        for i, s in enumerate((g & p, p - g, g - p)):
            for t, _ in s:
                if t in per: per[t][i] += 1
    f1 = lambda a,b,c: round(2*a/(2*a+b+c), 4) if a else 0.0
    n = len(golds)
    return {"n": n, "precision": round(tp/(tp+fp),4) if tp+fp else 0.0,
            "recall": round(tp/(tp+fn),4) if tp+fn else 0.0, "f1": f1(tp,fp,fn),
            "exact_match": round(exact/n,4), "valid_json": round(valid/n,4),
            "per_type_f1": {t: f1(*v) for t,v in per.items()}}

REGEX = [("EMAIL", r"[\w.+-]+@[\w-]+\.[a-z.]*[a-z]"),
 ("UPI_ID", r"[\w.-]+@(?:okaxis|oksbi|okhdfcbank|okicici|ybl|paytm|ibl|upi)\b"),
 ("PAN", r"\b[A-Z]{5}\d{4}[A-Z]\b"), ("IFSC", r"\b[A-Z]{4}0[A-Z0-9]{6}\b"),
 ("VOTER_ID", r"\b[A-Z]{3}\d{7}\b"),
 ("VEHICLE_REG", r"\b[A-Z]{2}[ -]?\d{2}[ -]?[A-Z]{1,2}[ -]?\d{4}\b"),
 ("AADHAAR", r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)"),
 ("PHONE", r"(?<![\w])(?:\+91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?!\d)"),
 ("BANK_ACCOUNT", r"(?<!\d)\d{11,16}(?!\d)")]

def regex_extract(text):
    found, spans = set(), []
    for t, pat in REGEX:
        for m in re.finditer(pat, text):
            if any(m.start() < e and s < m.end() for s, e in spans): continue
            spans.append(m.span()); found.add((t, m.group()))
    return found
