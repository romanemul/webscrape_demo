import logging
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
import os

class LLMAIScraper():
    def __init__(self, structure):

        logging.basicConfig(level=logging.DEBUG)
        logging.getLogger("transformers").setLevel(logging.DEBUG)
        logging.getLogger("urllib3").setLevel(logging.DEBUG)

        os.environ["HF_HUB_OFFLINE"] = "1"
        tokenizer = AutoTokenizer.from_pretrained("deepseek-ai/DeepSeek-R1-Distill-Qwen-7B", trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained("deepseek-ai/DeepSeek-R1-Distill-Qwen-7B", force_download=False, trust_remote_code=True, torch_dtype=torch.bfloat16).cuda()
        input_text = "#how can i create AI agent in python ?"
        inputs = tokenizer(input_text, return_tensors="pt").to(model.device)
        outputs = model.generate(**inputs, max_length=1024)
        print(tokenizer.decode(outputs[0], skip_special_tokens=True))