const OLLAMA_URL = "http://localhost:11434/api/generate";
const TAGS_URL = "http://localhost:11434/api/tags";

async function checkOllama() {
  try {
    const res = await fetch(TAGS_URL, { method: "GET" });
    return res.ok;
  } catch {
    return false;
  }
}

const FALLBACK = [
  "Cold... the water took me before I could scream.",
  "A blade between the ribs. I never saw their face.",
  "The glass was poisoned. I trusted the wrong hand.",
  "One shot. Midnight. The safe stood open.",
  "The rope bit deep. I knew too much.",
];

async function ghostReply(model, victimName, deathCanon, question, priorLines = []) {
  const history =
    priorLines.length > 0
      ? "Previous things you already said:\n" + priorLines.slice(-4).join("\n")
      : "";

  const prompt = `You are the ghost of ${victimName}, speaking to a detective in a noir city.
RULES (strict):
- You may ONLY talk about how you died, when you died, where, and who might have killed you.
- Do NOT discuss unrelated topics.
- If asked something else, refuse briefly and repeat a detail about your death.
- 1 or 2 sentences only. First person. Haunted tone.

Truth of your death (stay consistent):
${deathCanon}

${history}

Detective asks: "${question}"

Ghost:`;

  try {
    const res = await fetch(OLLAMA_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model,
        prompt,
        stream: false,
        options: { temperature: 0.7, num_predict: 120 },
      }),
    });
    if (!res.ok) throw new Error("Ollama error");
    const data = await res.json();
    const text = (data.response || "").trim();
    return text || fallbackLine();
  } catch {
    return fallbackLine() + " (Start Ollama: ollama serve)";
  }
}

function fallbackLine() {
  return FALLBACK[Math.floor(Math.random() * FALLBACK.length)];
}

window.checkOllama = checkOllama;
window.ghostReply = ghostReply;
