import { create } from 'zustand'
import { RoomState, Message, Participant, RoomStatus, LLMProfile } from '../types'

interface Store extends RoomState {
  setTopic: (topic: string) => void;
  setHumanMode: (mode: 'observer' | 'participant') => void;
  setMaxTurns: (turns: number) => void;
  setStatus: (status: RoomStatus) => void;
  setError: (error: string | null) => void;
  setView: (view: RoomState['view']) => void;
  setLlmProfiles: (profiles: LLMProfile[]) => void;
  toggleSelectedLlm: (id: number) => void;
  clearSelectedLlms: () => void;
  startSession: (sessionId: string) => void;
  setHostInfo: (name: string, persona: string, meta?: Partial<Pick<RoomState, 'hostModelName' | 'hostLlmName' | 'hostPrompt' | 'hostTemperature'>>) => void;
  setParticipants: (participants: Participant[]) => void;
  addMessage: (message: Message) => void;
  setCurrentTurn: (turn: number) => void;
  setFinalDocument: (doc: string) => void;
  hydrateFromSession: (session: {
    topic: string;
    max_turns: number;
    status: string;
    host?: { name: string; llm_name?: string; llm_profile_id?: number; role?: string; prompt?: string; temperature?: string };
    participants: { name: string; llm_name?: string; llm_profile_id?: number; role?: string; prompt?: string; temperature?: string }[];
    report?: string | null;
  }) => void;
  reset: () => void;
}

const initialState: RoomState = {
  sessionId: null,
  topic: '',
  humanMode: 'observer',
  maxTurns: 10,
  currentTurn: 0,
  status: 'idle',
  view: 'lobby',
  llmProfiles: [],
  selectedLlmProfileIds: [],
  participants: [],
  hostName: '',
  hostPersona: '',
  hostModelName: undefined,
  hostLlmName: undefined,
  hostPrompt: undefined,
  hostTemperature: undefined,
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
  setView: (view) => set({ view }),
  setLlmProfiles: (llmProfiles) => set({ llmProfiles }),
  toggleSelectedLlm: (id) =>
    set((state) => {
      const exists = state.selectedLlmProfileIds.includes(id)
      const selectedLlmProfileIds = exists
        ? state.selectedLlmProfileIds.filter((x) => x !== id)
        : [...state.selectedLlmProfileIds, id]
      return { selectedLlmProfileIds } as Partial<Store>
    }),
  clearSelectedLlms: () => set({ selectedLlmProfileIds: [] }),
  startSession: (sessionId) => set({ sessionId, status: 'recruiting', error: null }),
  setHostInfo: (hostName, hostPersona, meta) => set({ hostName, hostPersona, ...(meta || {}) }),
  setParticipants: (participants) => set({ participants }),
  addMessage: (message) => set((state) => ({ messages: [...state.messages, message] })),
  setCurrentTurn: (currentTurn) => set({ currentTurn }),
  setFinalDocument: (finalDocument) => set({ finalDocument }),
  hydrateFromSession: (session) =>
    set((state) => {
      const host = session.host
      const participants = (session.participants || []).map((p) => ({
        name: p.name,
        role_description: p.role || '',
        model_name: p.llm_profile_id ? String(p.llm_profile_id) : undefined,
        llm_name: p.llm_name,
        agent_role: p.role || '参会者',
        prompt: p.prompt,
        temperature: p.temperature ? Number(p.temperature) : undefined,
      }))

      const next: Partial<Store> = {
        topic: session.topic ?? state.topic,
        maxTurns: session.max_turns ?? state.maxTurns,
        participants,
      }

      if (host) {
        next.hostName = host.name
        next.hostPersona = state.hostPersona
        next.hostModelName = host.llm_profile_id ? String(host.llm_profile_id) : undefined
        next.hostLlmName = host.llm_name
        next.hostPrompt = host.prompt
        next.hostTemperature = host.temperature ? Number(host.temperature) : undefined
      }

      if (session.report) next.finalDocument = session.report

      return next as Store
    }),
  reset: () => set({ ...initialState })
}))
