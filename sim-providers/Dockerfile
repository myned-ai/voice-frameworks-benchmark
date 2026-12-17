# Reuses the adapter image: python:3.11-slim with grpcio, numpy, FastAPI, uvicorn, python-multipart and the
# generated STT stubs in /app. Nothing is downloaded; only sim.py is added.
FROM voice-framework-comparison/speech-api:local
WORKDIR /app
ENV PYTHONPATH=/app
COPY sim.py /sim/sim.py
ENTRYPOINT ["python", "-u", "/sim/sim.py"]
