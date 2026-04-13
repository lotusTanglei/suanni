import { create } from 'zustand'
import { RoomState, Message, Participant, RoomStatus } from '../types'

interface Store extends RoomState {
  setTopic: (topic: string) => void;
  setHumanMode: (mode: 'observer' | 'participant') => void;
  setMaxTurns: (turns: number) => void;
  setStatus: (status: RoomStatus) => void;
  setError: (error: string | null) => void;
  startSession: (sessionId: string) => void;
  setHostInfo: (name: string, persona: string) => void;
  setParticipants: (participants: Participant[]) => void;
  addMessage: (message: Message) => void;
  setCurrentTurn: (turn: number) => void;
  setFinalDocument: (doc: string) => void;
  reset: () => void;
}

const initialState: RoomState = {
  sessionId: null,
  topic: '',
  humanMode: 'observer',
  maxTurns: 10,
  currentTurn: 0,
  status: 'idle',
  participants: [],
  hostName: '',
  hostPersona: '',
  messages: [],
  finalDocument: null,
  error: null,
}

export const useStore = create<Store>((set) => ({
  ...initialState,
  setTopic: (topic) => set({ topic }),
  setHumanMode: (humanMode) => set({ humanMode }),
  setMaxTurns: (maxTurns) => set({ maxTurns }),
  setStatus: (status) => set({ status }),
  setError: (error) => set({ error }),
  startSession: (sessionId) => set({ sessionId, status: 'recruiting', error: null }),
  setHostInfo: (hostName, hostPersona) => set({ hostName, hostPersona }),
  setParticipants: (participants) => set({ participants }),
  addMessage: (message) => set((state) => ({ messages: [...state.messages, message] })),
  setCurrentTurn: (currentTurn) => set({ currentTurn }),
  setFinalDocument: (finalDocument) => set({ finalDocument }),
  reset: () => set({ ...initialState })
}))