// Formats a source document's filename and optional page for display.
export function sourceLabel(source: Source): string {
  return source.file_name + (source.page_number ? ' · Page ' + source.page_number : '')
}
import type { Source } from '../types'

