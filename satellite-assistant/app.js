/* ============================================================
   app.js — Smart Satellite Communication Knowledge Assistant
   IBM watsonx.ai Integration
   ============================================================ */

'use strict';

// ─────────────────────────────────────────────
// 1. CONFIGURATION
// ─────────────────────────────────────────────
// USE_LOCAL_PROXY: true only when the Node.js server.js proxy is running on port 3000.
// Python's http.server also runs on localhost, but doesn't expose /api/* routes —
// so we detect the Node server specifically by port 3000.
const USE_LOCAL_PROXY = (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
                        && window.location.port === '3000';

const CONFIG = {
  WATSONX_API_KEY:   'EeJSqTWaKW6DWDYLy3Dtja5O4-3ADXb08vD0_cqEZj8K',
  WATSONX_PROJECT_ID:'76c9083c-af6a-4340-8c49-7f1e69bba787',
  WATSONX_URL:       'https://us-south.ml.cloud.ibm.com',
  MODEL_ID:          'ibm/granite-13b-chat-v2',
  TOKEN_ENDPOINT:    'https://iam.cloud.ibm.com/identity/token',
  CORS_PROXY:        'https://corsproxy.io/?',
  // Local proxy endpoints (used only when Node server is running on :3000)
  LOCAL_GENERATE:    '/api/generate',
  LOCAL_TOKEN:       '/api/token',
};

// ─────────────────────────────────────────────
// 2. STATE
// ─────────────────────────────────────────────
const state = {
  iamToken:        null,
  tokenExpiry:     0,
  isLoading:       false,
  conversationHistory: [],
  temperature:     0.7,
  maxTokens:       800,
  systemPrompt:    '',
  theme:           'dark',
  history:         [],
};

// ─────────────────────────────────────────────
// 3. DOM REFERENCES
// ─────────────────────────────────────────────
const $chatWindow    = document.getElementById('chatWindow');
const $userInput     = document.getElementById('userInput');
const $sendBtn       = document.getElementById('sendBtn');
const $charCounter   = document.getElementById('charCounter');
const $statusDot     = document.getElementById('statusDot');
const $statusLabel   = document.getElementById('statusLabel');
const $clearBtn      = document.getElementById('clearBtn');
const $settingsBtn   = document.getElementById('settingsBtn');
const $settingsOverlay = document.getElementById('settingsOverlay');
const $closeSettings = document.getElementById('closeSettings');
const $tempSlider    = document.getElementById('tempSlider');
const $tempVal       = document.getElementById('tempVal');
const $tokenSlider   = document.getElementById('tokenSlider');
const $tokenVal      = document.getElementById('tokenVal');
const $systemPrompt  = document.getElementById('systemPrompt');
const $quickTopics   = document.getElementById('quickTopics');
const $historyList   = document.getElementById('historyList');
const $scrollBtn     = document.getElementById('scrollBtn');
const $toastContainer = document.getElementById('toastContainer');
const $darkThemeBtn  = document.getElementById('darkThemeBtn');
const $lightThemeBtn = document.getElementById('lightThemeBtn');
const $welcomeTime   = document.getElementById('welcomeTime');

// ─────────────────────────────────────────────
// 4. STARFIELD CANVAS
// ─────────────────────────────────────────────
(function initStarfield() {
  const canvas = document.getElementById('starfield');
  const ctx    = canvas.getContext('2d');
  let stars    = [];

  function resize() {
    canvas.width  = window.innerWidth;
    canvas.height = window.innerHeight;
    stars = Array.from({ length: 160 }, () => ({
      x:    Math.random() * canvas.width,
      y:    Math.random() * canvas.height,
      r:    Math.random() * 1.4 + 0.3,
      a:    Math.random(),
      speed:Math.random() * 0.3 + 0.05,
      dir:  Math.random() > 0.5 ? 1 : -1,
    }));
  }

  function draw() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (const s of stars) {
      s.a += s.speed * 0.008 * s.dir;
      if (s.a > 1 || s.a < 0) s.dir *= -1;
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(180,210,255,${s.a * 0.75})`;
      ctx.fill();
    }
    requestAnimationFrame(draw);
  }

  window.addEventListener('resize', resize);
  resize();
  draw();
})();

// ─────────────────────────────────────────────
// 5. TIPPY TOOLTIPS
// ─────────────────────────────────────────────
function initTooltips() {
  tippy('[data-tippy-content]', {
    placement: 'bottom',
    theme: 'translucent',
    arrow: true,
    animation: 'fade',
  });
}

// ─────────────────────────────────────────────
// 6. MARKED.JS CONFIGURATION
// ─────────────────────────────────────────────
marked.setOptions({
  highlight: (code, lang) => {
    if (lang && hljs.getLanguage(lang)) {
      return hljs.highlight(code, { language: lang }).value;
    }
    return hljs.highlightAuto(code).value;
  },
  breaks:   true,
  gfm:      true,
  pedantic: false,
});

function renderMarkdown(text) {
  const rawHtml = marked.parse(text || '');
  return DOMPurify.sanitize(rawHtml, {
    ALLOWED_TAGS: ['p','br','ul','ol','li','strong','em','code','pre','h1','h2','h3','h4',
                   'blockquote','table','thead','tbody','tr','th','td','hr','a','span','div'],
    ALLOWED_ATTR: ['href','class','target','rel'],
  });
}

// ─────────────────────────────────────────────
// 7. IAM TOKEN MANAGEMENT
// ─────────────────────────────────────────────
async function getIAMToken() {
  const now = Date.now() / 1000;
  if (state.iamToken && now < state.tokenExpiry - 60) {
    return state.iamToken;
  }

  setStatus('connecting', 'Authenticating…');
  try {
    if (USE_LOCAL_PROXY) {
      // Via Node.js backend proxy — no CORS issues
      const response = await axios.get(CONFIG.LOCAL_TOKEN, { timeout: 15000 });
      state.iamToken   = response.data.token;
      state.tokenExpiry = response.data.expires_at;
    } else {
      // Direct browser → IBM IAM via corsproxy.io
      const params = new URLSearchParams();
      params.append('grant_type', 'urn:ibm:params:oauth:grant-type:apikey');
      params.append('apikey', CONFIG.WATSONX_API_KEY);
      const response = await axios.post(
        CONFIG.CORS_PROXY + encodeURIComponent(CONFIG.TOKEN_ENDPOINT),
        params.toString(),
        {
          headers: { 'Content-Type': 'application/x-www-form-urlencoded', 'Accept': 'application/json' },
          timeout: 15000,
        }
      );
      state.iamToken   = response.data.access_token;
      state.tokenExpiry = now + response.data.expires_in;
    }
    setStatus('connected', 'Connected');
    return state.iamToken;

  } catch (err) {
    console.error('[IAM Token Error]', err);
    setStatus('error', 'Auth Failed');
    throw new Error('Failed to obtain IBM IAM token. Check your API key.');
  }
}

// ─────────────────────────────────────────────
// 8. WATSONX.AI API CALL
// ─────────────────────────────────────────────
async function callWatsonx(userMessage) {
  // Build conversation context prompt
  let promptText = `${state.systemPrompt}\n\n`;
  const recentHistory = state.conversationHistory.slice(-10);
  for (const msg of recentHistory) {
    promptText += msg.role === 'user'
      ? `Human: ${msg.content}\n`
      : `Assistant: ${msg.content}\n`;
  }
  promptText += `Human: ${userMessage}\nAssistant:`;

  try {
    let response;
    if (USE_LOCAL_PROXY) {
      // Via local Express proxy — cleanest approach
      response = await axios.post(
        CONFIG.LOCAL_GENERATE,
        {
          prompt:        promptText,
          temperature:   state.temperature,
          max_tokens:    state.maxTokens,
          system_prompt: state.systemPrompt,
        },
        { headers: { 'Content-Type': 'application/json' }, timeout: 60000 }
      );
      const generatedText = response.data?.response?.trim() || 'No response generated.';
      return generatedText;
    }

    // Direct browser call via corsproxy.io
    const token = await getIAMToken();
    const payload = {
      model_id: CONFIG.MODEL_ID,
      input:    promptText,
      parameters: {
        decoding_method:    'greedy',
        max_new_tokens:     state.maxTokens,
        temperature:        state.temperature,
        repetition_penalty: 1.1,
        stop_sequences:     ['Human:', '\n\nHuman:'],
      },
      project_id: CONFIG.WATSONX_PROJECT_ID,
    };
    const endpoint = `${CONFIG.WATSONX_URL}/ml/v1/text/generation?version=2023-05-29`;
    response = await axios.post(
      CONFIG.CORS_PROXY + encodeURIComponent(endpoint),
      payload,
      {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type':  'application/json',
          'Accept':        'application/json',
        },
        timeout: 60000,
      }
    );

    const result = response.data;
    const generatedText =
      result?.results?.[0]?.generated_text?.trim() ||
      result?.generated_text?.trim() ||
      'No response generated.';

    return generatedText;

  } catch (err) {
    console.error('[Watsonx API Error]', err);
    if (err.response) {
      const status = err.response.status;
      const detail = err.response.data?.errors?.[0]?.message || err.response.data?.message || '';
      if (status === 401) throw new Error('Authentication failed. Please check your API key.');
      if (status === 403) throw new Error('Access denied. Verify your project ID and permissions.');
      if (status === 429) throw new Error('Rate limit exceeded. Please wait a moment before retrying.');
      if (status >= 500) throw new Error(`IBM watsonx server error (${status}). Please try again.`);
      throw new Error(`API Error ${status}: ${detail || 'Unknown error'}`);
    }
    if (err.code === 'ECONNABORTED') throw new Error('Request timed out. Please try again.');
    throw new Error('Network error. Check your connection and try again.');
  }
}

// ─────────────────────────────────────────────
// 9. MESSAGE RENDERING
// ─────────────────────────────────────────────
function getTimeString() {
  return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function appendMessage(role, content, options = {}) {
  const { isError = false, isTyping = false } = options;

  const msgDiv = document.createElement('div');
  msgDiv.className = [
    'message',
    role === 'user' ? 'user-message' : 'assistant-message',
    isError ? 'error-message' : '',
    'animate__animated',
    'animate__fadeInUp',
  ].filter(Boolean).join(' ');

  const avatarIcon = role === 'user' ? 'fa-user-astronaut' : 'fa-satellite-dish';
  const senderName = role === 'user' ? 'You' : 'Satellite Assistant';
  const timeStr    = getTimeString();

  if (isTyping) {
    msgDiv.innerHTML = `
      <div class="msg-avatar"><i class="fas ${avatarIcon}"></i></div>
      <div class="msg-content">
        <div class="msg-header">
          <span class="msg-sender">${senderName}</span>
          <span class="msg-time">${timeStr}</span>
        </div>
        <div class="msg-body">
          <div class="typing-indicator">
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
          </div>
        </div>
      </div>
    `;
  } else {
    const bodyContent = role === 'assistant'
      ? renderMarkdown(content)
      : `<p>${escapeHtml(content)}</p>`;

    msgDiv.innerHTML = `
      <div class="msg-avatar"><i class="fas ${avatarIcon}"></i></div>
      <div class="msg-content">
        <div class="msg-header">
          <span class="msg-sender">${senderName}</span>
          <span class="msg-time">${timeStr}</span>
        </div>
        <div class="msg-body">${bodyContent}</div>
        ${role === 'assistant' ? `
        <div class="msg-actions">
          <button class="action-btn copy-btn" data-tippy-content="Copy response">
            <i class="fas fa-copy"></i> Copy
          </button>
          <button class="action-btn" data-tippy-content="Good response" onclick="showToast('Thanks for the feedback!','success')">
            <i class="fas fa-thumbs-up"></i>
          </button>
          <button class="action-btn" data-tippy-content="Bad response" onclick="showToast('Feedback noted, we\'ll improve!','info')">
            <i class="fas fa-thumbs-down"></i>
          </button>
        </div>` : ''}
      </div>
    `;
  }

  $chatWindow.appendChild(msgDiv);
  scrollToBottom();

  // Bind copy button
  const copyBtn = msgDiv.querySelector('.copy-btn');
  if (copyBtn) {
    copyBtn.addEventListener('click', () => {
      navigator.clipboard.writeText(content).then(() => {
        showToast('Response copied to clipboard', 'success');
      });
    });
  }

  // Re-init tooltips on new elements
  setTimeout(() => {
    tippy(msgDiv.querySelectorAll('[data-tippy-content]'), {
      placement: 'top',
      theme: 'translucent',
      animation: 'fade',
    });
    // Apply highlight.js to code blocks
    msgDiv.querySelectorAll('pre code').forEach(el => hljs.highlightElement(el));
  }, 50);

  return msgDiv;
}

function escapeHtml(text) {
  const map = { '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#039;' };
  return text.replace(/[&<>"']/g, m => map[m]);
}

function scrollToBottom(smooth = true) {
  $chatWindow.scrollTo({
    top:      $chatWindow.scrollHeight,
    behavior: smooth ? 'smooth' : 'instant',
  });
}

// ─────────────────────────────────────────────
// 10. SEND MESSAGE FLOW
// ─────────────────────────────────────────────
async function sendMessage(userText) {
  userText = (userText || $userInput.value).trim();
  if (!userText || state.isLoading) return;

  state.isLoading = true;
  $sendBtn.disabled = true;
  $userInput.value  = '';
  updateCharCounter();
  autoResizeInput();

  // Append user message
  appendMessage('user', userText);

  // Add to conversation history
  state.conversationHistory.push({ role: 'user', content: userText });

  // Add to query history
  addToHistory(userText);

  // Show typing indicator
  const typingEl = appendMessage('assistant', '', { isTyping: true });

  try {
    const response = await callWatsonx(userText);

    // Remove typing indicator
    typingEl.remove();

    // Append assistant response
    appendMessage('assistant', response);

    // Add to conversation history
    state.conversationHistory.push({ role: 'assistant', content: response });

  } catch (err) {
    typingEl.remove();
    appendMessage('assistant', `⚠️ **Error:** ${err.message}\n\n*Please check your connection and credentials, then try again.*`, { isError: true });
    setStatus('error', 'Error');
    setTimeout(() => setStatus('connected', 'Connected'), 4000);
    showToast(err.message, 'error');
  } finally {
    state.isLoading   = false;
    $sendBtn.disabled = false;
    $userInput.focus();
  }
}

// ─────────────────────────────────────────────
// 11. STATUS INDICATOR
// ─────────────────────────────────────────────
function setStatus(type, label) {
  $statusLabel.textContent = label;
  $statusDot.className     = 'status-dot';
  if (type === 'error')      $statusDot.classList.add('error');
  if (type === 'connecting') $statusDot.style.background = 'var(--yellow)';
  else                       $statusDot.style.background = '';
}

// ─────────────────────────────────────────────
// 12. HISTORY
// ─────────────────────────────────────────────
function addToHistory(query) {
  if (state.history.includes(query)) return;
  state.history.unshift(query);
  if (state.history.length > 20) state.history.pop();
  renderHistory();
}

function renderHistory() {
  $historyList.innerHTML = '';
  if (state.history.length === 0) {
    $historyList.innerHTML = '<li class="history-empty">No history yet</li>';
    return;
  }
  for (const q of state.history) {
    const li = document.createElement('li');
    li.className = 'history-item';
    li.textContent = q.length > 42 ? q.slice(0, 42) + '…' : q;
    li.title = q;
    li.addEventListener('click', () => sendMessage(q));
    $historyList.appendChild(li);
  }
}

// ─────────────────────────────────────────────
// 13. TOAST NOTIFICATIONS
// ─────────────────────────────────────────────
function showToast(message, type = 'info', duration = 3500) {
  const toast = document.createElement('div');
  const icons = { success: 'fa-check-circle', error: 'fa-exclamation-circle', info: 'fa-info-circle' };
  toast.className = `toast ${type}`;
  toast.innerHTML = `<i class="fas ${icons[type] || icons.info}"></i> ${escapeHtml(message)}`;
  $toastContainer.appendChild(toast);
  setTimeout(() => { toast.style.opacity = '0'; toast.style.transition = 'opacity 0.4s'; setTimeout(() => toast.remove(), 400); }, duration);
}

// ─────────────────────────────────────────────
// 14. INPUT HANDLERS
// ─────────────────────────────────────────────
function updateCharCounter() {
  const len = $userInput.value.length;
  $charCounter.textContent = `${len} / 4000`;
  $charCounter.style.color = len > 3800 ? 'var(--red)' : len > 3200 ? 'var(--yellow)' : '';
}

function autoResizeInput() {
  $userInput.style.height = 'auto';
  $userInput.style.height = Math.min($userInput.scrollHeight, 120) + 'px';
}

$userInput.addEventListener('input', () => {
  updateCharCounter();
  autoResizeInput();
});

$userInput.addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
    e.preventDefault();
    sendMessage();
  }
});

$sendBtn.addEventListener('click', () => sendMessage());

// ─────────────────────────────────────────────
// 15. QUICK TOPIC CHIPS
// ─────────────────────────────────────────────
document.querySelectorAll('.chip').forEach(chip => {
  chip.addEventListener('click', () => {
    sendMessage(chip.dataset.query);
  });
});

// ─────────────────────────────────────────────
// 16. SETTINGS PANEL
// ─────────────────────────────────────────────
$settingsBtn.addEventListener('click', () => {
  $settingsOverlay.classList.remove('hidden');
});
$closeSettings.addEventListener('click', () => {
  $settingsOverlay.classList.add('hidden');
});
$settingsOverlay.addEventListener('click', e => {
  if (e.target === $settingsOverlay) $settingsOverlay.classList.add('hidden');
});

$tempSlider.addEventListener('input', () => {
  state.temperature = parseFloat($tempSlider.value);
  $tempVal.textContent = state.temperature.toFixed(2);
});

$tokenSlider.addEventListener('input', () => {
  state.maxTokens = parseInt($tokenSlider.value);
  $tokenVal.textContent = state.maxTokens;
});

$systemPrompt.addEventListener('input', () => {
  state.systemPrompt = $systemPrompt.value;
});

// ─────────────────────────────────────────────
// 17. THEME SWITCHER
// ─────────────────────────────────────────────
function applyTheme(theme) {
  state.theme = theme;
  document.body.classList.toggle('light-theme', theme === 'light');
  $darkThemeBtn.classList.toggle('active',  theme === 'dark');
  $lightThemeBtn.classList.toggle('active', theme === 'light');
  localStorage.setItem('satellite_theme', theme);
}

$darkThemeBtn.addEventListener('click',  () => applyTheme('dark'));
$lightThemeBtn.addEventListener('click', () => applyTheme('light'));

// ─────────────────────────────────────────────
// 18. CLEAR CONVERSATION
// ─────────────────────────────────────────────
$clearBtn.addEventListener('click', () => {
  if (!confirm('Clear conversation history?')) return;
  // Remove all messages except welcome
  const msgs = $chatWindow.querySelectorAll('.message:not(.welcome-msg)');
  msgs.forEach(m => m.remove());
  state.conversationHistory = [];
  showToast('Conversation cleared', 'info');
});

// ─────────────────────────────────────────────
// 19. SCROLL BUTTON
// ─────────────────────────────────────────────
$chatWindow.addEventListener('scroll', () => {
  const distFromBottom = $chatWindow.scrollHeight - $chatWindow.scrollTop - $chatWindow.clientHeight;
  $scrollBtn.classList.toggle('hidden', distFromBottom < 150);
});
$scrollBtn.addEventListener('click', () => scrollToBottom());

// ─────────────────────────────────────────────
// 20. INIT
// ─────────────────────────────────────────────
function init() {
  // Set welcome time
  $welcomeTime.textContent = getTimeString();

  // Load saved theme
  const savedTheme = localStorage.getItem('satellite_theme') || 'dark';
  applyTheme(savedTheme);

  // Init system prompt state
  state.systemPrompt = $systemPrompt.value;

  // Init tooltips
  initTooltips();

  // Warm-up token (non-blocking)
  getIAMToken().catch(() => {
    setStatus('error', 'Auth Error');
    showToast('Could not connect to IBM watsonx.ai — check credentials', 'error', 6000);
  });

  // Focus input
  $userInput.focus();

  console.info(
    '%c🛰️ Satellite Assistant%c initialized | IBM watsonx.ai',
    'color:#1a73e8;font-weight:bold;font-size:14px',
    'color:#8b949e;font-size:12px'
  );
}

document.addEventListener('DOMContentLoaded', init);
