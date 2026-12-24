import React from 'react';
import DocumentUpload from './components/DocumentUpload';
import ChatWindow from './components/ChatWindow';

const SESSION_ID = Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, '0')).join('');

export default function App() {
  const s = {
    app:     { display: 'flex', height: '100vh', background: '#0d1117', color: '#e6edf3' },
    sidebar: { width: '280px', borderRight: '1px solid #30363d', display: 'flex', flexDirection: 'column', background: '#161b22' },
    head:    { padding: '16px', borderBottom: '1px solid #30363d' },
    logo:    { fontSize: '16px', fontWeight: 700, color: '#58a6ff' },
    sub:     { fontSize: '11px', color: '#8b949e', marginTop: '2px' },
    main:    { flex: 1, display: 'flex', flexDirection: 'column' },
    tip:     { padding: '12px 16px', fontSize: '12px', color: '#8b949e', borderTop: '1px solid #30363d', marginTop: 'auto' },
    powered: { padding: '10px 16px', fontSize: '11px', color: '#555', borderTop: '1px solid #21262d', textAlign: 'center' },
  };

  return (
    <div style={s.app}>
      <div style={s.sidebar}>
        <div style={s.head}>
          <div style={s.logo}>🧠 RAG Assistant</div>
          <div style={s.sub}>Powered by Claude · Anthropic</div>
        </div>

        <DocumentUpload />

        <div style={s.tip}>
          <p><strong>💡 Tips</strong></p>
          <p style={{ marginTop: '6px' }}>• Upload multiple documents</p>
          <p>• Ask specific questions</p>
          <p>• Click sources to see context</p>
          <p>• Ask in Arabic or English</p>
        </div>

        <div style={s.powered}>
          Built by Alezz Aldumaini
        </div>
      </div>

      <div style={s.main}>
        <ChatWindow sessionId={SESSION_ID} />
      </div>
    </div>
  );
}
