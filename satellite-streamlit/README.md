# 🛰️ Smart Satellite Communication Knowledge Assistant

> An AI-powered domain-specific knowledge assistant for satellite communication technology, built with **IBM watsonx.ai**, **Streamlit**, and **Flask**.

---

## 📌 Project Overview

The **Smart Satellite Communication Knowledge Assistant** is an intelligent chatbot that answers expert-level questions about satellite communication systems. It leverages IBM's **Granite 13B Chat** large language model via the **watsonx.ai** platform to provide detailed, accurate, and professional responses.

**Domain:** Satellite & Space Communication Technology  
**AI Backend:** IBM watsonx.ai (Granite 13B Chat v2)  
**Frontend:** Streamlit  
**API Proxy:** Flask  

---

## 🌐 Live Demo

| Service | URL |
|---|---|
| Streamlit App | http://localhost:8501 |
| Flask API | http://localhost:5000 |

---

## ✨ Features

| Feature | Description |
|---|---|
| 💬 **AI Chat** | Conversational interface powered by IBM watsonx.ai Granite 13B |
| ⚡ **12 Quick Topics** | One-click topic chips for orbital types, DVB-S2, CCSDS, link budgets, etc. |
| 📚 **Reference Data** | Frequency band tables, orbit comparison, DVB-S2 MODCOD table, link budget formulas |
| 📈 **Visualizations** | Interactive Plotly charts — orbit comparison, latency, frequency spectrum, MODCOD scatter |
| ⚙️ **Model Controls** | Adjustable temperature and max tokens sliders |
| 📊 **Session Stats** | Live query count and token usage tracking |
| 🌙 **Dark Theme** | Full space-inspired dark UI with custom CSS |
| 🔁 **Dual-mode API** | Uses Flask proxy if running; falls back to direct watsonx.ai call |

---

## 🛰️ Knowledge Domain

| Sub-Domain | Topics |
|---|---|
| **Orbital Mechanics** | LEO, MEO, GEO, HEO — altitudes, coverage, latency trade-offs |
| **RF Communications** | Frequency bands (L/S/C/X/Ku/Ka/Q-V), antenna design, link budgets |
| **Protocols** | DVB-S2, DVB-S2X, CCSDS, TCP/IP over satellite, VSAT |
| **Signal Processing** | BPSK, QPSK, 8PSK, 16APSK modulation; LDPC/Turbo FEC; MODCOD |
| **Ground Systems** | Ground station operations, antenna tracking, TT&C |
| **Security** | TRANSEC, COMSEC, AES encryption, key management |
| **Satellite Internet** | Starlink, OneWeb, Kuiper — constellations and HTS architecture |
| **Signal Propagation** | Rain fade, atmospheric absorption, Doppler shift, scintillation |

---

## 📁 Project Structure

```
satellite-streamlit/
├── app.py              ← Streamlit frontend (UI, charts, chat)
├── flask_api.py        ← Flask proxy backend (IBM IAM + watsonx.ai)
├── requirements.txt    ← Python dependencies
├── start.bat           ← One-click Windows launcher
├── env_config.txt      ← Credentials reference
├── README.md           ← This file
└── .vscode/
    ├── tasks.json      ← VS Code run tasks
    ├── launch.json     ← VS Code debug configs
    └── settings.json   ← VS Code workspace settings
```

---

## ⚙️ Prerequisites

- **Python 3.12+** — [Download](https://www.python.org/downloads/)
- **pip** — comes with Python
- **IBM watsonx.ai account** — [IBM Cloud](https://cloud.ibm.com)

---

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/Keerthana57-lab/Smart-Satellite-Communication-Knowledge-Assistant.git
cd Smart-Satellite-Communication-Knowledge-Assistant
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the app

**Option A — Double-click launcher (Windows)**
```
start.bat
```

**Option B — Manual (two terminals)**

Terminal 1 — Flask API:
```bash
py -3.12 flask_api.py
```

Terminal 2 — Streamlit:
```bash
py -3.12 -m streamlit run app.py --server.port 8501 --theme.base dark
```

**Option C — VS Code**
1. Open folder in VS Code
2. Press `Ctrl + Shift + P` → `Tasks: Run Task`
3. Select **🚀 Run Full App (Flask + Streamlit)**

### 4. Open in browser

```
http://localhost:8501
```

---

## 🔑 IBM watsonx.ai Credentials

| Setting | Value |
|---|---|
| API Key | Configured in `flask_api.py` / `app.py` |
| Project ID | `76c9083c-af6a-4340-8c49-7f1e69bba787` |
| Region URL | `https://us-south.ml.cloud.ibm.com` |
| Model | `ibm/granite-13b-chat-v2` |

> **Note:** To use your own credentials, update the constants at the top of `app.py` and `flask_api.py`, or set environment variables.

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `streamlit` | Web UI framework |
| `flask` | API proxy server |
| `flask-cors` | Cross-origin request handling |
| `ibm-watsonx-ai` | IBM watsonx.ai SDK |
| `requests` | HTTP client |
| `plotly` | Interactive charts |
| `pandas` | Data tables |
| `python-dotenv` | Environment variable loading |
| `Pillow` | Image processing |

---

## 📸 Screenshots

### 💬 Chat Interface
> Ask any satellite communication question and get expert AI-powered answers.

### 📚 Reference Data Tab
> Frequency band tables, orbit comparison, MODCOD reference, link budget formulas.

### 📈 Visualizations Tab
> Interactive Plotly charts for orbit types, latency, frequency spectrum, and MODCOD efficiency.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────┐
│         Streamlit Frontend          │
│         (app.py · :8501)            │
│  Chat UI | Reference | Charts       │
└──────────────┬──────────────────────┘
               │ HTTP POST /generate
               ▼
┌─────────────────────────────────────┐
│         Flask API Backend           │
│         (flask_api.py · :5000)      │
│  IAM Token Cache | Proxy Requests   │
└──────────────┬──────────────────────┘
               │ Bearer Token + JSON
               ▼
┌─────────────────────────────────────┐
│         IBM watsonx.ai              │
│   us-south.ml.cloud.ibm.com         │
│   ibm/granite-13b-chat-v2           │
└─────────────────────────────────────┘
```

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m "Add my feature"`
4. Push: `git push origin feature/my-feature`
5. Open a Pull Request

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 👩‍💻 Author

**Keerthana**  
📧 keerthana.v231@gmail.com  
🔗 [GitHub](https://github.com/Keerthana57-lab)

---

<div align="center">
  <sub>Built with ❤️ using IBM watsonx.ai · Streamlit · Flask · Python</sub>
</div>
