(() => {
  const canvas = document.getElementById("canvas");
  const ctx = canvas.getContext("2d");
  const statusEl = document.getElementById("status");
  const clearBtn = document.getElementById("clear");

  let ws = null;
  let drawing = false;
  let lastX = 0;
  let lastY = 0;
  const LINE_WIDTH = 6;
  const STROKE = "#2e1065";

  function wsUrl() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    return `${proto}//${location.host}/ws`;
  }

  function setStatus(text, kind) {
    statusEl.textContent = text;
    statusEl.className = "status" + (kind ? ` ${kind}` : "");
  }

  function connect() {
    ws = new WebSocket(wsUrl());
    ws.onopen = () => setStatus("Ready", "ok");
    ws.onclose = () => {
      setStatus("Reconnecting…", "");
      setTimeout(connect, 1500);
    };
    ws.onerror = () => setStatus("Connection error", "");
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        if (msg.type === "status") {
          const label = msg.hub === "simulated" ? "Simulated" : msg.hub;
          setStatus(label, msg.hub === "simulated" ? "sim" : "ok");
        }
      } catch (_) {
        /* ignore */
      }
    };
  }

  function send(obj) {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(obj));
    }
  }

  function resize() {
    const rect = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.floor(rect.width * dpr);
    canvas.height = Math.floor(rect.height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.lineWidth = LINE_WIDTH;
    ctx.strokeStyle = STROKE;
  }

  function normFromEvent(ev) {
    const rect = canvas.getBoundingClientRect();
    const clientX = ev.clientX ?? ev.touches?.[0]?.clientX ?? 0;
    const clientY = ev.clientY ?? ev.touches?.[0]?.clientY ?? 0;
    const x = (clientX - rect.left) / rect.width;
    const y = (clientY - rect.top) / rect.height;
    return {
      x: Math.max(0, Math.min(1, x)),
      y: Math.max(0, Math.min(1, y)),
      px: clientX - rect.left,
      py: clientY - rect.top,
    };
  }

  function drawSegment(x0, y0, x1, y1) {
    ctx.beginPath();
    ctx.moveTo(x0, y0);
    ctx.lineTo(x1, y1);
    ctx.stroke();
  }

  function onStart(ev) {
    ev.preventDefault();
    const p = normFromEvent(ev);
    drawing = true;
    lastX = p.px;
    lastY = p.py;
    send({ type: "stroke", action: "start", x: p.x, y: p.y });
  }

  function onMove(ev) {
    if (!drawing) return;
    ev.preventDefault();
    const p = normFromEvent(ev);
    drawSegment(lastX, lastY, p.px, p.py);
    lastX = p.px;
    lastY = p.py;
    send({ type: "stroke", action: "move", x: p.x, y: p.y });
  }

  function onEnd(ev) {
    if (!drawing) return;
    ev.preventDefault();
    drawing = false;
    const p = normFromEvent(ev);
    send({ type: "stroke", action: "end", x: p.x, y: p.y });
  }

  function clearCanvas() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    send({ type: "clear" });
  }

  canvas.addEventListener("pointerdown", onStart);
  canvas.addEventListener("pointermove", onMove);
  canvas.addEventListener("pointerup", onEnd);
  canvas.addEventListener("pointercancel", onEnd);
  canvas.addEventListener("pointerleave", onEnd);

  clearBtn.addEventListener("click", clearCanvas);
  window.addEventListener("resize", resize);

  resize();
  connect();
})();
