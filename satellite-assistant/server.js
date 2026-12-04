/**
 * server.js — Express proxy server for Smart Satellite Communication
 * Knowledge Assistant (IBM watsonx.ai backend)
 *
 * This server:
 *  1. Serves the static frontend (index.html, style.css, app.js)
 *  2. Provides /api/token   → exchanges API key for IAM Bearer token
 *  3. Provides /api/generate → proxies text generation to watsonx.ai
 *  4. Avoids CORS issues since the browser talks only to localhost
 */

require('dotenv').config();
const express     = require('express');
const axios       = require('axios');
const cors        = require('cors');
const helmet      = require('helmet');
const morgan      = require('morgan');
const rateLimit   = require('express-rate-limit');
const path        = require('path');

const app  = express();
const PORT = process.env.PORT || 3000;

// ─── Config ───────────────────────────────────────────────────────────────────
const WATSONX_API_KEY    = process.env.WATSONX_API_KEY    || 'EeJSqTWaKW6DWDYLy3Dtja5O4-3ADXb08vD0_cqEZj8K';
const WATSONX_PROJECT_ID = process.env.WATSONX_PROJECT_ID || '76c9083c-af6a-4340-8c49-7f1e69bba787';
const WATSONX_URL        = process.env.WATSONX_URL        || 'https://us-south.ml.cloud.ibm.com';
const IAM_TOKEN_URL      = 'https://iam.cloud.ibm.com/identity/token';
const MODEL_ID           = process.env.MODEL_ID           || 'ibm/granite-13b-chat-v2';

// ─── Token cache ──────────────────────────────────────────────────────────────
let cachedToken  = null;
let tokenExpiry  = 0;

async function getIAMToken() {
  const now = Math.floor(Date.now() / 1000);
  if (cachedToken && now < tokenExpiry - 60) return cachedToken;

  const params = new URLSearchParams();
  params.append('grant_type', 'urn:ibm:params:oauth:grant-type:apikey');
  params.append('apikey', WATSONX_API_KEY);

  const response = await axios.post(IAM_TOKEN_URL, params.toString(), {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    timeout: 15000,
  });

  cachedToken = response.data.access_token;
  tokenExpiry = now + response.data.expires_in;
  return cachedToken;
}

// ─── Middleware ────────────────────────────────────────────────────────────────
app.use(morgan('dev'));
app.use(cors({ origin: '*' }));
app.use(express.json({ limit: '10kb' }));
app.use(helmet({
  contentSecurityPolicy: {
    directives: {
      defaultSrc:  ["'self'"],
      scriptSrc:   ["'self'", "'unsafe-inline'", "https://cdn.jsdelivr.net", "https://cdnjs.cloudflare.com",
                    "https://unpkg.com"],
      styleSrc:    ["'self'", "'unsafe-inline'", "https://cdn.jsdelivr.net", "https://cdnjs.cloudflare.com",
                    "https://unpkg.com"],
      fontSrc:     ["'self'", "https://cdnjs.cloudflare.com", "https://fonts.gstatic.com"],
      connectSrc:  ["'self'", "https://iam.cloud.ibm.com", "https://us-south.ml.cloud.ibm.com"],
      imgSrc:      ["'self'", "data:"],
    },
  },
}));

// Rate limiting — 60 requests per minute per IP
const limiter = rateLimit({ windowMs: 60 * 1000, max: 60, message: { error: 'Too many requests' } });
app.use('/api', limiter);

// ─── Static Frontend ──────────────────────────────────────────────────────────
app.use(express.static(path.join(__dirname), {
  index: 'index.html',
  extensions: ['html'],
}));

// ─── API: Health check ────────────────────────────────────────────────────────
app.get('/api/health', (req, res) => {
  res.json({
    status:    'ok',
    model:     MODEL_ID,
    region:    'us-south',
    timestamp: new Date().toISOString(),
  });
});

// ─── API: Token endpoint ──────────────────────────────────────────────────────
app.get('/api/token', async (req, res) => {
  try {
    const token = await getIAMToken();
    res.json({ token, expires_at: tokenExpiry });
  } catch (err) {
    console.error('[Token Error]', err.message);
    res.status(502).json({ error: 'Failed to obtain IAM token', details: err.message });
  }
});

// ─── API: Text generation ─────────────────────────────────────────────────────
app.post('/api/generate', async (req, res) => {
  const { prompt, temperature = 0.7, max_tokens = 800, system_prompt } = req.body;

  if (!prompt || typeof prompt !== 'string') {
    return res.status(400).json({ error: 'Missing or invalid "prompt" field' });
  }

  try {
    const token = await getIAMToken();

    const fullPrompt = system_prompt
      ? `${system_prompt}\n\n${prompt}`
      : prompt;

    const payload = {
      model_id: MODEL_ID,
      input:    fullPrompt,
      parameters: {
        decoding_method:    'greedy',
        max_new_tokens:     Math.min(Math.max(parseInt(max_tokens) || 800, 100), 2000),
        temperature:        Math.min(Math.max(parseFloat(temperature) || 0.7, 0), 1),
        repetition_penalty: 1.1,
        stop_sequences:     ['Human:', '\n\nHuman:'],
      },
      project_id: WATSONX_PROJECT_ID,
    };

    const endpoint = `${WATSONX_URL}/ml/v1/text/generation?version=2023-05-29`;
    const response = await axios.post(endpoint, payload, {
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type':  'application/json',
        'Accept':        'application/json',
      },
      timeout: 60000,
    });

    const generated = response.data?.results?.[0]?.generated_text?.trim() ||
                      response.data?.generated_text?.trim() ||
                      '';

    res.json({
      response:   generated,
      model:      MODEL_ID,
      input_tokens:  response.data?.results?.[0]?.input_token_count  || 0,
      output_tokens: response.data?.results?.[0]?.generated_token_count || 0,
    });

  } catch (err) {
    console.error('[Generate Error]', err.response?.data || err.message);
    const status  = err.response?.status  || 502;
    const message = err.response?.data?.errors?.[0]?.message || err.message;
    res.status(status).json({ error: message });
  }
});

// ─── Catch-all → index.html ───────────────────────────────────────────────────
app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, 'index.html'));
});

// ─── Start ────────────────────────────────────────────────────────────────────
app.listen(PORT, () => {
  console.log(`\n🛰️  Satellite Communication Assistant`);
  console.log(`   Server running at http://localhost:${PORT}`);
  console.log(`   Model: ${MODEL_ID}`);
  console.log(`   Region: us-south (IBM watsonx.ai)\n`);
});

module.exports = app;
