PY=python

crawl:
	$(PY) -m src.crawl.pds_crawler --seeds config/seeds.au.yaml --out data/raw_pdfs

partition:
	$(PY) -m src.parse.partition_pdf --in_dir data/raw_pdfs --out_dir data/interim_blocks

tables:
	$(PY) -m src.parse.table_extract --in_dir data/raw_pdfs --out_dir data/interim_blocks

weaklabel:
	$(PY) -m src.label.weak_label_rules --in_dir data/interim_blocks --out_dir data/weak_labels --schema config/labels.schema.yaml

doccano-export:
	$(PY) -m src.label.prepare_doccano --in_dir data/interim_blocks --schema config/labels.schema.yaml --out data/interim_blocks/all_doccano.jsonl

dataset:
	$(PY) -m src.train.build_dataset --labeled_dir data/labeled --schema_path config/labels.schema.yaml --out data/interim_blocks/dataset

train:
	$(PY) -m src.train.train_longformer --config config/train.config.yaml

eval:
	$(PY) -m src.train.evaluate --model_dir data/models/longformer-clause-v1 --dataset_dir data/interim_blocks/dataset --report_dir data/reports
