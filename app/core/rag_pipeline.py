import os
from typing import Any
from dotenv import load_dotenv
from langchain_core.runnables import Runnable, RunnablePassthrough
from langchain_core.retrievers import BaseRetriever
from langchain_core.output_parsers import StrOutputParser 
from langchain_groq import ChatGroq 
from app.adapters.prompts import *

load_dotenv()

MODEL_NAME = "llama-3.3-70b-versatile" 

CACHED_LLM = None

def get_llm() -> ChatGroq:
    global CACHED_LLM
    
    if CACHED_LLM is not None:
        return CACHED_LLM
    
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError("A chave da API Groq não foi encontrada. Defina a variável de ambiente GROQ_API_KEY.")

    llm = ChatGroq(
        model=MODEL_NAME,
        temperature=0.1, 
        max_tokens=500,
        api_key=api_key
    )
    
    CACHED_LLM = llm
    return CACHED_LLM

GREETING_TEXT = "Olá! Sou o assistente virtual da Secretaria Municipal de Saúde de Vitória da Conquista. Como posso te ajudar?"

# Frases mais longas primeiro, para "bom dia" sair antes de "dia" etc.
GREETINGS = sorted([
    "bom dia", "boa tarde", "boa noite", "tudo bem", "tudo bom", "e ai", "e aí",
    "oi", "ola", "olá", "opa", "eae", "salve", "hello", "hi",
], key=len, reverse=True)

def is_greeting(text: str) -> bool:
    # Substitui a classificação por LLM: economiza 1 chamada ao Groq por mensagem.
    # shortcut: lista fixa de saudações; mensagem com qualquer pergunta junto vai pro RAG (desejado). Ampliar a lista se aparecerem saudações não cobertas.
    rest = " " + " ".join("".join(c if c.isalnum() else " " for c in text.lower()).split()) + " "
    prev = None
    while prev != rest:  # repete porque saudações vizinhas compartilham o espaço ("oi oi")
        prev = rest
        for g in GREETINGS:
            rest = rest.replace(f" {g} ", " ")
    return bool(text.strip()) and not rest.strip()

def build_rag_chain(retriever: BaseRetriever) -> Runnable:
    llm = get_llm()

    chain = (
        {
            "context": retriever,
            "question": RunnablePassthrough(),
        }
        | rag_prompt
        | llm
        | StrOutputParser() 
    )

    return chain

def run_rag(retriever: BaseRetriever, question: str) -> str:
    if not question or not question.strip():
        return "Digite uma pergunta válida."

    if is_greeting(question):
        return GREETING_TEXT

    chain = build_rag_chain(retriever)

    return chain.invoke(question)