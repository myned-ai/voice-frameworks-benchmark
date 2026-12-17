FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir fastapi==0.128.0 grpcio-tools==1.76.0 httpx==0.28.1 \
       numpy==2.3.5 python-multipart==0.0.22 soxr==1.0.0 uvicorn==0.40.0

ARG VOICE_PIPES_REF=ace3772b5f304cb6a7420a34d92844bc404c602c
ADD https://raw.githubusercontent.com/myned-ai/voice-pipes/${VOICE_PIPES_REF}/voice-pipes/proto/stt.proto /app/stt.proto
ADD https://raw.githubusercontent.com/myned-ai/voice-pipes/${VOICE_PIPES_REF}/voice-pipes/proto/params.proto /app/params.proto
RUN python -m grpc_tools.protoc -I /app --python_out=/app --grpc_python_out=/app stt.proto params.proto
COPY server.py .
RUN python -X faulthandler -c "import server"
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8080"]
