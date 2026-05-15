const INTERNAL_W = 400;
const INTERNAL_H = 300;
const SCALE = 2;
const INTERACT_RANGE = 56;

const COLORS = {
  "#": "#1c1c30",
  ".": "#303048",
  "+": "#483830",
  A: "#282c3c",
  B: "#402830",
  C: "#381c48",
  D: "#243444",
  H: "#3c3848",
  P: "#443c34",
  W: "#2c3038",
};

const PRESETS = [
  "How did you die?",
  "Who killed you?",
  "Where did it happen?",
  "Last thing you saw?",
];

class NoirGame {
  constructor(canvas, statusEl) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.statusEl = statusEl;
    canvas.width = INTERNAL_W * SCALE;
    canvas.height = INTERNAL_H * SCALE;

    this.world = window.WORLD;
    this.ts = this.world.tile_size;
    const [sx, sy] = this.world.player_spawn;
    this.player = { x: sx * this.ts + this.ts / 2, y: sy * this.ts + this.ts / 2 };
    this.bodies = this.world.bodies.map((b) => ({
      ...b,
      x: b.position[0] * this.ts + this.ts / 2,
      y: b.position[1] * this.ts + this.ts / 2,
      talked: false,
      ghostLines: [],
    }));
    this.camera = { x: 0, y: 0 };
    this.keys = {};
    this.state = "intro"; // intro | play | talk
    this.activeBody = null;
    this.bubble = null;
    this.waitingOllama = false;
    this.ollamaBusy = false;
    this.pendingReply = null;
    this.waitTimer = 0;
    this.showPrompts = false;
    this.selectedPreset = 0;
    this.customInputMode = false;
    this.ollamaOk = false;
    this.lastTime = 0;
    this.introChar = 0;
    this.introTimer = 0;

