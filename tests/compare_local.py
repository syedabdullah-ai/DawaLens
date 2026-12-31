"""Fixed synthetic benchmark, with no raw queries or cloud inference."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
from llm import CASES
import requests

def answers(prompt):
    if sys.argv[1]=="old":
        r=session.post("http://127.0.0.1:11434/api/generate",
            json={"model":"qwen2.5:3b","prompt":prompt,"stream":False,
                  "options":{"temperature":0,"num_predict":12}},allow_redirects=False,timeout=150)
        r.raise_for_status()
        return r.json()["response"]
    inputs=tokenizer.apply_chat_template([{"role":"user","content":prompt}],
        add_generation_prompt=True,enable_thinking=False,return_tensors="pt",return_dict=True)
    output=model.generate(**inputs,do_sample=False,max_new_tokens=12)
    return tokenizer.decode(output[0,inputs.input_ids.shape[1]:],skip_special_tokens=True)

if __name__=="__main__":
    session=requests.Session()
    session.trust_env=False
    if sys.argv[1]=="new":
        from transformers import AutoTokenizer, AutoModelForCausalLM
        path=Path(__file__).resolve().parents[1]/"backend/models/qwen3"
        tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
        model=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,trust_remote_code=False,
            use_safetensors=True,dtype="auto").eval()
    elif sys.argv[1]!="old":
        raise ValueError("old or new")
    cases=CASES+[
        ("Copper Tree. Shape cube.","shape","cube"),
        ("Copper Tree. Shape cube.","colour","unknown"),
        ("Sun Fox. Colour green. Night Fox. Colour yellow.","Night Fox colour","yellow")]
    passed=0
    for record,field,expected in cases:
        prompt=f"Fictional records: {record} Return only the {field} in one word. If absent return unknown."
        if "structured" in sys.argv:
            prompt=("Read these fictional catalogue entries. Extract the requested attribute. "
                    "An attribute is followed by its value. For example, Material wood. means wood. "
                    "Match the named object if specified. Output one lowercase word, or unknown if missing.\n"
                    f"Entries: {record}\nAttribute: {field}\nValue:")
        actual=answers(prompt).strip().casefold()
        passed+=actual==expected
        print(field,repr(actual),expected,flush=True)
    print("Exact",passed,"/",len(cases))
