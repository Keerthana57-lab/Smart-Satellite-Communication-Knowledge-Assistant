# 🛰️ Smart Satellite Communication Knowledge Assistant

A full-featured AI chat assistant for satellite communication knowledge, powered by **IBM watsonx.ai** (Granite model).

---

## 🚀 Quick Start (Two Options)

### Option A — Open directly in browser (simplest)
1. Open `index.html` directly in your browser.
2. The app uses `corsproxy.io` to handle CORS for the IBM IAM token and watsonx API.
3. No installation required.

> ⚠️ Some browsers block mixed-content CORS. If you see auth errors, use Option B.

---

### Option B — Run with Node.js (recommended, no CORS issues)

**Prerequisites:** Node.js v18+ installed

```bash
# 1. Install dependencies
npm install

# 2. Start the server
npm start

# 3. Open in browser
http://localhost:3000
```

The Node.js server:
- Serves the frontend statically
- Proxies IBM IAM token requests (no CORS)
- Proxies watsonx.ai generation requests (no CORS)
- Caches IAM tokens to avoid repeated auth calls

---

## 🔑 Credentials (pre-configured)

| Setting | Value |
|---|---|
| IBM watsonx API Key | `EeJSqTWaKW6DWDYLy3Dtja5O4-3ADXb08vD0_cqEZj8K` |
| Project ID | `76c9083c-af6a-4340-8c49-7f1e69bba787` |
| Watsonx URL | `https://us-south.ml.cloud.ibm.com` |
| Model | `ibm/granite-13b-chat-v2` |

---

## 📁 Project Structure

```
satellite-assistant/
├── index.html      # Main HTML — layout, CDN imports, structure
├── style.css       # Full dark/light theme, responsive UI
├── app.js          # Frontend JS — Watsonx API, chat logic, starfield
├── server.js       # Node.js Express proxy server (Option B)
├── package.json    # Node.js dependencies
└── README.md       # This file
```

---

## 🛠️ Features

| Feature | Description |
|---|---|
| 🤖 IBM watsonx.ai | Granite 13B Chat v2 model |
| 🌌 Starfield animation | Animated star background |
| 📡 12 quick topics | Pre-built satellite communication queries |
| 🕘 Query history | Last 20 queries saved in sidebar |
| 📝 Markdown rendering | Full markdown with code syntax highlighting |
| 🌙/☀️ Dark/Light theme | Toggle with persistence via localStorage |
| 🌡️ Temperature control | Adjustable from 0–1 |
| 🔢 Token control | 100–2000 max tokens |
| ✏️ System prompt | Customizable AI persona |
| 📋 Copy responses | One-click copy to clipboard |
| 👍/👎 Feedback | Thumbs up/down on responses |
| ⌨️ Ctrl+Enter shortcut | Send message keyboard shortcut |
| 📱 Responsive | Mobile-friendly layout |
| 🔔 Toast notifications | Error and success notifications |

---

## 📦 Libraries Used

| Library | Purpose |
|---|---|
| IBM Carbon Design System | CSS design tokens |
| Axios | HTTP requests |
| Marked.js | Markdown → HTML rendering |
| DOMPurify | Sanitize rendered HTML |
| Highlight.js | Code syntax highlighting |
| Tippy.js + Popper.js | Tooltips |
| Animate.css | UI entrance animations |
| Font Awesome 6 | Icons |
| Express (Node) | Backend proxy server |
| Helmet (Node) | Security headers |
| express-rate-limit | API rate limiting |
| Morgan | Request logging |

---

## ⚙️ Environment Variables (optional override)

Create a `.env` file for custom configuration:

```env
PORT=3000
WATSONX_API_KEY=EeJSqTWaKW6DWDYLy3Dtja5O4-3ADXb08vD0_cqEZj8K
WATSONX_PROJECT_ID=76c9083c-af6a-4340-8c49-7f1e69bba787
WATSONX_URL=https://us-south.ml.cloud.ibm.com
MODEL_ID=ibm/granite-13b-chat-v2
```
