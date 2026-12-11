// Defines replaceable browser storage operations for saved conversations.
const STORAGE_KEY = 'knowledge-desk:conversations:v1'

function readConversations(): Conversation[] {
  const saved = window.localStorage.getItem(STORAGE_KEY)
  if (!saved) return []

  const conversations = JSON.parse(saved)
  if (!Array.isArray(conversations)) {
    throw new Error('Saved conversations have an invalid format.')
  }
  return conversations
}

export async function listConversations(): Promise<Conversation[]> {
  const saved = readConversations()
  const conversationsWithTurns = saved.filter(
    (conversation) => Array.isArray(conversation?.turns) && conversation.turns.length > 0,
  )

  // Remove blank chats left by the earlier create-on-click behavior.
  if (conversationsWithTurns.length !== saved.length) {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(conversationsWithTurns))
  }

  return conversationsWithTurns.sort(
    (left, right) => right.updatedAt.localeCompare(left.updatedAt),
  )
}

export async function createConversation(): Promise<Conversation> {
  const now = new Date().toISOString()
  return {
    id: crypto.randomUUID(),
    title: 'New conversation',
    createdAt: now,
    updatedAt: now,
    turns: [],
  }
}

export async function saveConversation(conversation: Conversation): Promise<void> {
  const conversations = readConversations().filter((item) => item.id !== conversation.id)
  conversations.push(conversation)
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations))
}

export async function deleteConversation(conversationId: string): Promise<void> {
  const remaining = readConversations().filter((item) => item.id !== conversationId)
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(remaining))
}
import type { Conversation } from '../types'

