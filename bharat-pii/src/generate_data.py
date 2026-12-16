"""Synthetic, exactly-labelled Indian PII data. No real personal data is used."""
import csv, json, random, string, sys
from pii import make_prompt, parse, score, regex_extract

R = random.Random(42)
D = string.digits; U = string.ascii_uppercase
def pick(a, n): return "".join(R.choice(a) for _ in range(n))

FIRST = "Aarav Priya Rohan Sneha Imran Kavita Harpreet Joseph Lakshmi Arjun Fatima Vikram Ananya Suresh Meera Rahul Divya Manoj Zoya Nikhil Pooja Gurdeep Revathi Debasish".split()
LAST = "Sharma Patil Khan Iyer Reddy Gupta Kaur Mathew Nair Das Joshi Verma Singh Banerjee Shaikh Kulkarni Yadav Menon Chauhan Bose".split()

# Verhoeff: every generated Aadhaar has a WRONG check digit, so it cannot be a real one.
_d=[[0,1,2,3,4,5,6,7,8,9],[1,2,3,4,0,6,7,8,9,5],[2,3,4,0,1,7,8,9,5,6],[3,4,0,1,2,8,9,5,6,7],[4,0,1,2,3,9,5,6,7,8],[5,9,8,7,6,0,4,3,2,1],[6,5,9,8,7,1,0,4,3,2],[7,6,5,9,8,2,1,0,4,3],[8,7,6,5,9,3,2,1,0,4],[9,8,7,6,5,4,3,2,1,0]]
_p=[[0,1,2,3,4,5,6,7,8,9],[1,5,7,6,2,8,3,0,9,4],[5,8,0,3,7,9,6,1,4,2],[8,9,1,6,0,4,3,5,2,7],[9,4,5,3,1,2,6,8,7,0],[4,2,8,6,5,7,3,9,0,1],[2,7,9,3,8,0,6,4,1,5],[7,0,4,6,9,1,3,2,5,8]]
def verhoeff_ok(n):
    c=0
    for i,x in enumerate(reversed(n)): c=_d[c][_p[i%8][int(x)]]
    return c==0
def aadhaar():
    while True:
        n = R.choice("23456789")+pick(D,11)
        if not verhoeff_ok(n):
            s = R.choice([" ","-",""]); return s.join([n[:4],n[4:8],n[8:]])
def name(): return f"{R.choice(FIRST)} {R.choice(LAST)}"
def phone():
    a,b = R.choice("6789")+pick(D,4), pick(D,5)
    return R.choice(["", "+91 ", "+91-"]) + a + R.choice(["", " "]) + b
def handle(): return R.choice(FIRST).lower()+R.choice(["",".","_"])+R.choice([R.choice(LAST).lower(), pick(D,3)])
GEN = {
 "PERSON_NAME": name, "AADHAAR": aadhaar, "PHONE": phone,
 "PAN": lambda: pick(U,3)+"P"+pick(U,1)+pick(D,4)+pick(U,1),
 "EMAIL": lambda: handle()+"@"+R.choice(["example.com","example.in","mail.example.org"]),
 "UPI_ID": lambda: R.choice([handle(), R.choice("6789")+pick(D,9)])+"@"+R.choice("okaxis oksbi okhdfcbank okicici ybl paytm ibl upi".split()),
 "IFSC": lambda: R.choice("HDFC SBIN ICIC UTIB PUNB KKBK BARB".split())+"0"+pick(D,6),
 "BANK_ACCOUNT": lambda: R.choice("123459")+pick(D,R.randint(10,15)),
 "VOTER_ID": lambda: pick(U,3)+pick(D,7),
 "VEHICLE_REG": lambda: R.choice([" ","-",""]).join([R.choice("MH DL KA TN GJ UP HR PB WB RJ".split()),pick(D,2),pick(U,2),pick(D,4)]),
}

