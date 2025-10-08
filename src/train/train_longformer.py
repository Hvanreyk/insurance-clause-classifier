
import yaml, argparse, numpy as np
from datasets import load_from_disk
from transformers import AutoTokenizer, AutoModelForSequenceClassification, DataCollatorWithPadding, TrainingArguments, Trainer
import evaluate
from pathlib import Path

def compute_metrics(eval_pred):
    metric_f1 = evaluate.load("f1")
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    out = metric_f1.compute(predictions=preds, references=labels, average="macro")
    return {"macro_f1": out["f1"]}

def main(cfg_path):
    cfg = yaml.safe_load(open(cfg_path))
    ds = load_from_disk(cfg["paths"]["dataset_dir"])
    tokenizer = AutoTokenizer.from_pretrained(cfg["model_name"])
    def tok(batch):
        return tokenizer(batch["text"], truncation=True, max_length=cfg["max_length"])
    ds = ds.map(tok, batched=True, remove_columns=["text"])
    model = AutoModelForSequenceClassification.from_pretrained(
        cfg["model_name"], num_labels=len(yaml.safe_load(open(cfg["paths"]["label_schema"]))["labels"])
    )
    collator = DataCollatorWithPadding(tokenizer=tokenizer)
    args = TrainingArguments(
        output_dir=cfg["paths"]["model_out"],
        per_device_train_batch_size=cfg["batch_size"],
        per_device_eval_batch_size=cfg["batch_size"],
        gradient_accumulation_steps=cfg["grad_accum_steps"],
        num_train_epochs=cfg["num_epochs"],
        learning_rate=cfg["learning_rate"],
        warmup_ratio=cfg["warmup_ratio"],
        weight_decay=cfg["weight_decay"],
        evaluation_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="macro_f1",
        report_to="none",
        seed=cfg["seed"]
    )
    trainer = Trainer(
        model=model, args=args, 
        train_dataset=ds["train"], eval_dataset=ds["validation"],
        tokenizer=tokenizer, data_collator=collator,
        compute_metrics=compute_metrics
    )
    trainer.train()
    trainer.evaluate(ds["test"])
    Path(cfg["paths"]["model_out"]).mkdir(parents=True, exist_ok=True)
    model.save_pretrained(cfg["paths"]["model_out"])
    tokenizer.save_pretrained(cfg["paths"]["model_out"])

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    main(args.config)
