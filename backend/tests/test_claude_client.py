"""Run the real Anthropic SDK against a local server that speaks the Messages streaming format."""
import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from anthropic import AsyncAnthropic

from app.core.generation.llm import ClaudeLLM, Usage

EVENTS = [
    {"type": "message_start", "message": {"id": "msg_1", "type": "message", "role": "assistant", "model": "m",
     "content": [], "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 12, "output_tokens": 1}}},
    {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
    {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "Hello"}},
    {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": " world"}},
    {"type": "content_block_stop", "index": 0},
    {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None},
     "usage": {"output_tokens": 7}},
    {"type": "message_stop"},
]


def test_streams_text_and_counts_tokens():
    received = {}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            received.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for event in EVENTS:
                self.wfile.write(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode())

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    llm, usage = ClaudeLLM("test-key", "claude-sonnet-5-6", 50), Usage()
    llm._client = AsyncAnthropic(api_key="test-key", base_url=f"http://127.0.0.1:{server.server_port}")

    async def collect():
        return [t async for t in llm.stream("system", [{"role": "user", "content": "hi"}], usage)]

    assert asyncio.run(collect()) == ["Hello", " world"]
    assert (usage.input_tokens, usage.output_tokens) == (12, 7)
    assert received["model"] == "claude-sonnet-5-6" and received["stream"] is True
    server.shutdown()
