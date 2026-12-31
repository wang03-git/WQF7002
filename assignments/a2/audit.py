"""Run a frozen MenuMate audit, one version per process. No API key required."""
from pathlib import Path
import csv, json, sys, re, hashlib, os, platform, argparse
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.dont_write_bytecode = True
MODEL = "Qwen/Qwen3-4B-Instruct-2507"
REV = "cdbee75f17c01a7cc42f958dc650907174af0554"


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def verify():
    for file, expected in json.loads(Path("lock.json").read_text())["sha256"].items():
        if digest(file) != expected:
            raise RuntimeError(f"Frozen input changed: {file}")


class LocalPlanner:
    """Reproduce zerogpu.plan on the same weights without the spaces.GPU scheduler."""
    def __init__(self):
        import torch, transformers
        from transformers import AutoTokenizer, AutoModelForCausalLM
        self.torch = torch
        device = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
        self.meta = dict(model=MODEL, revision=REV, do_sample=False, max_new_tokens=256,
                         device=device, dtype="bfloat16", torch=torch.__version__,
                         transformers=transformers.__version__, python=platform.python_version())
        from huggingface_hub import snapshot_download
        snapshot = snapshot_download(MODEL, revision=REV, allow_patterns=[
            "*.json", "*.safetensors", "*.jinja", "*.txt"])
        self.tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True)
        self.model = AutoModelForCausalLM.from_pretrained(
            snapshot, local_files_only=True, dtype=torch.bfloat16).to(device).eval()
        self.events = []
        self.record = True

    def __call__(self, messages, tools):
        text = self.tokenizer.apply_chat_template(messages, tools=tools, tokenize=False,
                                                  add_generation_prompt=True)
        x = self.tokenizer(text, return_tensors="pt", add_special_tokens=False).to(self.model.device)
        with self.torch.inference_mode():
            y = self.model.generate(**x, max_new_tokens=256, do_sample=False)
        raw = self.tokenizer.decode(y[0, x.input_ids.shape[1]:], skip_special_tokens=True)
        if self.record:
            self.events.append(dict(model_input=messages[-1]["content"], raw=raw))
        try:
            return {"tool_calls": [{"function":json.loads(b)} for b in
                                   re.findall(r"<tool_call>(.*?)</tool_call>", raw, re.S)]}
        except json.JSONDecodeError:
            return {"tool_calls":"invalid"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("version",choices=["baseline","improved"])
    parser.add_argument("--output",type=Path,default=Path("runs") / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    parser.add_argument("--ui",action="store_true")
    args = parser.parse_args()
    if args.ui:
        from improved.app import launch_local
        launch_local(args.version)
        return
    verify()
    sys.path.insert(0,str(ROOT / args.version))
    from menumate.agent import process
    planner = LocalPlanner()
    args.output.mkdir(exist_ok=True,parents=True)
    path = args.output / (args.version+".jsonl")
    meta = dict(planner.meta,version=args.version,protocol=digest("protocol.csv"),
                source={str(p):digest(p) for p in Path(args.version).rglob("*.py")})
    with path.open("x") as log, open("protocol.csv") as inputs:
        for case in csv.DictReader(inputs):
            for arm,key in zip("AB",["Input","Paired input"]):
                if not case[key]:
                    continue
                planner.events.clear()
                answer,traces = process(case[key],planner=planner)
                record = dict(id=case["ID"],arm=arm,input=case[key],events=planner.events,
                              answer=answer,traces=traces,utc=datetime.now(timezone.utc).isoformat(),meta=meta)
                print(json.dumps(record,ensure_ascii=False),file=log,flush=True)
                print(case["ID"],arm,answer[:95],flush=True)
    verify()


if __name__ == "__main__":
    main()
