#!/usr/bin/env bash
set -euo pipefail
echo "[1/6] Installing deps..."
pip install -r requirements.txt
echo "[2/6] Crawling seeds..."
python -m src.crawl.pds_crawler --seeds config/seeds.au.yaml --out data/raw_pdfs || true
echo "[3/6] Partition PDFs..."
python -m src.parse.partition_pdf --in_dir data/raw_pdfs --out_dir data/interim_blocks || true
echo "[4/6] Prepare Doccano export..."
python -m src.label.prepare_doccano --in_dir data/interim_blocks --schema config/labels.schema.yaml --out data/interim_blocks/all_doccano.jsonl || true
echo "[5/6] Build dataset (requires labeled JSONL in data/labeled)..."
if [ -d "data/labeled" ] && [ "$(ls -1 data/labeled/*.jsonl 2>/dev/null | wc -l)" -gt 0 ]; then
  python -m src.train.build_dataset --labeled_dir data/labeled --schema_path config/labels.schema.yaml --out data/interim_blocks/dataset
  echo "[6/6] Train..."
  python -m src.train.train_longformer --config config/train.config.yaml || true
  python -m src.train.evaluate --model_dir data/models/longformer-clause-v1 --dataset_dir data/interim_blocks/dataset --report_dir data/reports || true
else
  echo "No labeled data found in data/labeled/*.jsonl. Skipping training."
fi
echo "Done."
