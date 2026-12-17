---
base_model: Qwen/Qwen3.5-4B
library_name: peft
license: apache-2.0
language: [en, hi]
tags: [pii, dpdp, redaction, adaption, autoscientist]
---
# BharatPII: on-premise PII detection for Indian text

A 4B model that finds Aadhaar, PAN, UPI, phone, bank and other identifiers in English, Hinglish and Hindi text, so teams can redact data before it reaches logs, analytics or a third-party LLM. Built for the Adaptive Intelligence Challenge. Most DPDP Act duties apply from 13 May 2027.

## Results (500 held-out rows, phrasings never seen in training)
{{RESULTS}}

## Data
3,000 train / 200 dev / 500 test, fully synthetic with exact labels. Every Aadhaar has an invalid Verhoeff check digit. Hard negatives (order IDs, AWB and ticket numbers) look like identifiers but are not.

## Adaption workflow
- Adaptive Data: ADAPTED_ROWS_KEPT = 500 adapted rows passed label checks and were added to training.
- AutoScientist: run RUN_ID = e0ce263c-c42c-4005-9377-41dd9c533896, win rate WIN_RATE.
- Visualize: VISUALIZE_FINDING

## Reproduce
    pip install -r requirements.txt
    python src/generate_data.py
    python src/pipeline.py prepare                 # upload data/adapt_input.csv to Adaptive Data
    python src/pipeline.py merge <export.csv>
    python src/pipeline.py train
    python src/pipeline.py download <run_id>
    python src/evaluate.py checkpoint/<adapter_dir>
    ADAPTER_DIR=checkpoint/<adapter_dir> uvicorn app:app --app-dir src

## Limitations
Synthetic, templated data: real tickets and chats are messier, so measure on your own data before relying on it. Ten entity types only. Not a compliance guarantee.

## Credits
Base model Qwen3.5-4B. Data tooling and training: Adaption Adaptive Data and AutoScientist. Code written with AI assistance.

## Intended use
Pre-redaction filter with human review. Not for surveillance or for collecting personal data.
