"""Standalone desktop launcher for Pressly LaundryApp (.exe).

- Automatically uses MySQL if reachable, otherwise falls back to local SQLite
  (`pressly_laundry.db` stored next to the executable) so anyone can run it
  without installing XAMPP, MySQL, or Python.
- Opens the app automatically in the user's default web browser.
"""
import os
import sys
import threading
import webbrowser
import socket

# Default to auto DB mode for standalone desktop executable
os.environ.setdefault("DB_ENGINE", "auto")

from app import create_app


def _find_free_port(preferred=5000):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    port = _find_free_port(5000)
    url = f"http://127.0.0.1:{port}"
    app = create_app()

    # Probe DB engine once on startup so we can print a friendly banner
    with app.app_context():
        from app.db import _resolve_engine, get_connection
        engine = _resolve_engine()
        # Trigger SQLite initialization if needed
        if engine == "sqlite":
            get_connection()

    print("=" * 56)
    print("  PRESSLY LAUNDRYAPP - Aplikasi Laundry Standalone")
    print("=" * 56)
    print(f"  Database  : {engine.upper()}")
    print(f"  URL Lokal : {url}")
    print("  Login Demo:")
    print("    - Admin     : admin@laundryapp.id / admin123")
    print("    - Kasir     : kasir@laundryapp.id / kasir123")
    print("    - Pelanggan : maya@laundryapp.id  / customer123")
    print("=" * 56)
    print("  Jangan tutup jendela ini selama aplikasi digunakan.")
    print("  Tekan Ctrl+C atau tutup jendela untuk keluar.")
    print("=" * 56)

    threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(debug=False, threaded=True, host="127.0.0.1", port=port, use_reloader=False)


if __name__ == "__main__":
    main()
