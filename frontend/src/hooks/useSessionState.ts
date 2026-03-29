import { useState } from 'react';
import { ScanHistoryEntry } from '../types';

const HISTORY_KEY = 'grc_scan_history';
const COUNT_KEY = 'grc_scan_count';
const TOKEN_KEY = 'grc_session_token';

function generateUUID(): string {
  return crypto.randomUUID
    ? crypto.randomUUID()
    : 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
        const r = (Math.random() * 16) | 0;
        return (c === 'x' ? r : (r & 0x3) | 0x8).toString(16);
      });
}

export function useSessionState() {
  const [history, setHistory] = useState<ScanHistoryEntry[]>(() => {
    try {
      return JSON.parse(sessionStorage.getItem(HISTORY_KEY) || '[]');
    } catch {
      return [];
    }
  });

  const [scanCount, setScanCount] = useState<number>(() => {
    return parseInt(sessionStorage.getItem(COUNT_KEY) || '0', 10);
  });

  const [sessionToken] = useState<string>(() => {
    let token = sessionStorage.getItem(TOKEN_KEY);
    if (!token) {
      token = generateUUID();
      sessionStorage.setItem(TOKEN_KEY, token);
    }
    return token;
  });

  const addScan = (entry: ScanHistoryEntry) => {
    const updated = [entry, ...history];
    setHistory(updated);
    sessionStorage.setItem(HISTORY_KEY, JSON.stringify(updated));
  };

  const incrementCount = () => {
    const next = scanCount + 1;
    setScanCount(next);
    sessionStorage.setItem(COUNT_KEY, String(next));
  };

  return { history, scanCount, sessionToken, addScan, incrementCount };
}
