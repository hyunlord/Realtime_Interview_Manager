import { Header } from './components/Header';
import { AudioControls } from './components/AudioControls';
import { TranscriptView } from './components/TranscriptView';
import { SuggestionPanel } from './components/SuggestionPanel';
import { useWebSocket } from './hooks/useWebSocket';
import { useInterviewStore } from './stores/interviewStore';
import './App.css';

function App() {
  const { isConnected, connectionError } = useInterviewStore();
  useWebSocket();

  return (
    <div className="app">
      <Header />

      <main className="app-main">
        <div className="controls-bar">
          <AudioControls />
        </div>

        <div className="content-area">
          <div className="transcript-section">
            <TranscriptView />
          </div>

          <div className="suggestion-section">
            <SuggestionPanel />
          </div>
        </div>
      </main>

      {connectionError && (
        <div className="error-toast">
          <span className="error-icon">⚠️</span>
          {connectionError}
        </div>
      )}

      {!isConnected && (
        <div className="connection-overlay">
          <div className="connection-modal">
            <div className="spinner"></div>
            <p>Connecting to server...</p>
            <p className="hint">Make sure the Python server is running</p>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
