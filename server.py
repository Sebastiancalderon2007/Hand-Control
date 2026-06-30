"""
server.py - Servidor local que controla hand_ai.py desde el navegador
Corre en http://localhost:5000
"""
from http.server import HTTPServer, BaseHTTPRequestHandler
import subprocess
import json
import os
import signal

proceso = None  # referencia al proceso de hand_ai.py

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
HAND_AI    = os.path.join(SCRIPT_DIR, "hand_ai.py")


class Handler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        # Silencia el log por defecto del servidor
        pass

    def _headers(self, code=200):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        # CORS: permite que el HTML abra desde archivo (file://) o localhost
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_OPTIONS(self):
        # Preflight CORS
        self._headers()

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            html_path = os.path.join(SCRIPT_DIR, "index.html")
            with open(html_path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(content)
            return

        elif self.path == "/status":
            activo = proceso is not None and proceso.poll() is None
            self._headers()
            self.wfile.write(json.dumps({"activo": activo}).encode())

        elif self.path == "/clicks":
            clicks_file = os.path.join(SCRIPT_DIR, "clicks.json")
            total = 0
            if os.path.exists(clicks_file):
                try:
                    with open(clicks_file, "r") as f:
                        total = json.load(f).get("total", 0)
                except Exception:
                    total = 0
            self._headers()
            self.wfile.write(json.dumps({"total": total}).encode())

        else:
            self._headers(404)
            self.wfile.write(b'{"error": "ruta no encontrada"}')

    def do_POST(self):
        global proceso

        if self.path == "/encender":
            if proceso is None or proceso.poll() is not None:
                # Lanza hand_ai.py como proceso independiente
                proceso = subprocess.Popen(
                    ["python", HAND_AI],
                    creationflags=subprocess.CREATE_NEW_CONSOLE  # abre su propia ventana
                )
                print(f"[Hand AI] Encendido  (PID {proceso.pid})")
                self._headers()
                self.wfile.write(json.dumps({"ok": True, "pid": proceso.pid}).encode())
            else:
                self._headers()
                self.wfile.write(json.dumps({"ok": False, "msg": "ya esta corriendo"}).encode())

        elif self.path == "/apagar":
            if proceso is not None and proceso.poll() is None:
                proceso.terminate()
                proceso.wait(timeout=3)
                print(f"[Hand AI] Apagado")
                proceso = None
                self._headers()
                self.wfile.write(json.dumps({"ok": True}).encode())
            else:
                proceso = None
                self._headers()
                self.wfile.write(json.dumps({"ok": False, "msg": "no estaba corriendo"}).encode())

        else:
            self._headers(404)
            self.wfile.write(b'{"error": "ruta no encontrada"}')


if __name__ == "__main__":
    HOST, PORT = "localhost", 5000
    httpd = HTTPServer((HOST, PORT), Handler)
    print("=" * 44)
    print(f"  Servidor listo en http://{HOST}:{PORT}")
    print("  Abre index.html en tu navegador")
    print("  Ctrl+C para detener")
    print("=" * 44)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        # Apaga hand_ai si sigue corriendo al cerrar el server
        if proceso and proceso.poll() is None:
            proceso.terminate()
        print("\nServidor detenido.")