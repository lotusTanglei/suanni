export interface Participant {
  name: string;
  role_description: string;
  model_name?: string;
  llm_name?: string;
  agent_role?: string;
  prompt?: string;
  temperature?: number;
}

export interface Message {
  id: string;
  speaker: string;
  role: 'host' | 'participant' | 'human';
  content: string;
  timestamp: string;
}

export type RoomStatus = 'idle' | 'recruiting' | 'discussing' | 'waiting_human' | 'summarizing' | 'finished';

export interface LLMProfile {
  id: number;
  name: string;
  provider: string;
  model: string;
  base_url?: string | null;
  has_key: boolean;
  created_at: string;
  updated_at: string;
}

export interface RoomState {
  sessionId: string | null;
  topic: string;
  humanMode: 'observer' | 'participant';
  maxTurns: number;
  currentTurn: number;
  status: RoomStatus;
  view: 'lobby' | 'llms';
  llmProfiles: LLMProfile[];
  selectedLlmProfileIds: number[];
  participants: Participant[];
  hostName: string;
  hostPersona: string;
  hostModelName?: string;
  hostLlmName?: string;
  hostPrompt?: string;
  hostTemperature?: number;
  messages: Message[];
  finalDocument: string | null;
  error: string | null;
}