    this._loadSave();
    this._bindKeys();
    window.checkOllama().then((ok) => {
      this.ollamaOk = ok;
      this._updateStatus();
    });
  }

  _updateStatus() {
    this.statusEl.textContent = this.ollamaOk
      ? "Ollama connected — ghost dialogue is live"
      : "Ollama offline — using fallback lines (run: ollama serve)";
    this.statusEl.className = this.ollamaOk ? "ok" : "err";
  }

  _loadSave() {
    try {
      const raw = localStorage.getItem("noir_detective_save");
      if (!raw) return;
      const data = JSON.parse(raw);
      for (const entry of data.bodies || []) {
        const body = this.bodies.find((b) => b.id === entry.id);
        if (body) {
          body.talked = entry.talked;
          body.ghostLines = entry.ghostLines || [];
        }
      }
    } catch {
      /* ignore */
    }
  }

  _save() {
    localStorage.setItem(
      "noir_detective_save",
      JSON.stringify({
        bodies: this.bodies.map((b) => ({
          id: b.id,
          talked: b.talked,
          ghostLines: b.ghostLines,
        })),
      })
    );
  }

  _bindKeys() {
    window.addEventListener("keydown", (e) => {
      this.keys[e.code] = true;
      if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Space"].includes(e.code)) {
        e.preventDefault();
      }
      this._onKeyDown(e);
    });
    window.addEventListener("keyup", (e) => {
      this.keys[e.code] = false;
    });
  }

  _onKeyDown(e) {
    if (this.state === "intro") return;

    if (e.code === "Escape") {
      if (this.state === "talk") {
        this.state = "play";
        this.activeBody = null;
        this.bubble = null;
        this.waitingOllama = false;
        this.customInputMode = false;
        document.getElementById("custom-input").classList.remove("show");
      }
      return;
    }

    if (this.state === "talk") {
      if (e.code === "Space" || e.code === "Enter") {
        if (this.bubble && !this.bubble.complete) {
          this.bubble.skip();
          this.showPrompts = true;
          e.preventDefault();
          return;
        }
      }

      if (!this.canAcceptInput()) {
        if ((e.code === "Space" || e.code === "Enter") && this.bubble) {
          this.bubble.skip();
          this.showPrompts = true;
        }
        return;
      }

      if (this.customInputMode) return;

      if (e.code === "KeyC") {
        this.customInputMode = true;
        this.showPrompts = false;
        document.getElementById("custom-input").classList.add("show");
        document.getElementById("question-field").focus();
        e.preventDefault();
        return;
      }

      const num = ["Digit1", "Digit2", "Digit3", "Digit4"].indexOf(e.code);
      if (num >= 0) {
        this.ask(PRESETS[num]);
        e.preventDefault();
        return;
      }

      if (e.code === "ArrowUp") {
        this.selectedPreset = (this.selectedPreset + 3) % 4;
        e.preventDefault();
      } else if (e.code === "ArrowDown") {
        this.selectedPreset = (this.selectedPreset + 1) % 4;
        e.preventDefault();
      } else if (e.code === "Enter") {
        this.ask(PRESETS[this.selectedPreset]);
        e.preventDefault();
      }
      return;
    }

    if (e.code === "KeyE") this.tryTalk();
  }

  canAcceptInput() {
    if (this.waitingOllama || this.ollamaBusy) return false;
    if (this.bubble && !this.bubble.complete) return false;
    return true;
  }

  nearestBody() {
    let best = null;
    let bestD = Infinity;
    for (const body of this.bodies) {
      const d = Math.hypot(body.x - this.player.x, body.y - this.player.y);
      if (d <= INTERACT_RANGE && d < bestD) {
        bestD = d;
        best = body;
      }
    }
    return best;
  }

  tryTalk() {
    const body = this.nearestBody();
    if (!body) return;
    this.activeBody = body;
    body.talked = true;
    this.state = "talk";
    this.bubble = new window.TypewriterBubble(
      body.name.toUpperCase(),
      body.examine_text,
      28,
      "#c8dcff"
    );
    this.showPrompts = false;
    this._save();
  }

  async ask(question) {
    if (!this.activeBody || this.ollamaBusy) return;
    this.bubble = new window.TypewriterBubble("YOU", question, 40, "#b4ffc8");
    this.showPrompts = false;
    this.ollamaBusy = true;
    this.waitingOllama = false;

    const body = this.activeBody;
    const reply = await window.ghostReply(
      this.world.ollama_model,
      body.name,
      body.death_canon,
      question,
      body.ghostLines
    );

    this.ollamaBusy = false;
    body.ghostLines.push(`Ghost: ${reply}`);

    if (this.bubble && !this.bubble.complete) {
      this.pendingReply = reply;
    } else {
      this.bubble = new window.TypewriterBubble(body.name.toUpperCase(), reply, 30, "#c8dcff");
      this.showPrompts = false;
    }
    this.waitingOllama = false;
    this._save();
  }

  askFromInput(text) {
    document.getElementById("custom-input").classList.remove("show");
    this.customInputMode = false;
    if (text.trim()) this.ask(text.trim());
  }

  start() {
    this.state = "play";
    document.getElementById("overlay").classList.add("hidden");
  }

  skipIntro() {
    const full = this.world.intro;
    if (this.introChar < full.length) {
      this.introChar = full.length;
    } else {
      this.start();
    }
  }

  update(dt) {
    if (this.state === "play") {
      let dx = 0;
      let dy = 0;
      if (this.keys.KeyA || this.keys.ArrowLeft) dx -= 1;
      if (this.keys.KeyD || this.keys.ArrowRight) dx += 1;
      if (this.keys.KeyW || this.keys.ArrowUp) dy -= 1;
      if (this.keys.KeyS || this.keys.ArrowDown) dy += 1;
      const speed = 180 * dt;
      if (dx || dy) {
        const len = Math.hypot(dx, dy) || 1;
        this._movePlayer((dx / len) * speed, 0);
        this._movePlayer(0, (dy / len) * speed);
      }
    }

    if (this.state === "talk") {
      if (this.bubble) this.bubble.update(dt);
      if (this.ollamaBusy && !this.pendingReply) {
        if (!this.bubble || this.bubble.complete) {
          this.waitingOllama = true;
          this.waitTimer += dt;
        }
      }
      if (this.pendingReply && (!this.bubble || this.bubble.complete)) {
        const body = this.activeBody;
        this.bubble = new window.TypewriterBubble(
          body.name.toUpperCase(),
          this.pendingReply,
          30,
          "#c8dcff"
        );
        this.pendingReply = null;
        this.waitingOllama = false;
      }
      if (this.bubble?.complete && !this.ollamaBusy && !this.waitingOllama) {
        this.showPrompts = true;
      }
    }

    if (this.state === "intro") {
      this.introTimer += dt;
      while (this.introTimer >= 0.03 && this.introChar < this.world.intro.length) {
        this.introTimer -= 0.03;
        this.introChar++;
      }
    }

    const focus =
      this.state === "talk" && this.activeBody ? this.activeBody : this.player;
    const maxX = this.world.map_width * this.ts - INTERNAL_W;
    const maxY = this.world.map_height * this.ts - INTERNAL_H;
    const tx = focus.x - INTERNAL_W / 2;
    const ty = focus.y - INTERNAL_H / 2;
    this.camera.x += (tx - this.camera.x) * 0.15;
    this.camera.y += (ty - this.camera.y) * 0.15;
    this.camera.x = Math.max(0, Math.min(this.camera.x, Math.max(0, maxX)));
    this.camera.y = Math.max(0, Math.min(this.camera.y, Math.max(0, maxY)));
  }

  _movePlayer(dx, dy) {
    const tryMove = (axis, delta) => {
      if (axis === "x") this.player.x += delta;
      else this.player.y += delta;
      if (this._collides()) {
        if (axis === "x") this.player.x -= delta;
        else this.player.y -= delta;
      }
    };
    tryMove("x", dx);
    tryMove("y", dy);
  }

  _collides() {
    const r = 12;
    const corners = [
      [this.player.x - r, this.player.y - r],
      [this.player.x + r, this.player.y - r],
      [this.player.x - r, this.player.y + r],
      [this.player.x + r, this.player.y + r],
    ];
    for (const [px, py] of corners) {
      const gx = Math.floor(px / this.ts);
      const gy = Math.floor(py / this.ts);
      if (this._isWall(gx, gy)) return true;
    }
    return false;
  }

  _isWall(gx, gy) {
    if (gy < 0 || gy >= this.world.tiles.length) return true;
    const row = this.world.tiles[gy];
    if (gx < 0 || gx >= row.length) return true;
    return row[gx] === "#";
  }

  draw() {
    const ctx = this.ctx;
    ctx.save();
    ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
    ctx.imageSmoothingEnabled = false;

    ctx.fillStyle = "#141424";
    ctx.fillRect(0, 0, INTERNAL_W, INTERNAL_H);

    this._drawMap(ctx);
    for (const body of this.bodies) {
      const near = Math.hypot(body.x - this.player.x, body.y - this.player.y) <= INTERACT_RANGE;
      this._drawBody(ctx, body, near);
    }
    if (this.state === "talk" && this.activeBody) {
      this._drawGhost(ctx, this.activeBody);
    }
    this._drawPlayer(ctx);

    if (this.state === "talk" && this.activeBody) {
      this._drawTalkUI(ctx, this.activeBody);
    }

    this._drawHud(ctx);
    this._drawScanlines(ctx);
    ctx.restore();
  }

  _drawMap(ctx) {
    const ts = this.ts;
    for (let gy = 0; gy < this.world.tiles.length; gy++) {
      const row = this.world.tiles[gy];
      for (let gx = 0; gx < row.length; gx++) {
        const ch = row[gx];
        const px = gx * ts - this.camera.x;
        const py = gy * ts - this.camera.y;
        if (px < -ts || py < -ts || px > INTERNAL_W || py > INTERNAL_H) continue;
        ctx.fillStyle = COLORS[ch] || COLORS["."];
        ctx.fillRect(px, py, ts, ts);
        if (ch !== "#" && (gx + gy) % 2 === 0) {
          ctx.fillStyle = "rgba(0,0,0,0.12)";
          ctx.fillRect(px + 4, py + 4, ts - 8, ts - 8);
        }
      }
    }
  }

  _drawBody(ctx, body, near) {
    const px = body.x - this.camera.x;
    const py = body.y - this.camera.y;
    ctx.fillStyle = "#782830";
    ctx.fillRect(px - 10, py, 20, 6);
    ctx.fillStyle = "#c8b4a0";
    ctx.fillRect(px - 4, py - 8, 8, 8);
    ctx.strokeStyle = "#501820";
    ctx.beginPath();
    ctx.moveTo(px - 8, py + 2);
    ctx.lineTo(px + 8, py + 2);
    ctx.stroke();

    if (near) {
      ctx.font = "11px Courier New";
      ctx.fillStyle = "#ffff78";
      const label = "[E] TALK";
      ctx.fillText(label, px - ctx.measureText(label).width / 2, py - 22);
    }
  }

  _drawGhost(ctx, body) {
    const px = body.x - this.camera.x;
    const py = body.y - this.camera.y - 24;
    ctx.strokeStyle = "rgba(100,200,255,0.8)";
    for (let i = 0; i < 3; i++) {
      ctx.strokeRect(px - 6 + i, py + i * 2, 12 - i * 2, 14 - i);
    }
    ctx.fillStyle = "rgba(180,230,255,0.5)";
    ctx.fillRect(px - 4, py - 4, 8, 8);
  }

  _drawPlayer(ctx) {
    const px = this.player.x - this.camera.x;
    const py = this.player.y - this.camera.y;
    ctx.fillStyle = "#3c4658";
    ctx.fillRect(px - 6, py - 4, 12, 10);
    ctx.fillStyle = "#dcb496";
    ctx.fillRect(px - 4, py - 12, 8, 8);
    ctx.fillStyle = "#1e1e28";
    ctx.fillRect(px - 6, py - 16, 12, 4);
  }

  _drawTalkUI(ctx, body) {
    const sx = body.x - this.camera.x;
    const sy = body.y - this.camera.y;

    if (this.waitingOllama) {
      const dots = ".".repeat(1 + (Math.floor(this.waitTimer * 4) % 4));
      window.drawSpeechBubble(
        ctx,
        sx,
        sy,
        body.name.toUpperCase(),
        dots,
        "#a0c8ff",
        true,
        INTERNAL_W,
        INTERNAL_H
      );
      return;
    }

    if (this.bubble) {
      window.drawSpeechBubble(
        ctx,
        sx,
        sy,
        this.bubble.speaker,
        this.bubble.visibleText,
        this.bubble.color,
        !this.bubble.complete,
        INTERNAL_W,
        INTERNAL_H
      );
    }

    if (this.showPrompts && !this.customInputMode) {
      const pw = 140;
      const ph = 28;
      let bx = Math.round(sx - pw / 2);
      const by = Math.round(sy + 10);
      bx = Math.max(4, Math.min(bx, INTERNAL_W - pw - 4));
      ctx.fillStyle = "#141424";
      ctx.fillRect(bx, by, pw, ph);
      ctx.strokeStyle = "#7878a0";
      ctx.strokeRect(bx, by, pw, ph);
      ctx.font = "11px Courier New";
      ctx.fillStyle = "#8c8ca0";
      ctx.fillText("1-4 ask  C type", bx + 4, by + 12);
      ctx.fillStyle = "#ffff78";
      ctx.fillText(PRESETS[this.selectedPreset].slice(0, 18), bx + 4, by + 24);
    }
  }

  _drawHud(ctx) {
    const talked = this.bodies.filter((b) => b.talked).length;
    ctx.font = "11px Courier New";
    ctx.fillStyle = "#c8c8dc";
    let hud = `DEAD:${talked}/${this.bodies.length}  WASD  E TALK`;
    if (this.state === "talk") hud += "  SPACE skip";
    ctx.fillText(hud, 8, 12);
    ctx.fillStyle = this.ollamaOk ? "#6c6" : "#a66";
    ctx.fillText(this.ollamaOk ? "AI OK" : "AI OFF", INTERNAL_W - 40, 12);
  }

  _drawScanlines(ctx) {
    ctx.fillStyle = "rgba(0,0,0,0.08)";
    for (let y = 0; y < INTERNAL_H; y += 3) {
      ctx.fillRect(0, y, INTERNAL_W, 1);
    }
  }

  loop(time) {
    const dt = Math.min(0.05, (time - this.lastTime) / 1000 || 0);
    this.lastTime = time;
    if (this.state === "play" || this.state === "talk") {
      this.update(dt);
    } else {
      this._updateCameraOnly();
    }
    this.draw();
    requestAnimationFrame((t) => this.loop(t));
  }

  _updateCameraOnly() {
    const maxX = this.world.map_width * this.ts - INTERNAL_W;
    const maxY = this.world.map_height * this.ts - INTERNAL_H;
    const tx = this.player.x - INTERNAL_W / 2;
    const ty = this.player.y - INTERNAL_H / 2;
    this.camera.x += (tx - this.camera.x) * 0.15;
    this.camera.y += (ty - this.camera.y) * 0.15;
    this.camera.x = Math.max(0, Math.min(this.camera.x, Math.max(0, maxX)));
    this.camera.y = Math.max(0, Math.min(this.camera.y, Math.max(0, maxY)));
  }
}

window.NoirGame = NoirGame;
