from flask import request
import requests

from http_app import LOGIN_URL, make_app, run


app = make_app(__name__)


@app.post("/report")
def report():
    ticket = request.headers.get("X-Auth", "")
    if len(ticket) > 1024:
        return {"error": "ticket too long"}, 431
    result = requests.post(f"{LOGIN_URL}/introspect-ticket", json={"ticket": ticket}, timeout=2)
    if result.status_code == 401:
        return {"error": "unauthorized"}, 401
    result.raise_for_status()
    return {"sub": result.json()["sub"]}


if __name__ == "__main__":
    run(app, 8103)
