export interface MemoryResult {
  id: string
  file_name: string
  file_path: string
  file_type: string
  thumbnail_path: string | null
  similarity: number
  snippet: string
  created_at: string
  modified_at: string
  file_size: number
}

export interface StatsResponse {
  total_memories: number
  by_type: Record<string, number>
}
