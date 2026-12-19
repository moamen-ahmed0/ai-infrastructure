"""Router: one address (port 8080) in front of the 3 llama-servers.

Every request comes in here, the router picks a server, forwards the
request, and sends the answer back.

Modes:
  round-robin   step 3: the next server in turn
  cache-aware   step 4: send each chat back to the server that has its notes
  load-aware    step 5: like cache-aware, but move a chat when its server is too busy

Run:  uv run router/router.py round-robin
      uv run router/router.py cache-aware
      uv run router/router.py load-aware
"""

import itertools
import json
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8080
MODES = ["round-robin", "cache-aware", "load-aware"]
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

# Load-aware: how busy each server is = tokens it still has to write
# (the max_tokens of every request it is working on or has waiting in line)
load = {server: 0 for server in SERVERS}
TOO_BUSY = 512  # move a chat if its server has this many more tokens to write than the least busy one

lock = threading.Lock()  # many requests arrive at once; only one may pick at a time


def pick_server(chat_id, tokens):
    """Choose the server for this request, and add the request to its load."""
    with lock:
        if MODE == "load-aware":
            least_busy = min(SERVERS, key=lambda s: load[s])
            server = chat_server.get(chat_id)
            if server is None:
                # New chat: the least busy server
                server = least_busy
            elif load[server] - load[least_busy] >= TOO_BUSY:
                # Its server is too busy: waiting would cost more than reading
                # the chat again, so move it. The notes get built there from now on.
                print(f"chat {chat_id} moved: {port(server)} too busy -> {port(least_busy)}")
                server = least_busy
            chat_server[chat_id] = server

        elif MODE == "cache-aware":
            # Follow-up: go back to the server that has this chat's notes.
            # New chat: next server in turn, and remember it.
            if chat_id not in chat_server:
                chat_server[chat_id] = next(turns)
            server = chat_server[chat_id]

        else:
            # Round-robin: next server in turn. It ignores chat_id,
            # so it doesn't know which server has this chat's notes.
            server = next(turns)

        load[server] += tokens
        return server


def done(server, tokens):
    """The request is finished: take it off the server's load."""
    with lock:
        load[server] -= tokens


def port(server):
    return server.rsplit(":", 1)[-1]


class Router(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        chat_id = self.headers.get("X-Chat-ID", "-")
        tokens = json.loads(body).get("max_tokens") or 512  # how much this request may write
        server = pick_server(chat_id, tokens)
        print(f"chat {chat_id} -> {port(server)}   load: " + " ".join(f"{port(s)}={load[s]}" for s in SERVERS))

        # Forward the request to the chosen server and wait for its answer
        request = urllib.request.Request(
            server + self.path, data=body, headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request) as response:
                status, answer = response.status, response.read()
        except urllib.error.HTTPError as error:
            status, answer = error.code, error.read()
        finally:
            done(server, tokens)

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
