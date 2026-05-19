# Self-Learning AI Engineer

An autonomous AI agent that continuously researches software engineering topics, writes practice code, validates it, and builds a persistent knowledge base — all running **100% locally** with no external API keys.

> **Honest scope:** This system does not retrain model weights. It builds a structured knowledge base (RAG + episodic memory) on top of a local Ollama model. Think of it as giving the AI a self-updating notebook it can reference for future reasoning.

---

## How It Works

```
Web Search (Wikipedia API)
        ↓
Researcher Agent  →  synthesises pages into structured notes
        ↓
Builder Agent     →  writes a practice code exercise
        ↓
Validator Agent   →  reviews for correctness & security
        ↓
SQLite Knowledge Base  (persists across restarts)
        ↓
Monitoring Dashboard  at http://localhost:8080
```

The system works through **81 curriculum topics** across 3 phases:

| Phase | Topics | Examples |
|-------|--------|---------|
| 1 — CS Foundations | 26 | Linear Algebra, Algorithms, OS, Networking |
| 2 — Languages & Tools | 19 | Python, Go, Rust, SQL, Bash, Docker |
| 3 — Specialisation | 36 | MLOps, Kubernetes, Security, Cloud, AI Safety |

---

## Requirements

| Requirement | Notes |
|-------------|-------|
| Python 3.11+ | 3.14 tested |
| [Ollama](https://ollama.com) | Local LLM runtime |
| 8 GB RAM minimum | 16 GB+ recommended |
| GPU optional | CPU works, but is slow (~0.6 tok/s on i5) |

---

## Quick Start

### 1. Install Ollama and pull a model

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull the default model (~4.7 GB)
ollama pull qwen2.5-coder:7b

# Lighter option for weak hardware (~2 GB)
ollama pull qwen2.5-coder:3b
```

### 2. Clone and configure

```bash
git clone git@github.com:codepromaxtech/Self-Learning-AI-Engineer.git
cd Self-Learning-AI-Engineer

# Copy and edit config
cp .env.example .env
nano .env        # adjust AI_MODEL, MONITOR_PORT, etc.
```

### 3. Install Python dependencies

```bash
# Using uv (fast, recommended)
pip install uv
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt

# Or standard pip
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Run

```bash
# Start server + auto-begin training
python3 main.py --train

# Start server only (no training, use dashboard to start)
python3 main.py
```

Open **http://localhost:8080** for the monitoring dashboard.

---

## Auto-Start on Boot (Linux / systemd)

```bash
sudo nano /etc/systemd/system/ai-engineer.service
```

Paste:

```ini
[Unit]
Description=Autonomous Self-Learning AI Engineer
After=network.target ollama.service
Wants=ollama.service

[Service]
Type=simple
User=YOUR_USER
WorkingDirectory=/path/to/Self-Learning-AI-Engineer
ExecStart=/path/to/Self-Learning-AI-Engineer/.venv/bin/python3 main.py --train
Restart=on-failure
RestartSec=15
StandardOutput=append:/var/log/ai-engineer.log
StandardError=append:/var/log/ai-engineer.log

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now ai-engineer.service
sudo systemctl status ai-engineer.service
```

---

## Configuration Reference (`.env`)

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_URL` | `http://localhost:11434` | Ollama API endpoint |
| `AI_MODEL` | `qwen2.5-coder:7b` | Model name (must be pulled in Ollama) |
| `MONITOR_HOST` | `0.0.0.0` | Dashboard bind address |
| `MONITOR_PORT` | `8080` | Dashboard port |
| `DATABASE_URL` | `sqlite+aiosqlite:///data/ai_engineer.db` | SQLite path or PostgreSQL DSN |
| `SECRET_KEY` | *(set this)* | Session signing key |
| `AUTO_ADVANCE_PHASES` | `false` | Auto-progress through phases |
| `REQUIRE_HITL` | `true` | Human approval gate for risky actions |
| `SEARCH_RESULTS_PER_QUERY` | `4` | Wikipedia results per search query |
| `PAGES_TO_FETCH_PER_QUERY` | `1` | Pages fully fetched per query |

**Choosing a model:**

| Hardware | Recommended model | Speed |
|----------|-------------------|-------|
| CPU only (4–8 cores) | `qwen2.5-coder:7b` | ~0.5–2 tok/s |
| CPU only (weak) | `qwen2.5-coder:3b` | ~1–4 tok/s |
| GPU 8 GB VRAM | `qwen2.5-coder:14b` | ~15–30 tok/s |
| GPU 16 GB VRAM | `qwen2.5-coder:32b` | ~10–20 tok/s |

---

## Project Structure

```
.
├── main.py                  # Entry point
├── config.py                # Settings (reads from .env)
├── database.py              # SQLAlchemy models & DB init
├── requirements.txt
├── .env.example             # Config template
│
├── agents/
│   ├── base.py              # OllamaClient + BaseAgent
│   ├── orchestrator.py      # Coordinates all agents
│   ├── researcher.py        # Web search + LLM synthesis
│   ├── builder.py           # Code exercise generation
│   └── validator.py         # Security + quality review
│
├── core/
│   ├── events.py            # Async event bus
│   └── state.py             # Task states, risk tiers
│
├── tools/
│   └── web.py               # Wikipedia search + page fetch
│
├── training/
│   └── curriculum.py        # 81-topic learning plan
│
├── memory/
│   └── manager.py           # Working + episodic memory
│
├── monitoring/
│   ├── server.py            # FastAPI app
│   └── api/                 # REST endpoints
│       ├── training.py
│       ├── agents.py
│       ├── audit.py
│       ├── journal.py
│       └── resources.py
│
├── ui/
│   ├── index.html           # Dashboard (9 tabs)
│   ├── app.js               # Dashboard JS
│   └── style.css            # Dark theme
│
└── data/
    └── ai_engineer.db       # SQLite knowledge base (auto-created)
```

---

## Dashboard Tabs

| Tab | What it shows |
|-----|---------------|
| Dashboard | Live CPU/RAM, progress bars, current topic |
| Training | All 81 topics grouped by phase with scores |
| Learning Journal | Live stream of what the AI is studying |
| Agents | Researcher / Builder / Validator / Orchestrator status |
| Events | Raw event stream |
| Memory | Knowledge base entries + reflections |
| Audit Log | Action history |
| Resources | Server CPU, RAM, disk, network, top processes |
| Approvals | Human-in-the-loop approval queue |

---

## Key Design Decisions

**Why not Anthropic / OpenAI?**
Fully local — no API keys, no costs, no data leaving your server.

**Why Wikipedia for web search?**
DuckDuckGo and Bing block data-center IPs. Wikipedia's API works from any IP, no key needed, and covers all CS topics in the curriculum.

**Why does it run slow on CPU?**
A 7B-parameter model at 4-bit quantisation requires ~3.5 GB RAM. On CPU, generation is ~0.5–2 tokens/second. A GPU speeds this up 10–50×. Despite the speed, every topic *does* complete and the knowledge base *does* grow.

**Why `read=None` in the HTTP client?**
Ollama evaluates the full input prompt before generating the first token. On CPU this takes minutes. A fixed read-timeout would fire before generation starts; `read=None` means "wait as long as needed for each chunk."

---

## Extending the Curriculum

Edit `training/curriculum.py` — add a `CurriculumTopic` to any phase:

```python
CurriculumTopic(
    phase=3,
    category="Your Category",
    topic="Your Topic",
    subtopics=["subtopic 1", "subtopic 2"],
    competency_check="What the AI should be able to do after learning this",
    depth="intermediate",   # foundational | intermediate | advanced | expert
)
```

---

## Troubleshooting

**Topics keep failing (score 0%)**
- Check Ollama is running: `curl http://localhost:11434/api/tags`
- Check logs: `sudo journalctl -u ai-engineer -f`
- Ollama may still be loading the model on first start — wait 30 s and retry

**Dashboard shows `—%` for CPU/RAM**
- Hard-refresh the browser (Ctrl+Shift+R) to bypass cached JS

**Web search returns 0 results**
- Expected on data-center IPs for DuckDuckGo — the system falls back to Wikipedia automatically

**Port 8080 already in use**
- Set `MONITOR_PORT=9090` (or any free port) in `.env`

---

## License

MIT
