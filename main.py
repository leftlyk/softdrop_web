# file: airdrop_web.py
from flask import Flask, request, render_template_string
import os
import socket
import qrcode

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Get local IP address
def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    finally:
        s.close()
    return ip

LOCAL_IP = get_local_ip()
PORT = 5001
URL = f"http://{LOCAL_IP}:{PORT}"

# Generate QR code
qrcode.make(URL).save("qr.png")
print(f"Scan qr.png to access: {URL}")

app = Flask(__name__)

HTML_PAGE = """
<!doctype html>
<title>Mini AirDrop</title>
<h2>Upload a File</h2>
<form method="post" enctype="multipart/form-data">
  <input type="file" name="file" multiple accept="*/*"><br><br>
  <input type="submit" value="Upload">
</form>

<h3>Or scan this QR code to access:</h3>
<img src="/qr" width="200">
"""


@app.route("/", methods=["GET", "POST"])
def upload_file():
    if request.method == "POST":
        if "file" not in request.files:
            return "No file part in request"

        files = request.files.getlist("file")
        saved_files = []

        for f in files:
            if f.filename == "":
                continue  # skip empty fields
            filepath = os.path.join(UPLOAD_FOLDER, f.filename)
            f.save(filepath)
            saved_files.append(f.filename)
            print(f"Saved: {filepath}")

        if not saved_files:
            return "No files uploaded"
        return f"Saved files: {', '.join(saved_files)}"

    return render_template_string(HTML_PAGE)


@app.route("/qr")
def qr():
    from flask import send_file
    return send_file("qr.png", mimetype="image/png")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
