import os

from flask import Flask, request
import jwt
import requests


LOGIN_URL = os.getenv("LOGIN_URL", "http://127.0.0.1:8101")


def make_app(name):
    app = Flask(name)
    app.add_url_rule("/health", view_func=lambda: {"status": "ok"})
    app.register_error_handler(jwt.InvalidTokenError, lambda _: ({"error": "unauthorized"}, 401))
    app.register_error_handler(requests.RequestException, lambda _: ({"error": "login unavailable"}, 503))
    return app


def bearer():
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise jwt.InvalidTokenError("missing bearer token")
    return token


def public_keys():
    response = requests.get(f"{LOGIN_URL}/.well-known/jwks.json", timeout=2)
    response.raise_for_status()
    return response.json()["keys"]


def run(app, default_port):
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", str(default_port))))
