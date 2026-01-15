from fastapi import FastAPI, UploadFile, WebSocket
from fastapi.responses import HTMLResponse
import subprocess
import asyncio
import os

app = FastAPI()

BASE = "/tmp/arduino_web"
SKETCH_DIR = f"{BASE}/sketch"
os.makedirs(SKETCH_DIR, exist_ok=True)

log_clients = []

# ===================== UI =====================
HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Arduino Web IDE</title>

<style>
:root {
  --arduino-teal: #00979D;
  --arduino-dark: #006064;
  --bg: #F5F7F8;
  --card: #FFFFFF;
  --border: #CFD8DC;
  --text: #263238;
}

* {
  box-sizing: border-box;
  font-family: system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
}

body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
}

header {
  background: var(--arduino-teal);
  color: white;
  padding: 1rem;
  font-size: 1.2rem;
  font-weight: 600;
  text-align: center;
}

main {
  padding: 1rem;
  max-width: 900px;
  margin: auto;
}

.card {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 1rem;
  margin-bottom: 1rem;
}

label {
  display: block;
  font-weight: 600;
  margin-bottom: 0.3rem;
}

select, input[type=file] {
  width: 100%;
  padding: 0.5rem;
  border: 1px solid var(--border);
  border-radius: 4px;
  margin-bottom: 0.8rem;
}

button {
  width: 100%;
  padding: 0.8rem;
  background: var(--arduino-teal);
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 1rem;
  font-weight: 600;
  cursor: pointer;
}

button:hover {
  background: var(--arduino-dark);
}

#log {
  background: #111;
  color: #e0e0e0;
  padding: 0.8rem;
  border-radius: 6px;
  height: 260px;
  overflow-y: auto;
  font-family: monospace;
  font-size: 0.9rem;
}

@media (min-width: 768px) {
  .row {
    display: flex;
    gap: 1rem;
  }
  .row .card {
    flex: 1;
  }
}
</style>
</head>

<body>
<header>Arduino Web IDE</header>

<main>

<div class="row">
  <div class="card">
    <label>Device</label>
    <select id="device"></select>
  </div>

  <div class="card">
    <label>Sketch (.ino)</label>
    <input type="file" id="ino">
  </div>
</div>

<div class="card">
  <label>Libraries (libraries.txt)</label>
  <input type="file" id="libs">
</div>

<div class="card">
  <button onclick="run()">Compile & Flash</button>
</div>

<div class="card">
  <label>Logs</label>
  <pre id="log"></pre>
</div>

</main>

<script>
fetch('/devices')
  .then(r => r.json())
  .then(d => {
    let s = document.getElementById('device');
    d.forEach(x => {
      let o = document.createElement('option');
      o.value = x.port + "|" + x.fqbn;
      o.text = x.name + " (" + x.port + ")";
      s.add(o);
    });
  });

async function run() {
  let log = document.getElementById('log');
  log.textContent = "";

  let ino = document.getElementById('ino').files[0];
  if (!ino) {
    alert("Please select a .ino file");
    return;
  }

  let libs = document.getElementById('libs').files[0];
  let f = new FormData();
  f.append('ino', ino);
  if (libs) f.append('libs', libs);

  await fetch('/upload', { method: 'POST', body: f });

  let [port, fqbn] = document.getElementById('device').value.split("|");

  fetch('/flash', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ port, fqbn })
  });

  let ws = new WebSocket("ws://" + location.host + "/logs");
  ws.onmessage = e => {
    log.textContent += e.data;
    log.scrollTop = log.scrollHeight;
  };
}
</script>

</body>
</html>
"""

# ===================== ROUTES =====================

@app.get("/")
def ui():
    return HTMLResponse(HTML)

@app.get("/devices")
def devices():
    out = subprocess.check_output(["arduino-cli", "board", "list"]).decode()
    res = []
    for l in out.splitlines():
        if "/dev/" in l:
            p = l.split()
            res.append({
                "port": p[0],
                "name": p[2],
                "fqbn": p[-1]
            })
    return res

@app.post("/upload")
async def upload(ino: UploadFile, libs: UploadFile = None):
    with open(f"{SKETCH_DIR}/sketch.ino", "wb") as f:
        f.write(await ino.read())

    if libs:
        for lib in (await libs.read()).decode().splitlines():
            lib = lib.strip()
            if lib:
                subprocess.run(
                    ["arduino-cli", "lib", "install", lib],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
    return {"ok": True}

@app.post("/flash")
async def flash(d: dict):
    async def run(cmd):
        p = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT
        )
        async for line in p.stdout:
            for ws in log_clients:
                await ws.send_text(line.decode())

    asyncio.create_task(run([
        "arduino-cli", "compile",
        "--fqbn", d["fqbn"],
        SKETCH_DIR
    ]))

    asyncio.create_task(run([
        "arduino-cli", "upload",
        "-p", d["port"],
        "--fqbn", d["fqbn"],
        SKETCH_DIR
    ]))

    return {"started": True}

@app.websocket("/logs")
async def logs(ws: WebSocket):
    await ws.accept()
    log_clients.append(ws)
    try:
        while True:
            await ws.receive_text()
    except:
        log_clients.remove(ws)

# ===================== MAIN =====================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)