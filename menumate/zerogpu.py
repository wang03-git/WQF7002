"""Tool planner for the public Hugging Face ZeroGPU deployment."""
import json
import re

import spaces
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL = "Qwen/Qwen3-4B-Instruct-2507"
REVISION = "cdbee75f17c01a7cc42f958dc650907174af0554"
tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
model = AutoModelForCausalLM.from_pretrained(
    MODEL, revision=REVISION, torch_dtype=torch.bfloat16
).to("cuda").eval()


@spaces.GPU(duration=30)
def generate(prompt):
    inputs = tokenizer(prompt, return_tensors="pt", add_special_tokens=False).to("cuda")
    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=256, do_sample=False)
    return tokenizer.decode(output[0, inputs.input_ids.shape[1]:], skip_special_tokens=True)


def plan(messages, tools):
    prompt = tokenizer.apply_chat_template(
        messages, tools=tools, tokenize=False, add_generation_prompt=True
    )
    response = generate(prompt)
    calls = []
    for block in re.findall(r"<tool_call>(.*?)</tool_call>", response, re.S):
        try:
            calls.append({"function": json.loads(block)})
        except json.JSONDecodeError:
            return {"tool_calls": "invalid"}
    return {"tool_calls": calls}
