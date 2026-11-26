"""Start both local services from the current catalog folder."""
import os
import socket
import sys
import threading
import time
import webbrowser
from contextlib import ExitStack
from pathlib import Path

import httpx
import uvicorn


def main():
    root = Path.cwd()
    if not (root / "gallery" / "main.py").is_file():
        raise SystemExit("Run this command from the GTA_Franchise_Catalog folder.")
    sys.path.insert(0, str(root))
    with ExitStack() as stack:
        urls = []
        servers = []
        for app in ("app.main:app", "gallery.main:app"):
            sock = stack.enter_context(socket.socket())
            sock.bind(("127.0.0.1", 0))
            url = f"http://127.0.0.1:{sock.getsockname()[1]}"
            if not urls:
                os.environ["GTA_API_URL"] = url
            urls.append(url)
            server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
            thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
            thread.start()
            servers.append((server, thread))
        try:
            with httpx.Client(trust_env=False, timeout=2) as client:
                for attempt in range(60):
                    if any(not thread.is_alive() for _, thread in servers):
                        raise SystemExit("A service stopped during startup. Check the errors above.")
                    try:
                        if client.get(urls[1]).status_code == 200:
                            break
                    except httpx.RequestError:
                        pass
                    time.sleep(0.25)
                else:
                    raise SystemExit("The catalog did not load. Check the errors above.")
            print(f"Catalog ready: {urls[1]}/   (Ctrl+C to stop)", flush=True)
            if "--check" not in sys.argv:
                webbrowser.open(urls[1])
                while all(thread.is_alive() for _, thread in servers):
                    time.sleep(0.5)
        except KeyboardInterrupt:
            pass
        finally:
            for server, thread in servers:
                server.should_exit = True
            for server, thread in servers:
                thread.join(5)


if __name__ == "__main__":
    main()
