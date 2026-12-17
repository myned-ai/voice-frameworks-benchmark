FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir grpcio-tools==1.76.0 numpy==2.3.5 sherpa-onnx==1.12.40
ARG VOICE_PIPES_REF=ace3772b5f304cb6a7420a34d92844bc404c602c
ADD https://raw.githubusercontent.com/myned-ai/voice-pipes/${VOICE_PIPES_REF}/voice-pipes/proto/stt.proto /app/stt.proto
ADD https://raw.githubusercontent.com/myned-ai/voice-pipes/${VOICE_PIPES_REF}/voice-pipes/proto/params.proto /app/params.proto
RUN python -m grpc_tools.protoc -I /app --python_out=/app --grpc_python_out=/app stt.proto params.proto
ARG PARAKEET_REV=ed5d745623472f97cfc2e6c2916ee248798fc5a8
ADD https://huggingface.co/csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8/resolve/${PARAKEET_REV}/encoder.int8.onnx /models/encoder.int8.onnx
ADD https://huggingface.co/csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8/resolve/${PARAKEET_REV}/decoder.int8.onnx /models/decoder.int8.onnx
ADD https://huggingface.co/csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8/resolve/${PARAKEET_REV}/joiner.int8.onnx /models/joiner.int8.onnx
ADD https://huggingface.co/csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8/resolve/${PARAKEET_REV}/tokens.txt /models/tokens.txt
COPY server.py .
CMD ["python", "-u", "server.py"]
