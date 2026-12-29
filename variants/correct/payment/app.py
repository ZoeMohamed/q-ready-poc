from flask import request

from auth import verify
from http_app import bearer, make_app, public_keys, run


app = make_app(__name__)


@app.post("/pay")
def pay():
    claims = verify(bearer(), "payment", public_keys())
    data = request.get_json(silent=True)
    if (not isinstance(data, dict) or not isinstance(data.get("to"), str)
            or not data["to"] or type(data.get("amount")) is not int or data["amount"] <= 0):
        return {"error": "invalid payment"}, 400
    return {"status": "paid", "sub": claims["sub"]}


if __name__ == "__main__":
    run(app, 8102)
