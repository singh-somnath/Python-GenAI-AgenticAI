// Shared browser and API data shapes for saved conversations and citations.
export interface Source {
  citation_number?: number
  file_name: string
  page_number?: number | null
  chunk_id?: string | null
}

export interface ConversationTurn {
  question: string
  answer: string
  sources: Source[]
}

export interface Conversation {
  id: string
  title: string
  createdAt: string
  updatedAt: string
  turns: ConversationTurn[]
}

export interface PriorTurn {
  question: string
  answer: string
}

export interface ChatRequest {
  conversation_id: string
  question: string
  history: PriorTurn[]
}
