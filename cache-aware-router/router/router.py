"""Router: one address (port 8080) in front of the 3 llama-servers.

Every request comes in here, the router picks a server, forwards the
request, and sends the answer back.

Modes:
  round-robin   step 3: the next server in turn
  cache-aware   step 4: send each chat back to the server that has its notes

Run:  uv run router/router.py round-robin
      uv run router/router.py cache-aware
"""

import itertools
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8080
MODES = ["round-robin", "cache-aware"]
MODE = sys.argv[1] if len(sys.argv) > 1 else "round-robin"
SERVERS = [
    "http://127.0.0.1:8081",
    "http://127.0.0.1:8082",
    "http://127.0.0.1:8083",
]

# Round-robin: an endless loop over the servers: 8081, 8082, 8083, 8081, ...
turns = itertools.cycle(SERVERS)

# Cache-aware: remember which server each chat used, because that server has its notes (KV cache)
chat_server = {}  # chat ID -> server

lock = threading.Lock()  # many requests arrive at once; only one may pick at a time


def pick_server(chat_id):
    """Choose the server for this request."""
    with lock:
        if MODE == "cache-aware":
            # Follow-up: go back to the server that has this chat's notes
            if chat_id in chat_server:
                return chat_server[chat_id]
            # New chat: next server in turn, and remember it
            chat_server[chat_id] = next(turns)
            return chat_server[chat_id]

        # Round-robin: next server in turn. It ignores chat_id,
        # so it doesn't know which server has this chat's notes.
        return next(turns)


class Router(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        chat_id = self.headers.get("X-Chat-ID", "-")
        server = pick_server(chat_id)
        print(f"chat {chat_id} -> {server}")

        # Forward the request to the chosen server and wait for its answer
        request = urllib.request.Request(
            server + self.path, data=body, headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request) as response:
                status, answer = response.status, response.read()
        except urllib.error.HTTPError as error:
            status, answer = error.code, error.read()

        # Send the answer back, and say which server answered and how it was chosen
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(answer)))
        self.send_header("X-Server", server)
        self.send_header("X-Router-Mode", MODE)
        self.end_headers()
        self.wfile.write(answer)

    def log_message(self, *args):
        pass  # we print our own one-line log above


if __name__ == "__main__":
    if MODE not in MODES:
        sys.exit(f"Unknown mode '{MODE}'. Use one of: {', '.join(MODES)}")
    print(f"Router ({MODE}) on http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Router).serve_forever()
