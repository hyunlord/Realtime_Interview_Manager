import { create } from 'zustand';
import type {
  InterviewSession,
  InterviewType,
  Suggestion,
  TranscriptSegment,
  CaptureStatus
} from '../types';

interface InterviewState {
  // Session state
  session: InterviewSession | null;
  isSessionActive: boolean;

  // Audio state
  isCapturing: boolean;
  audioSource: string | null;
  isSpeaking: boolean;

  // Transcript state
  transcripts: TranscriptSegment[];
  currentPartial: string;

  // Suggestion state
  suggestions: Suggestion[];
  currentSuggestion: Suggestion | null;
  isGeneratingSuggestion: boolean;
  suggestionStream: string;

  // Connection state
  isConnected: boolean;
  connectionError: string | null;

  // Actions
  setSession: (session: InterviewSession | null) => void;
  setCapturing: (isCapturing: boolean, source?: string | null) => void;
  setSpeaking: (isSpeaking: boolean) => void;
  addTranscript: (segment: TranscriptSegment) => void;
  setCurrentPartial: (text: string) => void;
  addSuggestion: (suggestion: Suggestion) => void;
  setCurrentSuggestion: (suggestion: Suggestion | null) => void;
  setGeneratingSuggestion: (isGenerating: boolean) => void;
  appendSuggestionStream: (chunk: string) => void;
  clearSuggestionStream: () => void;
  setConnected: (isConnected: boolean) => void;
  setConnectionError: (error: string | null) => void;
  clearAll: () => void;
}

export const useInterviewStore = create<InterviewState>((set) => ({
  // Initial state
  session: null,
  isSessionActive: false,
  isCapturing: false,
  audioSource: null,
  isSpeaking: false,
  transcripts: [],
  currentPartial: '',
  suggestions: [],
  currentSuggestion: null,
  isGeneratingSuggestion: false,
  suggestionStream: '',
  isConnected: false,
  connectionError: null,

  // Actions
  setSession: (session) => set({
    session,
    isSessionActive: session?.is_active ?? false
  }),

  setCapturing: (isCapturing, source = null) => set({
    isCapturing,
    audioSource: source
  }),

  setSpeaking: (isSpeaking) => set({ isSpeaking }),

  addTranscript: (segment) => set((state) => ({
    transcripts: [...state.transcripts, segment],
    currentPartial: '',
  })),

  setCurrentPartial: (text) => set({ currentPartial: text }),

  addSuggestion: (suggestion) => set((state) => ({
    suggestions: [...state.suggestions, suggestion],
    currentSuggestion: suggestion,
    isGeneratingSuggestion: false,
    suggestionStream: '',
  })),

  setCurrentSuggestion: (suggestion) => set({ currentSuggestion: suggestion }),

  setGeneratingSuggestion: (isGenerating) => set({
    isGeneratingSuggestion: isGenerating,
    suggestionStream: isGenerating ? '' : '',
  }),

  appendSuggestionStream: (chunk) => set((state) => ({
    suggestionStream: state.suggestionStream + chunk,
  })),

  clearSuggestionStream: () => set({ suggestionStream: '' }),

  setConnected: (isConnected) => set({
    isConnected,
    connectionError: isConnected ? null : undefined
  }),

  setConnectionError: (error) => set({ connectionError: error }),

  clearAll: () => set({
    session: null,
    isSessionActive: false,
    isCapturing: false,
    audioSource: null,
    isSpeaking: false,
    transcripts: [],
    currentPartial: '',
    suggestions: [],
    currentSuggestion: null,
    isGeneratingSuggestion: false,
    suggestionStream: '',
  }),
}));
