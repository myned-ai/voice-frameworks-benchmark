"""Shared batch STT with unary and utterance-buffered gRPC interfaces."""

import json
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

import grpc
import numpy as np
import sherpa_onnx
import stt_pb2 as pb
import stt_pb2_grpc as rpc

RATE = 16000
MAX_BYTES = RATE * 2 * 60
# The int8 Parakeet decoder can return empty text when speech ends right at the end of the audio. Every request,
# unary or streamed, from every framework, gets the same half second of silence appended before decoding.
TAIL_PADDING = np.zeros(RATE // 2, dtype=np.float32)


class SpeechRecognizer(rpc.SttServiceServicer):
    def __init__(self):
        self.recognizer = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder="/models/encoder.int8.onnx",
            decoder="/models/decoder.int8.onnx",
            joiner="/models/joiner.int8.onnx",
            tokens="/models/tokens.txt",
            model_type="nemo_transducer",
            sample_rate=RATE,
            feature_dim=128,
            provider="cpu",
            num_threads=2,
        )
        self.lock = Lock()

    def decode(self, pcm, context, path):
        if len(pcm) > MAX_BYTES or len(pcm) % 2:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Expected PCM16, up to 60 seconds")
        if not pcm:
            return pb.TranscriptionResult(is_final=True)
        received = time.monotonic()
        samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
        with self.lock:
            started = time.monotonic()
            stream = self.recognizer.create_stream()
            stream.accept_waveform(RATE, np.concatenate([samples, TAIL_PADDING]))
            self.recognizer.decode_stream(stream)
            text = stream.result.text.strip()
            finished = time.monotonic()
        # On Linux this clock is the one of the client's *_t fields. The benchmark saves these lines as stt.jsonl.
        print("STT " + json.dumps({"t": round(received, 3), "path": path, "audio_ms": len(pcm) * 1000 // (2 * RATE),
                                   "queue_ms": round((started - received) * 1000, 1),
                                   "decode_ms": round((finished - started) * 1000, 1)}), flush=True)
        return pb.TranscriptionResult(text=text, is_final=True)

    def GetInfo(self, request, context):
        return pb.SttInfo(expected_sample_rate=RATE, provider_name="shared-parakeet-tdt-v3-int8")

    def Transcribe(self, request, context):
        if (request.sample_rate, request.channels) != (RATE, 1):
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Expected 16 kHz mono input")
        return self.decode(request.samples_i16, context, "unary")

    def TranscribeStream(self, request_iterator, context):
        pcm = bytearray()
        for chunk in request_iterator:
            # Voice Pipes sends 0 to use the sample rate advertised by GetInfo.
            if chunk.sample_rate not in (0, RATE) or len(chunk.samples_i16) % 2:
                context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Expected 16 kHz PCM16")
            pcm.extend(chunk.samples_i16)
            if len(pcm) > MAX_BYTES:
                context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Utterance exceeds 60 seconds")
            if chunk.is_last:
                yield self.decode(pcm, context, "stream")
                pcm.clear()
        if pcm:
            yield self.decode(pcm, context, "stream")


if __name__ == "__main__":
    server = grpc.server(ThreadPoolExecutor(max_workers=4))
    rpc.add_SttServiceServicer_to_server(SpeechRecognizer(), server)
    server.add_insecure_port("[::]:50051")
    server.start()
    print("Shared Parakeet service ready", flush=True)
    server.wait_for_termination()
