class TypewriterBubble {
  constructor(speaker, fullText, charsPerSecond = 32, color = "#dce6ff") {
    this.speaker = speaker;
    this.fullText = fullText;
    this.color = color;
    this.charsPerSecond = charsPerSecond;
    this.visibleChars = 0;
    this.timer = 0;
    this.complete = !fullText;
  }

  update(dt) {
    if (this.complete) return;
    this.timer += dt;
    const step = 1 / this.charsPerSecond;
    while (this.timer >= step && !this.complete) {
      this.timer -= step;
      this.visibleChars++;
      if (this.visibleChars >= this.fullText.length) this.complete = true;
    }
  }

  skip() {
    this.visibleChars = this.fullText.length;
    this.complete = true;
  }

  get visibleText() {
    return this.fullText.slice(0, this.visibleChars);
  }
}

function wrapText(ctx, text, maxWidth) {
  const words = text.split(" ");
  const lines = [];
  let line = "";
  for (const word of words) {
    const test = line ? `${line} ${word}` : word;
    if (ctx.measureText(test).width <= maxWidth) {
      line = test;
    } else {
      if (line) lines.push(line);
      line = word;
    }
  }
  if (line) lines.push(line);
  return lines.length ? lines : [""];
}

function drawSpeechBubble(ctx, cx, cy, speaker, text, color, showCursor, internalW, internalH) {
  const font = "11px Courier New, monospace";
  const fontLg = "bold 12px Courier New, monospace";
  ctx.font = font;

  const display =
    text + (showCursor && Math.floor(performance.now() / 400) % 2 === 0 ? "|" : "");
  const lines = wrapText(ctx, display, 140);
  const boxW = 168;
  const pad = 6;
  const lineH = 13;
  const boxH = pad * 2 + 14 + lines.length * lineH;

  let bx = Math.round(cx - boxW / 2);
  let by = Math.round(cy - boxH - 36);
  bx = Math.max(4, Math.min(bx, internalW - boxW - 4));
  by = Math.max(28, Math.min(by, internalH - boxH - 20));

  ctx.fillStyle = "#0c0e1c";
  ctx.fillRect(bx, by, boxW, boxH);
  ctx.strokeStyle = "#fff";
  ctx.lineWidth = 2;
  ctx.strokeRect(bx, by, boxW, boxH);
  ctx.strokeStyle = "#46466e";
  ctx.lineWidth = 1;
  ctx.strokeRect(bx + 3, by + 3, boxW - 6, boxH - 6);

  const tailCx = Math.max(bx + 12, Math.min(Math.round(cx), bx + boxW - 12));
  ctx.fillStyle = "#0c0e1c";
  ctx.beginPath();
  ctx.moveTo(tailCx - 6, by + boxH);
  ctx.lineTo(tailCx + 6, by + boxH);
  ctx.lineTo(tailCx, by + boxH + 8);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = "#fff";
  ctx.beginPath();
  ctx.moveTo(tailCx - 6, by + boxH);
  ctx.lineTo(tailCx, by + boxH + 8);
  ctx.moveTo(tailCx + 6, by + boxH);
  ctx.lineTo(tailCx, by + boxH + 8);
  ctx.stroke();

  ctx.font = fontLg;
  ctx.fillStyle = "#ffdc64";
  ctx.fillText(speaker.slice(0, 14), bx + pad, by + pad + 10);

  ctx.font = font;
  ctx.fillStyle = color;
  let y = by + pad + 24;
  for (const line of lines) {
    ctx.fillText(line, bx + pad, y);
    y += lineH;
  }

  return { bx, by, boxW, boxH };
}

window.TypewriterBubble = TypewriterBubble;
window.drawSpeechBubble = drawSpeechBubble;
