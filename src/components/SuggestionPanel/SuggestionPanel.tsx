import { useInterviewStore } from '../../stores/interviewStore';
import './SuggestionPanel.css';

export function SuggestionPanel() {
  const {
    suggestions,
    currentSuggestion,
    isGeneratingSuggestion,
    suggestionStream,
  } = useInterviewStore();

  const getSuggestionTypeLabel = (type: string): string => {
    const labels: Record<string, string> = {
      answer: 'Answer',
      talking_point: 'Key Point',
      follow_up: 'Follow-up',
      clarification: 'Clarify',
      example: 'Example',
      structure: 'Structure',
    };
    return labels[type] || type;
  };

  const getSuggestionTypeIcon = (type: string): string => {
    const icons: Record<string, string> = {
      answer: '💡',
      talking_point: '📌',
      follow_up: '❓',
      clarification: '🔍',
      example: '📝',
      structure: '🏗️',
    };
    return icons[type] || '💬';
  };

  return (
    <div className="suggestion-panel">
      <div className="suggestion-header">
        <h2>AI Suggestions</h2>
        {isGeneratingSuggestion && (
          <span className="generating-indicator">
            <span className="generating-spinner"></span>
            Generating...
          </span>
        )}
      </div>

      <div className="suggestion-container">
        {/* Current streaming suggestion */}
        {isGeneratingSuggestion && suggestionStream && (
          <div className="suggestion-card streaming">
            <div className="suggestion-card-header">
              <span className="suggestion-type">
                <span className="suggestion-icon">💡</span>
                Generating...
              </span>
            </div>
            <div className="suggestion-content">
              {suggestionStream}
              <span className="cursor-blink">|</span>
            </div>
          </div>
        )}

        {/* Current suggestion */}
        {currentSuggestion && !isGeneratingSuggestion && (
          <div className="suggestion-card current">
            <div className="suggestion-card-header">
              <span className="suggestion-type">
                <span className="suggestion-icon">
                  {getSuggestionTypeIcon(currentSuggestion.type)}
                </span>
                {getSuggestionTypeLabel(currentSuggestion.type)}
              </span>
              {currentSuggestion.context_question && (
                <span className="suggestion-context" title={currentSuggestion.context_question}>
                  Q: {currentSuggestion.context_question.substring(0, 50)}...
                </span>
              )}
            </div>
            <div className="suggestion-content">
              {currentSuggestion.content}
            </div>
            {currentSuggestion.keywords.length > 0 && (
              <div className="suggestion-keywords">
                {currentSuggestion.keywords.map((keyword, idx) => (
                  <span key={idx} className="keyword-tag">
                    {keyword}
                  </span>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Empty state */}
        {!isGeneratingSuggestion && !currentSuggestion && suggestions.length === 0 && (
          <div className="suggestion-empty">
            <div className="empty-icon">🎯</div>
            <p>Waiting for questions...</p>
            <p className="suggestion-hint">
              AI suggestions will appear here when the interviewer asks questions
            </p>
          </div>
        )}

        {/* Previous suggestions */}
        {suggestions.length > 1 && (
          <div className="previous-suggestions">
            <h3>Previous Suggestions</h3>
            {suggestions.slice(0, -1).reverse().map((suggestion, index) => (
              <div key={index} className="suggestion-card previous">
                <div className="suggestion-card-header">
                  <span className="suggestion-type">
                    <span className="suggestion-icon">
                      {getSuggestionTypeIcon(suggestion.type)}
                    </span>
                    {getSuggestionTypeLabel(suggestion.type)}
                  </span>
                </div>
                <div className="suggestion-content collapsed">
                  {suggestion.content.substring(0, 150)}...
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
