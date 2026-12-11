FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/opt/hf

WORKDIR /srv

# torch CPU antes dos requirements: senão o sentence-transformers puxa o torch com CUDA (vários GB)
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu

COPY api/requirements.txt api-requirements.txt
COPY app/requirements.txt app-requirements.txt
RUN pip install -r api-requirements.txt -r app-requirements.txt

# baixa o modelo padrão de app/adapters/embeddings.py no build para o container não depender do HuggingFace a cada boot
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')"

COPY api api
COPY app app
COPY data data
COPY start.sh start.sh

EXPOSE 8000
CMD ["sh", "start.sh"]
