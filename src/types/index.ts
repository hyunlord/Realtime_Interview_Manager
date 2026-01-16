// Transcript types
export interface TranscriptSegment {
  text: string;
  status: 'partial' | 'final';
  timestamp: string;
  start_time: number;
  end_time: number | null;
  confidence: number;
  language: string | null;
  speaker: string | null;
}

// Suggestion types
export type SuggestionType =
  | 'answer'
  | 'talking_point'
  | 'follow_up'
  | 'clarification'
  | 'example'
  | 'structure';

export interface Suggestion {
  type: SuggestionType;
  content: string;
  confidence: number;
  timestamp: string;
  context_question: string | null;
  keywords: string[];
}

// Interview types
export type InterviewType =
  | 'unknown'
  | 'technical_coding'
  | 'technical_system_design'
  | 'behavioral'
  | 'mixed';

export interface InterviewSession {
  id: string;
  started_at: string;
  ended_at: string | null;
  interview_type: InterviewType;
  company: string | null;
  position: string | null;
  language: string;
  notes: string;
  is_active: boolean;
  duration_seconds: number;
  total_questions: number;
  suggestions_generated: number;
}

// WebSocket message types
export type WSEventType =
  | 'audio.capture_started'
  | 'audio.capture_stopped'
  | 'audio.capture_error'
  | 'vad.speech_start'
  | 'vad.speech_end'
  | 'transcript.partial'
  | 'transcript.final'
  | 'transcript.error'
  | 'llm.suggestion_start'
  | 'llm.suggestion_chunk'
  | 'llm.suggestion_complete'
  | 'llm.suggestion_error'
  | 'session.started'
  | 'session.ended'
  | 'session.interview_type_detected';

export interface WSMessage {
  type: WSEventType;
  data: Record<string, unknown>;
  timestamp: string;
  id: string;
}

// Audio types
export interface AudioSource {
  id: string;
  name: string;
  type: 'system' | 'microphone';
}

export interface CaptureStatus {
  is_capturing: boolean;
  source: string | null;
  sample_rate: number;
  channels: number;
}
