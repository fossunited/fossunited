// Spreadsheets run text starting with these as a formula, and names come from attendees.
// Numbers such as -5 or +91 98765 43210 are safe.
const isFormula = (s) => /^[=+\-@\t\r]/.test(s) && !/^[+-]?[\d\s.]+$/.test(s)

const escapeCSV = (value) => {
  const text = String(value ?? '')
  const s = isFormula(text) ? `'${text}` : text
  return /[,"\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
}

/**
 * Download rows as a CSV file.
 *
 * @param {Array} rows
 * @param {Array} columns  [{ label, key, exportValue? }]; exportValue(row) overrides row[key]
 * @param {string} filename  without the .csv extension
 */
export function downloadCsv(rows, columns, filename) {
  const headers = columns.map((c) => c.label || c.key)
  const data = rows.map((row) =>
    columns.map((col) => {
      if (typeof col.exportValue === 'function') return col.exportValue(row)
      const v = row[col.key]
      if (typeof v === 'boolean') return v ? 'Yes' : 'No'
      if (typeof v === 'object' && v !== null) return ''
      return v ?? ''
    }),
  )
  const csv = [headers, ...data].map((r) => r.map(escapeCSV).join(',')).join('\n')
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = `${filename}.csv`
  link.click()
  URL.revokeObjectURL(link.href)
}
