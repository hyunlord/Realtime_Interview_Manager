import { useState } from 'react';
import { useInterviewStore } from '../../stores/interviewStore';
import { useWebSocket } from '../../hooks/useWebSocket';
import './AudioControls.css';

export function AudioControls() {
  const { isCapturing, isConnected, isSpeaking } = useInterviewStore();
  const { sendCommand } = useWebSocket();
  const [audioSource, setAudioSource] = useState('system_audio');

  const handleToggleCapture = () => {
    if (isCapturing) {
      sendCommand('stop_capture');
    } else {
      sendCommand('start_capture', { source: audioSource });
    }
  };

  return (
    <div className="audio-controls">
      <div className="audio-status">
        <div className={`status-indicator ${isConnected ? 'connected' : 'disconnected'}`}>
          <span className="status-dot"></span>
          {isConnected ? 'Connected' : 'Disconnected'}
        </div>

        {isCapturing && (
          <div className={`capture-status ${isSpeaking ? 'speaking' : ''}`}>
            <span className="capture-icon">🎙️</span>
            {isSpeaking ? 'Listening...' : 'Capturing'}
          </div>
        )}
      </div>

      <div className="audio-actions">
        <select
          className="source-select"
          value={audioSource}
          onChange={(e) => setAudioSource(e.target.value)}
          disabled={isCapturing}
        >
          <option value="system_audio">System Audio</option>
          <option value="microphone">Microphone</option>
        </select>

        <button
          className={`capture-button ${isCapturing ? 'stop' : 'start'}`}
          onClick={handleToggleCapture}
          disabled={!isConnected}
        >
          {isCapturing ? (
            <>
              <span className="button-icon">⏹️</span>
              Stop
            </>
          ) : (
            <>
              <span className="button-icon">▶️</span>
              Start
            </>
          )}
        </button>
      </div>
    </div>
  );
}
