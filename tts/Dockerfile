FROM python:3.11-slim
RUN pip install --no-cache-dir "torch==2.13.0+cpu" --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir pocket-tts==3.3.0
ENV OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 HF_HOME=/cache/huggingface
ENTRYPOINT ["pocket-tts", "serve"]
CMD ["--host", "0.0.0.0", "--port", "8000", "--default-voice", "alba"]