# Held-out split: TEST phrasings never appear in TRAIN.
TRAIN = {
 "PERSON_NAME":["My name is {}.","Mera naam {} hai.","Customer {} called today.","{} ne complaint raise ki hai.","मेरा नाम {} है।","Regards, {}"],
 "AADHAAR":["My Aadhaar is {}.","Aadhaar number {} se KYC karna hai.","UIDAI ref on file: {}","मेरा आधार {} है।","KYC doc: aadhar {}"],
 "PAN":["PAN: {}","mera PAN {} hai","Please update my PAN to {}.","Form 16 shows PAN {}."],
 "PHONE":["Call me on {}.","mobile no {} pe OTP bhejo","Alternate contact: {}","मुझे {} पर कॉल करें।"],
 "EMAIL":["Mail the invoice to {}.","email id {} hai","Login ID: {}"],
 "UPI_ID":["Refund to my UPI {}.","{} pe paise bhej do","GPay id: {}"],
 "IFSC":["IFSC {}","branch ka IFSC code {} hai","NEFT needs IFSC: {}"],
 "BANK_ACCOUNT":["A/c no {}.","account number {} mein salary aati hai","Debit account: {}"],
 "VOTER_ID":["Voter ID {}","EPIC no {} attach kiya hai","My election card is {}."],
 "VEHICLE_REG":["Vehicle {} was parked outside.","gaadi number {} hai","Insurance claim for {}."],
}
TEST = {
 "PERSON_NAME":["The policy holder is {}.","{} ji ka refund pending hai.","नामांकित व्यक्ति: {}"],
 "AADHAAR":["They asked for UID, so I shared {}.","{} mera adhaar wala number hai"],
 "PAN":["TDS was deducted against {} this year.","{} is linked with my demat, check karo"],
 "PHONE":["WhatsApp karna {} par","Delivery boy can reach us at {}"],
 "EMAIL":["CC {} on the reply.","{} par statement forward karo"],
 "UPI_ID":["Collect request came from {}.","mera paytm wala handle {} hai"],
 "IFSC":["Cheque leaf shows {} as the branch code."],
 "BANK_ACCOUNT":["EMI auto-debits from {} monthly.","{} khate se paisa kat gaya"],
 "VOTER_ID":["Address proof submitted: election card {}"],
 "VEHICLE_REG":["FASTag for {} is not working."],
}
def order(): return pick(D,12)
NEG_TRAIN = [lambda: f"Order ID {order()} is delayed.", lambda: f"Ticket #{pick(D,8)} is still open.",
  lambda: f"Amount Rs {R.randint(100,99999)} debit hua.", lambda: f"Tracking number {order()} not updating.",
  lambda: f"GST invoice INV-{pick(D,10)} attached.", lambda: f"Txn ref {pick(D,12)} failed."]
NEG_TEST = [lambda: f"Parcel AWB {order()} hub pe atka hai.", lambda: f"Complaint reference {order()} from last week.",
  lambda: f"Product SKU {pick(U,3)}-{pick(D,7)} out of stock."]
FILL = ["Please help.","Jaldi karo.","कृपया मदद करें।","Thanks.","Kal tak chahiye."]

def example(bank, neg):
    parts, gold = [], []
    types = R.sample(list(GEN), R.choice([0,1,1,2,2,3,4]))
    for t in types:
        v = GEN[t](); parts.append(R.choice(bank[t]).format(v)); gold.append({"type":t,"value":v})
    if not types or R.random() < .5: parts.append(R.choice(neg)())
    if R.random() < .4: parts.append(R.choice(FILL))
    R.shuffle(parts)
    return " ".join(parts), gold

def build(n, bank, neg, seen):
    rows = []
    while len(rows) < n:
        text, gold = example(bank, neg)
        if text in seen: continue
        seen.add(text)
        rows.append({"text":text, "prompt":make_prompt(text),
                     "completion":json.dumps({"entities":gold}, ensure_ascii=False)})
    return rows

if __name__ == "__main__":
    seen = set()
    for split, n, bank, neg in [("train",3000,TRAIN,NEG_TRAIN),("dev",200,TRAIN,NEG_TRAIN),("test",500,TEST,NEG_TEST)]:
        rows = build(n, bank, neg, seen)
        for r in rows:
            gold = parse(r["completion"])
            assert gold is not None and all(v in r["text"] for _,v in gold)
        with open(f"data/{split}.csv","w",newline="",encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["text","prompt","completion"]); w.writeheader(); w.writerows(rows)
        if split == "test":
            print("regex baseline:", json.dumps(score([parse(r["completion"]) for r in rows],
                  [regex_extract(r["text"]) for r in rows])))
    print("ok")
