import { useInterviewStore } from '../../stores/interviewStore';
import './Header.css';

export function Header() {
  const { session, isSessionActive } = useInterviewStore();

  const formatDuration = (seconds: number): string => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <header className="app-header">
      <div className="header-brand">
        <span className="brand-icon">🎯</span>
        <h1>Interview Assistant</h1>
      </div>

      <div className="header-info">
        {session && (
          <>
            {session.company && (
              <span className="session-info">
                <span className="info-label">Company:</span>
                {session.company}
              </span>
            )}
            {session.position && (
              <span className="session-info">
                <span className="info-label">Position:</span>
                {session.position}
              </span>
            )}
            <span className="session-info">
              <span className="info-label">Type:</span>
              {session.interview_type.replace('_', ' ')}
            </span>
            <span className="session-duration">
              {formatDuration(session.duration_seconds)}
            </span>
          </>
        )}
      </div>

      <div className="header-actions">
        {isSessionActive && (
          <span className="session-badge active">
            Session Active
          </span>
        )}
      </div>
    </header>
  );
}
