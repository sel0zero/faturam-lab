# Bu servis disariya acik DEGIL (compose'da port publish edilmiyor).
# Sadece web konteyneri icinden erisilebilir -> SSRF'in gercek hedefi.
from flask import Flask, jsonify

app = Flask(__name__)


@app.route("/metadata")
def metadata():
    return jsonify({
        "service": "internal-metadata",
        "aws_access_key_id": "AKIAEXAMPLE000000000",
        "aws_secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
        "region": "eu-central-1",
    })


@app.route("/admin")
def admin():
    return "<h1>Staging Panel</h1><p>flag{ssrf_ile_ic_servise_ulastin}</p>"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
