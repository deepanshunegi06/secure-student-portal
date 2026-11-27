"""Entry point.  `python run.py`  ->  http://127.0.0.1:5050

Serves the app with Waitress, a production-grade WSGI server, instead of
Flask's development server. The dev server exposes "Server: Werkzeug/x Python/y"
(version disclosure, flagged by our attack simulation and ZAP) and is not meant
for production. The Werkzeug debugger is never enabled.
"""
import os

from waitress import serve

from app import create_app

app = create_app()

if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5050"))
    print(f"Secure Student Portal running on http://{host}:{port}")
    serve(app, host=host, port=port, ident="SSP", threads=8,
          max_request_body_size=1024 * 1024, clear_untrusted_proxy_headers=True)
