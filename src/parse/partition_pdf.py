
import json, uuid, argparse
from pathlib import Path
from unstructured.partition.pdf import partition_pdf
import pdfplumber

def to_block(e, doc_id, page_number):
    t = type(e).__name__
    header_level = getattr(getattr(e, "metadata", None), "category_depth", None)
    return {"doc_id": doc_id, "block_id": str(uuid.uuid4()), "page": page_number, "type": t, "header_level": header_level, "text": str(e)}

def extract_tables(pdf_path):
    blocks = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            try:
                for table in page.extract_tables() or []:
                    txt = "\n".join([", ".join([c or "" for c in row]) for row in table])
                    blocks.append({"doc_id": pdf_path.stem, "block_id": str(uuid.uuid4()), "page": i, "type": "Table", "header_level": None, "text": txt})
            except Exception:
                continue
    return blocks

def process_pdf(pdf_path: Path, out_dir: Path):
    doc_id = pdf_path.stem
    els = partition_pdf(filename=str(pdf_path), strategy="hi_res", infer_table_structure=False)
    blocks = []
    page_map = {}
    for e in els:
        page = getattr(getattr(e, "metadata", None), "page_number", 1) or 1
        page_map.setdefault(page, []).append(e)
    for p, es in page_map.items():
        for e in es:
            blocks.append(to_block(e, doc_id, p))
    blocks.extend(extract_tables(pdf_path))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{doc_id}.jsonl"
    with out_path.open("w", encoding="utf-8") as f:
        for b in blocks:
            f.write(json.dumps(b, ensure_ascii=False) + "\n")
    return out_path

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_dir", required=True)
    ap.add_argument("--out_dir", required=True)
    args = ap.parse_args()
    in_dir, out_dir = Path(args.in_dir), Path(args.out_dir)
    for pdf in in_dir.glob("*.pdf"):
        process_pdf(pdf, out_dir)
