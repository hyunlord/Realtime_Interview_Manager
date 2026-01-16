import { useEffect, useRef, useCallback } from 'react';
import { useInterviewStore } from '../stores/interviewStore';
import type { WSMessage, TranscriptSegment, Suggestion } from '../types';

const WS_URL = 'ws://127.0.0.1:8765/ws/stream';
const RECONNECT_DELAY = 3000;

export function useWebSocket() {
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<number | null>(null);

  const {
    setConnected,
    setConnectionError,
    setCapturing,
    setSpeaking,
    addTranscript,
    setCurrentPartial,
    addSuggestion,
    setGeneratingSuggestion,
    appendSuggestionStream,
    setSession,
  } = useInterviewStore();

  const handleMessage = useCallback((event: MessageEvent) => {
    try {
      const message: WSMessage = JSON.parse(event.data);

      switch (message.type) {
        case 'audio.capture_started':
          setCapturing(true, message.data.source as string);
          break;

        case 'audio.capture_stopped':
          setCapturing(false);
          break;

        case 'audio.capture_error':
          setConnectionError(message.data.error as string);
          setCapturing(false);
          break;

        case 'vad.speech_start':
          setSpeaking(true);
          break;

        case 'vad.speech_end':
          setSpeaking(false);
          break;

        case 'transcript.partial':
          setCurrentPartial(message.data.text as string);
          break;

        case 'transcript.final':
          addTranscript(message.data as unknown as TranscriptSegment);
          break;

        case 'transcript.error':
          console.error('Transcript error:', message.data.error);
          break;

        case 'llm.suggestion_start':
          setGeneratingSuggestion(true);
          break;

        case 'llm.suggestion_chunk':
          appendSuggestionStream(message.data.chunk as string);
          break;

        case 'llm.suggestion_complete':
          if (message.data.content) {
            addSuggestion(message.data as unknown as Suggestion);
          }
          setGeneratingSuggestion(false);
          break;

        case 'llm.suggestion_error':
          console.error('Suggestion error:', message.data.error);
          setGeneratingSuggestion(false);
          break;

        case 'session.started':
          setSession(message.data as any);
          break;

        case 'session.ended':
          setSession(message.data as any);
          break;

        default:
          console.log('Unknown message type:', message.type);
      }
    } catch (err) {
      console.error('Failed to parse WebSocket message:', err);
    }
  }, [
    setConnected,
    setCapturing,
    setSpeaking,
    addTranscript,
    setCurrentPartial,
    addSuggestion,
    setGeneratingSuggestion,
    appendSuggestionStream,
    setSession,
    setConnectionError,
  ]);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return;
    }

    try {
      const ws = new WebSocket(WS_URL);

      ws.onopen = () => {
        console.log('WebSocket connected');
        setConnected(true);
        setConnectionError(null);
      };

      ws.onclose = () => {
        console.log('WebSocket disconnected');
        setConnected(false);

        // Attempt to reconnect
        reconnectTimeoutRef.current = window.setTimeout(() => {
          console.log('Attempting to reconnect...');
          connect();
        }, RECONNECT_DELAY);
      };

      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        setConnectionError('Connection failed');
      };

      ws.onmessage = handleMessage;

      wsRef.current = ws;
    } catch (err) {
      console.error('Failed to create WebSocket:', err);
      setConnectionError('Failed to connect');
    }
  }, [handleMessage, setConnected, setConnectionError]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }

    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
  }, []);

  const sendCommand = useCallback((command: string, data?: Record<string, unknown>) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ command, ...data }));
    } else {
      console.error('WebSocket not connected');
    }
  }, []);

  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  return {
    connect,
    disconnect,
    sendCommand,
    isConnected: wsRef.current?.readyState === WebSocket.OPEN,
  };
}
