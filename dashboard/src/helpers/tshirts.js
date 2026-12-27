const SIZE_ORDER = ['XS', 'S', 'M', 'L', 'XL', '2XL', '3XL']
const NO_SIZE = 'Not set'

// Tickets claimed with a free code get a tier like "Speaker Free Pass"
const isFreePass = (row) => /free pass/i.test(row.tier || '')

const sizeRank = (size) => {
  if (size === NO_SIZE) return SIZE_ORDER.length + 1
  const index = SIZE_ORDER.indexOf(size)
  return index === -1 ? SIZE_ORDER.length : index
}

const addUp = (rows) => {
  const total = rows.reduce((sum, row) => sum + row.total, 0)
  const delivered = rows.reduce((sum, row) => sum + row.delivered, 0)
  return { total, delivered, pending: total - delivered }
}

/**
 * The ways the t-shirts of an event can be split: all, pre-paid, free passes, and each tier.
 * @param {Array} counts - Rows from fossunited.api.tickets.get_tshirt_counts
 */
export function getTshirtGroups(counts) {
  const groups = [
    { label: 'All T-shirts', value: 'all', rows: counts },
    { label: 'Pre-paid', value: 'pre-paid', rows: counts.filter((row) => !isFreePass(row)) },
    { label: 'Free passes', value: 'free', rows: counts.filter(isFreePass) },
  ]
  for (const tier of new Set(counts.map((row) => row.tier || ''))) {
    groups.push({
      label: `Tier: ${tier || 'No tier'}`,
      value: `tier:${tier}`,
      rows: counts.filter((row) => (row.tier || '') === tier),
    })
  }
  return groups
}

/** Totals for a group, and for each size in it from smallest to largest. */
export function summarizeTshirts(rows) {
  const rowsBySize = new Map()
  for (const row of rows) {
    const size = row.tshirt_size || NO_SIZE
    rowsBySize.set(size, [...(rowsBySize.get(size) || []), row])
  }
  const sizes = [...rowsBySize]
    .map(([size, sizeRows]) => ({ size, ...addUp(sizeRows) }))
    .sort((a, b) => sizeRank(a.size) - sizeRank(b.size))
  return { ...addUp(rows), sizes }
}
