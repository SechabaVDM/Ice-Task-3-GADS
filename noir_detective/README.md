# Noir Detective

A retro 2D noir game — walk the city, find the dead, press **E** to talk. Speech bubbles appear **on the bodies** with a **typewriter effect**. Ghost replies use **[Ollama](https://ollama.com/)** when running locally.

## Play in the browser (main version)

The game is **HTML + JavaScript** — no Python required to play.

1. Open a terminal in the `noir_detective` folder.
2. Start a local web server (required for ES modules):

   ```powershell
   python -m http.server 8080
   ```

   Or in Cursor: install **Live Server** and “Open with Live Server” on `index.html`.

3. Open **http://localhost:8080** in your browser.

4. Optional — AI ghost dialogue:

   ```powershell
   ollama serve
   ollama pull llama3.2
   ```

## Controls

| Key | Action |
|-----|--------|
| **W A S D** | Move |
| **E** | Talk to nearby body |
| **1–4** | Preset questions |
| **C** | Type your own question |
| **Space** | Skip typewriter |
| **Esc** | Close dialogue |

## Project layout

```
noir_detective/
├── index.html          ← open via local server
├── css/game.css
├── js/
│   ├── main.js         ← entry
│   ├── game.js         ← canvas engine
│   ├── speech-bubble.js
│   ├── ollama.js
│   └── world-data.js
├── play_2d.py          ← legacy Python/pygame version
└── main.py             ← legacy text-mode version
```

## Legacy Python versions

- `python play_2d.py` — pygame 2D (needs `pip install pygame`)
- `python main.py` — terminal text adventure (optional GGUF via llama-cpp)

Progress saves in the browser via **localStorage** (HTML) or JSON files (Python).
