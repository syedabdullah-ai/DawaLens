"""Offline synthetic diagnostics only. No user input and no production inference."""
import requests

CASES = [
    ("Silver Kite. Colour blue.", "colour", "blue"),
    ("Silver Kite. Colour blue.", "shape", "unknown"),
    ("Silver Kite. Colour blue. Gold Owl. Colour red.", "Silver Kite colour", "blue"),
]

def evaluate():
    with requests.Session() as session:
        session.trust_env = False
        for record,field,expected in CASES:
            response = session.post("http://127.0.0.1:11434/api/generate",
                json={"model":"qwen2.5:3b", "stream":False, "options":{"temperature":0,"num_predict":12},
                      "prompt":f"Fictional records: {record} Return only the {field} in one word. If absent return unknown."},
                timeout=120,allow_redirects=False)
            response.raise_for_status()
            actual=response.json()["response"].strip().casefold()
            print(field, repr(actual), "PASS" if actual==expected else "FAIL")

if __name__=="__main__":
    evaluate()
