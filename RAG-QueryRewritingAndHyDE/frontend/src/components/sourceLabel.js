export function sourceLabel(source) {
  return source.file_name + (source.page_number ? ' · Page ' + source.page_number : '')
}
