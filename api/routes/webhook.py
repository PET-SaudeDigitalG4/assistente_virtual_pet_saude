import os
import threading
from collections import defaultdict

import requests
from fastapi import APIRouter, BackgroundTasks, Request
from fastapi.responses import JSONResponse

from api.db.database import SessionLocal
from api.services.chat_service import ChatService

router = APIRouter()

EVOLUTION_URL = os.getenv("EVOLUTION_URL", "http://localhost:8080")
INSTANCE = os.getenv("EVOLUTION_INSTANCE", "meu-wpp")
API_KEY = os.getenv("EVOLUTION_API_KEY", "masterkey")

# Serializa mensagens do mesmo número (estado consistente e respostas em ordem); números diferentes rodam em paralelo.
# shortcut: um lock por número fica em memória para sempre e só vale para 1 processo; trocar por lock no Redis se usar vários workers.
_user_locks = defaultdict(threading.Lock)

def send_text(number: str, text: str):
    url = f"{EVOLUTION_URL}/message/sendText/{INSTANCE}"
    try:
        requests.post(
            url,
            headers={"apikey": API_KEY},
            json={
                "number": number,
                "text": text
            },
            timeout=15
        )
    except Exception as e:
        print(f"Falha na requisição: {str(e)}")

def send_image(number: str, image_url: str, caption: str = ""):
    url = f"{EVOLUTION_URL}/message/sendMedia/{INSTANCE}"

    payload = {
        "number": number,
        "mediatype": "image",
        "mimetype": "image/png",
        "fileName": "imagem.png",
        "media": image_url,
        "caption": caption
    }

    try:
        response = requests.post(
            url,
            headers={
                "apikey": API_KEY,
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=15
        )

    except Exception as e:
        print(f"Falha na requisição: {str(e)}")

def _process_and_reply(nlp_service, number: str, message: str):
    # Roda no threadpool do FastAPI: sessão própria, pois a da requisição já foi fechada.
    with _user_locks[number]:
        db = SessionLocal()
        try:
            resposta = ChatService(db, nlp_service).process_message(number, message)
        finally:
            db.close()

        if resposta.image_url:
            send_image(number, resposta.image_url, resposta.text)
        elif resposta.text:
            send_text(number, resposta.text)

@router.post("/evolution_webhook")
async def evolution_webhook(request: Request, background_tasks: BackgroundTasks):
    try:
        body = await request.json()

        event_type = body.get("event", "")
        if event_type and "messages.upsert" not in event_type:
             return JSONResponse(content={"status": "ignored", "reason": "not a message event"})

        data = body.get("data", {})
        key = data.get("key", {}) if "key" in data else data.get("message", {}).get("key", {})
        remote_jid = key.get("remoteJid", "")

        if not remote_jid or "@g.us" in remote_jid or "status@broadcast" in remote_jid:
            return JSONResponse(content={"status": "ignored", "reason": "group or status message"})

        number = remote_jid.split("@")[0]

        message_data = data.get("message", {})
        message = message_data.get("conversation") or message_data.get("extendedTextMessage", {}).get("text", "")

        if not message:
            return JSONResponse(content={"status": "no_text"})

        # Responde 200 na hora; o processamento (LLM + envio) segue em background.
        background_tasks.add_task(_process_and_reply, request.app.state.nlp_service, number, message)

        return JSONResponse(content={"status": "accepted"})

    except Exception as e:
        print("ERRO:", str(e))
        return JSONResponse(content={"status": "error", "message": str(e)}, status_code=500)
