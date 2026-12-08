from app.core.rag_pipeline import is_greeting

for msg in ["oi", "Olá!", "Oi, boa tarde!", "oi oi", "Bom dia, tudo bem?", "E aí"]:
    assert is_greeting(msg), msg

for msg in ["", "oi, como marco consulta?", "boa tarde, onde fica o CAPS?", "oizinho preciso de ajuda", "1"]:
    assert not is_greeting(msg), msg

print("ok")
