from flask import request

from auth import verify
from http_app import make_app, public_keys, run


app = make_app(__name__)


@app.post("/report")
def report():
    ticket = request.headers.get("X-Auth", "")
    if len(ticket) > 1024:
        return {"error": "ticket too long"}, 431
    claims = verify(ticket, "legacy", public_keys())
    return {"sub": claims["sub"]}


if __name__ == "__main__":
    run(app, 8103)
