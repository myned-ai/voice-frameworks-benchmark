FROM rust:1.91-trixie AS build
RUN apt-get update && apt-get install -y --no-install-recommends \
    clang cmake libclang-dev libssl-dev pkg-config \
    && rm -rf /var/lib/apt/lists/*

ARG VOICE_PIPES_REF=ace3772b5f304cb6a7420a34d92844bc404c602c
ADD https://codeload.github.com/myned-ai/voice-pipes/tar.gz/${VOICE_PIPES_REF} /tmp/voice-pipes.tar.gz
WORKDIR /src
RUN tar -xzf /tmp/voice-pipes.tar.gz --strip-components=1 \
    && cargo build --locked --release -p voice-pipes-cli --no-default-features \
       --features vad-silero,turn-smart,stt-grpc,llm-openai-compat,tts-pocket

FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates libssl3t64 \
    && rm -rf /var/lib/apt/lists/*
ARG SILERO_REF=57053ec6ef95ab4704d380e3ff5b98c2f093586c
ADD https://raw.githubusercontent.com/snakers4/silero-vad/${SILERO_REF}/src/silero_vad/data/silero_vad.onnx /models/silero_vad.onnx
ARG SMART_TURN_REF=f766f81d3cfdf7737ac64aad813d91bbfd56bf93
ADD https://huggingface.co/pipecat-ai/smart-turn-v3/resolve/${SMART_TURN_REF}/smart-turn-v3.2-cpu.onnx /models/smart-turn-v3.2-cpu.onnx
COPY --from=build /src/target/release/voice-pipes /usr/local/bin/voice-pipes
COPY pipeline.toml pipeline-smart-turn.toml /config/
EXPOSE 8800
ENTRYPOINT ["voice-pipes"]
CMD ["serve", "--config", "/config/pipeline.toml"]
