import { useEffect, useRef } from 'react';
import { useInterviewStore } from '../../stores/interviewStore';
import './TranscriptView.css';

export function TranscriptView() {
  const { transcripts, currentPartial, isSpeaking } = useInterviewStore();
  const containerRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when new transcripts arrive
  useEffect(() => {
    if (containerRef.current) {
      containerRef.current.scrollTop = containerRef.current.scrollHeight;
    }
  }, [transcripts, currentPartial]);

  return (
    <div className="transcript-view">
      <div className="transcript-header">
        <h2>Transcript</h2>
        {isSpeaking && (
          <span className="speaking-indicator">
            <span className="speaking-dot"></span>
            Speaking...
          </span>
        )}
      </div>

      <div className="transcript-container" ref={containerRef}>
        {transcripts.length === 0 && !currentPartial && (
          <div className="transcript-empty">
            <p>Waiting for audio...</p>
            <p className="transcript-hint">
              Start the audio capture to see real-time transcription
            </p>
          </div>
        )}

        {transcripts.map((segment, index) => (
          <div
            key={`${segment.timestamp}-${index}`}
            className={`transcript-segment ${segment.status}`}
          >
            <span className="transcript-text">{segment.text}</span>
            {segment.confidence > 0 && (
              <span className="transcript-confidence">
                {Math.round(segment.confidence * 100)}%
              </span>
            )}
          </div>
        ))}

        {currentPartial && (
          <div className="transcript-segment partial">
            <span className="transcript-text">{currentPartial}</span>
            <span className="transcript-typing">...</span>
          </div>
        )}
      </div>
    </div>
  );
}
