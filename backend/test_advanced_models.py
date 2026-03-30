from sentence_transformers import SentenceTransformer, util, CrossEncoder
from transformers import pipeline
import torch

def test_models():
    print("--- Testing Advanced Models ---")
    
    # 1. Test Bi-Encoder
    print("\n1. Testing Bi-Encoder (BGE)...")
    model = SentenceTransformer('BAAI/bge-small-en-v1.5')
    emb1 = model.encode("Python developer")
    emb2 = model.encode("Looking for a programmer")
    sim = util.cos_sim(emb1, emb2)
    print(f"Similarity Score: {sim.item():.4f}")

    # 2. Test Cross-Encoder
    print("\n2. Testing Cross-Encoder (MS-Marco)...")
    cross_encoder = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
    score = cross_encoder.predict(["Python developer", "Looking for a programmer"])
    print(f"Cross-Encoder Score: {score:.4f}")

    # 3. Test Local LLM (SmolLM2)
    print("\n3. Testing Local LLM (SmolLM2-Instruct)...")
    try:
        qg_pipe = pipeline("text-generation", model="HuggingFaceTB/SmolLM2-1.7B-Instruct", device_map="auto", torch_dtype=torch.bfloat16)
        messages = [
            {"role": "system", "content": "You are a professional hiring manager."},
            {"role": "user", "content": "Ask a technical question about React Hooks."}
        ]
        prompt = qg_pipe.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        res = qg_pipe(prompt, max_new_tokens=50)
        print(f"Generated Question: {res[0]['generated_text'].split('<|im_start|>assistant')[-1].strip()}")
    except Exception as e:
        print(f"Local LLM Test failed (likely due to hardware/memory): {e}")

if __name__ == "__main__":
    test_models()
