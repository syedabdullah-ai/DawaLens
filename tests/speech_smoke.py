"""Real offline speech round trip with a test-only fictional record."""
from test_local import client, consent, audio, patch, rag, voice
fixture=rag.label("00000-000","Silver Kite","Blue Moon","fictional shape","Example","2000-01-01",1,"fiction")
with patch.object(rag,"LABELS",[fixture]):
    response=client.post("/voice/speak",headers=consent,json={"text":fixture["code"]})
    assert response.status_code==200,response.status_code
    print("Piper bytes",len(response.content),flush=True)
    result=client.post("/voice/transcribe",headers=audio,content=response.content)
    print(result.status_code,result.json(),voice.load()[0])
    assert result.status_code==200 and "silver kite" in result.json()["text"].casefold()
