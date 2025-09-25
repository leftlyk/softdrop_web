import os
import socket
import subprocess
from threading import Thread
import webview
from flask import Flask, render_template_string, request, send_from_directory, url_for
import qrcode, io, base64

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
latest_image = {"filename": None}

def start_hotspot(ssid="MiniAirDrop", key="StrongPass123"):
    try:
        subprocess.run(
            ["netsh", "wlan", "set", "hostednetwork",
             "mode=allow", f"ssid={ssid}", f"key={key}"],
            check=True, capture_output=True
        )
        subprocess.run(["netsh", "wlan", "start", "hostednetwork"],
                       check=True, capture_output=True)
        print("[+] Hotspot started")
        return "192.168.137.1"  # default IP for Windows hotspot
    except Exception as e:
        print(f"[!] Hotspot failed: {e}")
        return get_local_ip()

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    finally:
        s.close()
    return ip

PORT = 5001
LOCAL_IP = start_hotspot()
URL = f"http://{LOCAL_IP}:{PORT}"

# Generate QR code
qr_img = qrcode.make(URL)
buffer = io.BytesIO()
qr_img.save(buffer, format="PNG")
qr_base64 = base64.b64encode(buffer.getvalue()).decode()

HTML_PAGE = """
<!doctype html>
<title>Mini AirDrop</title>
<h2>Send an Image</h2>
<p>Scan QR code on your phone to upload:</p>
<img src="data:image/png;base64,{{ qr_base64 }}" width="200"><br><br>

<form method="post" enctype="multipart/form-data">
  <input type="file" name="file" accept="image/*"><br><br>
  <input type="submit" value="Upload">
</form>

<div id="latestImageContainer">
{% if image %}
<h3>Latest Image Received:</h3>
<img id="receivedImage" src="{{ url_for('uploaded_file', filename=image) }}" width="300"><br><br>
<a href="{{ url_for('uploaded_file', filename=image) }}" download>
    <button>Download</button>
</a>
{% endif %}
</div>

<script>
let currentFilename = "{{ image if image else '' }}";
setInterval(() => {
    fetch("/latest")
      .then(res => res.json())
      .then(data => {
          if (data.filename && data.filename !== currentFilename) {
              currentFilename = data.filename;
              const container = document.getElementById('latestImageContainer');
              container.innerHTML = `
                <h3>Latest Image Received:</h3>
                <img id="receivedImage" src="/uploads/${data.filename}?t=${Date.now()}" width="300"><br><br>
                <a href="/uploads/${data.filename}" download>
                    <button>Download</button>
                </a>
              `;
          }
      });
}, 1000);
</script>
"""

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        f = request.files.get("file")
        if f and f.filename != "":
            filepath = os.path.join(UPLOAD_FOLDER, f.filename)
            f.save(filepath)
            latest_image["filename"] = f.filename
            print(f"Saved: {filepath}")
    return render_template_string(HTML_PAGE, image=latest_image["filename"], qr_base64=qr_base64)

@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route("/latest")
def latest():
    return {"filename": latest_image["filename"]}

def run_flask():
    app.run(host="0.0.0.0", port=PORT, threaded=True)

if __name__ == "__main__":
    Thread(target=run_flask, daemon=True).start()
    webview.create_window("Mini AirDrop", URL)
    webview.start()
