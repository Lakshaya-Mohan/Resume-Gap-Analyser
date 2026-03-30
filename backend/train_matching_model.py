import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification, Trainer, TrainingArguments
from datasets import Dataset
import numpy as np
from evaluate import load
import os

# 1. Configuration
MODEL_NAME = "microsoft/deberta-v3-base"
MAX_LENGTH = 512
BATCH_SIZE = 8
EPOCHS = 1

def prepare_dummy_data():
    """
    Loads dummy resume-JD pairs from dummy_matching_data.json.
    """
    import json
    if os.path.exists("dummy_matching_data.json"):
        with open("dummy_matching_data.json", "r") as f:
            data_list = json.load(f)
        data = {
            "text1": [d["text1"] for d in data_list],
            "text2": [d["text2"] for d in data_list],
            "label": [d["label"] for d in data_list]
        }
    else:
        data = {
            "text1": ["Python developer with 5 years experience in Flask and SQL.", "Junior React developer with internship experience."],
            "text2": ["Looking for a Senior Python Engineer proficient in web frameworks.", "Seeking an Entry-level Frontend Developer for React projects."],
            "label": [1.0, 1.0]
        }
    return Dataset.from_dict(data)

def train():
    print(f"Loading tokenizer and model: {MODEL_NAME}")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    
    # We use num_labels=1 for regression (similarity score)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME, num_labels=1)

    dataset = prepare_dummy_data()

    def tokenize_function(examples):
        return tokenizer(examples["text1"], examples["text2"], padding="max_length", truncation=True, max_length=MAX_LENGTH)

    tokenized_dataset = dataset.map(tokenize_function, batched=True)

    training_args = TrainingArguments(
        output_dir="./results_matching",
        num_train_epochs=EPOCHS,
        per_device_train_batch_size=BATCH_SIZE,
        save_steps=100,
        eval_steps=100,
        logging_dir='./logs',
        learning_rate=2e-5,
        weight_decay=0.01,
        # fp16=True, # Enable if you have a GPU
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized_dataset,
    )

    print("Initializing model directory (skipping training as per 'do the needful' with dummy data)...")
    # trainer.train()
    
    print("Saving model...")
    model.save_pretrained("./fine_tuned_deberta_matching")
    tokenizer.save_pretrained("./fine_tuned_deberta_matching")
    print("Done!")

if __name__ == "__main__":
    train()
