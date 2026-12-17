FROM ghcr.io/astral-sh/uv:0.10.12 AS uv
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates libgomp1 libportaudio2 libsndfile1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=uv /uv /usr/local/bin/uv
ENV TORCH_HOME=/opt/torch NLTK_DATA=/opt/nltk

ARG HF_S2S_REF=1b8347d18ecbced7d2dccbc9f8f8750a8da8998d
ADD https://codeload.github.com/huggingface/speech-to-speech/tar.gz/${HF_S2S_REF} /tmp/speech-to-speech.tar.gz
RUN mkdir /src && tar -xzf /tmp/speech-to-speech.tar.gz -C /src --strip-components=1 \
    && uv pip install --system --no-cache --torch-backend cpu /src \
    && rm /tmp/speech-to-speech.tar.gz

ARG NLTK_REF=550b6625bcef1f2abff2ff770a5a0d272c9c6b2a
ADD https://raw.githubusercontent.com/nltk/nltk_data/${NLTK_REF}/packages/tokenizers/punkt_tab.zip /tmp/punkt_tab.zip
ADD https://raw.githubusercontent.com/nltk/nltk_data/${NLTK_REF}/packages/taggers/averaged_perceptron_tagger_eng.zip /tmp/averaged_perceptron_tagger_eng.zip
RUN python -m zipfile -e /tmp/punkt_tab.zip /opt/nltk/tokenizers \
    && python -m zipfile -e /tmp/averaged_perceptron_tagger_eng.zip /opt/nltk/taggers \
    && rm /tmp/punkt_tab.zip /tmp/averaged_perceptron_tagger_eng.zip

ARG SILERO_REF=57053ec6ef95ab4704d380e3ff5b98c2f093586c
ADD https://codeload.github.com/snakers4/silero-vad/tar.gz/${SILERO_REF} /tmp/silero.tar.gz
RUN mkdir -p /opt/torch/hub/snakers4_silero-vad_master \
    && tar -xzf /tmp/silero.tar.gz -C /opt/torch/hub/snakers4_silero-vad_master --strip-components=1 \
    && rm /tmp/silero.tar.gz

# Smart Turn runs only in the default-settings lane; without this file the server downloads it at startup.
ARG SMART_TURN_REF=f766f81d3cfdf7737ac64aad813d91bbfd56bf93
ADD https://huggingface.co/pipecat-ai/smart-turn-v3/resolve/${SMART_TURN_REF}/smart-turn-v3.2-cpu.onnx /opt/smart-turn/smart-turn-v3.2-cpu.onnx

EXPOSE 8765
ENTRYPOINT ["speech-to-speech", "serve"]
