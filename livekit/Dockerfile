FROM python:3.11-slim
WORKDIR /app
ARG LIVEKIT_VERSION=1.9.1
COPY constraints.txt .
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -c constraints.txt livekit-agents==${LIVEKIT_VERSION} livekit-plugins-openai==${LIVEKIT_VERSION} \
       livekit-plugins-silero==${LIVEKIT_VERSION} fastapi==0.128.0 uvicorn==0.40.0 websockets==15.0.1
ARG SILERO_REF=57053ec6ef95ab4704d380e3ff5b98c2f093586c
ADD https://raw.githubusercontent.com/snakers4/silero-vad/${SILERO_REF}/src/silero_vad/data/silero_vad.onnx /models/silero_vad.onnx
COPY server.py .
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8080"]
