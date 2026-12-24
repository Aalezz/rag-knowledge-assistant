const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

const failure = async (response) => {
  const body = await response.json().catch(() => ({}));
  return new Error(typeof body.detail === 'string' ? body.detail : `Request failed (${response.status}).`);
};

export const uploadDocument = async (file) => {
  const form = new FormData();
  form.append('file', file);
  const response = await fetch(`${BASE}/ingest`, { method: 'POST', body: form });
  if (!response.ok) throw await failure(response);
  return response.json();
};

// Calls onToken for each piece of text and resolves with the final event, which carries the sources.
export const streamMessage = async (question, sessionId, onToken) => {
  const response = await fetch(`${BASE}/chat/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, session_id: sessionId }),
  });
  if (!response.ok) throw await failure(response);

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = '';
  for (;;) {
    const { done, value } = await reader.read();
    if (done) throw new Error('The connection closed before the answer was complete.');
    // A network chunk can end in the middle of an event, so keep the unfinished part for the next one.
    buffer += value;
    const events = buffer.split('\n\n');
    buffer = events.pop();
    for (const event of events) {
      const data = JSON.parse(event.slice('data: '.length));
      if (data.error) throw new Error(data.error);
      if (data.done) return data;
      onToken(data.token);
    }
  }
};

export const clearSession = (sessionId) => fetch(`${BASE}/chat/${sessionId}`, { method: 'DELETE' });
