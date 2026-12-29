// 轻量 Markdown 渲染：只支持加粗、有序/无序列表与段落，先转义 HTML 再替换，避免注入。
function escapeHtml(text) {
  return String(text).replace(/[&<>"']/g, ch => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;'
  }[ch]))
}

function renderInline(text) {
  return text.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
}

export function renderMarkdown(source) {
  const lines = escapeHtml(source || '').split(/\r?\n/)
  let html = ''
  let listType = ''

  const closeList = () => {
    if (listType) {
      html += `</${listType}>`
      listType = ''
    }
  }

  for (const rawLine of lines) {
    const line = rawLine.trim()
    if (!line) {
      closeList()
      continue
    }
    const ordered = line.match(/^\d+\.\s+(.*)$/)
    const unordered = line.match(/^[-*]\s+(.*)$/)
    if (ordered) {
      if (listType !== 'ol') {
        closeList()
        html += '<ol>'
        listType = 'ol'
      }
      html += `<li>${renderInline(ordered[1])}</li>`
    } else if (unordered) {
      if (listType !== 'ul') {
        closeList()
        html += '<ul>'
        listType = 'ul'
      }
      html += `<li>${renderInline(unordered[1])}</li>`
    } else {
      closeList()
      html += `<p>${renderInline(line)}</p>`
    }
  }
  closeList()
  return html
}
