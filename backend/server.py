"""Airwise WSGI application and loopback development server."""
import json
import logging
import os
from http import HTTPStatus
from urllib.parse import parse_qs
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer, make_server

import artifact
from air_quality import FEATURES, InputError, aqi_category, validate_pollutants

STATIC = {
    "/index.html": "text/html; charset=utf-8",
    "/favicon.ico": "image/x-icon",
    "/assets/app.css": "text/css; charset=utf-8",
    "/assets/app.js": "text/javascript; charset=utf-8",
}


class AirQualityService:
    def __init__(self, path=artifact.DEFAULT):
        data = artifact.load(path)
        self.summary = data["summary"]
        self.history = data["history"]
        self.model = data["model"]

    def predict(self, payload):
        values = validate_pollutants(payload)
        raw = artifact.estimate(self.model, [values[name] for name in FEATURES])
        prediction = round(max(0.0, raw), 1)
        return {
            "aqi": prediction,
            "category": aqi_category(prediction),
            "basis": "Model estimate from historical observations; not a live reading or forecast.",
        }


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError("Duplicate JSON fields are not accepted.")
        result[key] = value
    return result


def api(service, env):
    path = env["PATH_INFO"]
    method = env["REQUEST_METHOD"]
    if method in ("GET", "HEAD"):
        if path == "/api/health":
            return 200, {"status": "ok"}
        if path == "/api/summary":
            return 200, service.summary
        if path == "/api/history":
            cities = parse_qs(env.get("QUERY_STRING", ""), keep_blank_values=True).get("city", [])
            if len(cities) != 1 or cities[0] not in service.history:
                raise InputError("Select a city present in the historical dataset.")
            return 200, {"city": cities[0], "points": service.history[cities[0]]}
    if method != "POST" or path != "/api/predict":
        return 404, {"error": "Unknown API route."}
    if env.get("CONTENT_TYPE", "").partition(";")[0].strip().lower() != "application/json":
        return 415, {"error": "Send application/json."}
    try:
        size = int(env.get("CONTENT_LENGTH") or "0")
    except ValueError:
        return 400, {"error": "Invalid request length."}
    if not 0 < size <= 4096:
        return 413, {"error": "Request body must be between 1 and 4096 bytes."}
    try:
        raw = env["wsgi.input"].read(size)
        if len(raw) != size:
            raise ValueError("Incomplete body")
        payload = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
    except TimeoutError:
        return 408, {"error": "Request body timed out."}
    except InputError:
        raise
    except (ValueError, RecursionError):
        return 400, {"error": "Request body must contain valid JSON."}
    return 200, service.predict(payload)


def create_app(service=None):
    if service is None:
        service = AirQualityService()
    files = {url: (artifact.ROOT / "web" / url[1:]).read_bytes() for url in STATIC}

    def application(env, start_response):
        path = env["PATH_INFO"]
        if path == "/":
            path = "/index.html"
        if path in files and env["REQUEST_METHOD"] in ("GET", "HEAD"):
            status, body, media = 200, files[path], STATIC[path]
        else:
            media = "application/json; charset=utf-8"
            try:
                status, result = api(service, env)
                body = json.dumps(result, allow_nan=False, separators=(",", ":")).encode()
            except InputError as error:
                status, body = 400, json.dumps({"error": str(error)}).encode()
            except Exception:
                logging.exception("AQI request failed")
                status, body = 500, b'{"error":"Model request failed. Please retry."}'
        start_response(f"{status} {HTTPStatus(status).phrase}", [
            ("Content-Type", media), ("Content-Length", str(len(body))),
            ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
        ])
        return [] if env["REQUEST_METHOD"] == "HEAD" else [body]

    return application


class LocalServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(6)
        return connection, address


def local_address():
    port = int(os.getenv("PORT", "8765"))
    if not 1 <= port <= 65535:
        raise ValueError("PORT must be between 1 and 65535")
    return "127.0.0.1", port


if __name__ == "__main__":
    host, port = local_address()
    with make_server(host, port, create_app(), server_class=LocalServer) as server:
        print(f"Airwise ready at http://{host}:{port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
