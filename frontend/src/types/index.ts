export interface Participant {
  name: string;
  role_description: string;
  model_name?: string;
}

export interface Message {
  id: string;
  speaker: string;
  role: 'host' | 'participant' | 'human';
  content: string;
  timestamp: string;
}

export type RoomStatus = 'idle' | 'recruiting' | 'discussing' | 'waiting_human' | 'summarizing' | 'finished';

export interface RoomState {
  sessionId: string | null;
  topic: string;
  humanMode: 'observer' | 'participant';
  maxTurns: number;
  currentTurn: number;
  status: RoomStatus;
  participants: Participant[];
  hostName: string;
  hostPersona: string;
  messages: Message[];
  finalDocument: string | null;
  error: string | null;
}