"""Router: one address (port 8080) in front of the 3 llama-servers.

Every request comes in here, the router picks a server, forwards the
request, and sends the answer back.

Step 3: round-robin, the next server in turn.

Run:  uv run router/router.py
"""

import itertools
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8080
MODE = "round-robin"
SERVERS = [
    "http://127.0.0.1:8081",
    "http://127.0.0.1:8082",
    "http://127.0.0.1:8083",
]

# Round-robin: an endless loop over the servers: 8081, 8082, 8083, 8081, ...
turns = itertools.cycle(SERVERS)
lock = threading.Lock()  # many requests arrive at once; only one may take a turn at a time


def pick_server(chat_id):
    """Choose the server for this request.

    Round-robin ignores chat_id: it doesn't know which server
    already has this chat's notes (KV cache).
    """
    with lock:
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
    print(f"Router ({MODE}) on http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Router).serve_forever()
