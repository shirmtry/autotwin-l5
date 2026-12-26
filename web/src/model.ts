export type Language = 'vi' | 'en'
export type Confidence = 'verified' | 'reference' | 'estimated' | 'unknown'
export type Coverage = Record<Confidence, number>
export type Vec = [number, number, number]

export interface Evidence {
  source_url: string | null
  retrieved_at: string | null
  license: string | null
  confidence: Confidence
  method?: string
}

export interface Vehicle extends Evidence {
  id: string
  make: string
  model: string
  year: number
  trim: string | null
  market: string
  engine: string | null
  transmission: string
  body: string | null
  powertrain: string | null
  notes?: string
  mass_kg?: number
  length_m?: number
  width_m?: number
  height_m?: number
  wheelbase_m?: number
  max_drive_n?: number
  max_brake_n?: number
  max_steer_rad?: number
  sources?: Evidence[]
}

export type Summary = Vehicle & { coverage: Coverage }
export type MechanicalKind = 'System' | 'Assembly' | 'Part' | 'Fastener'
export type ElectricalKind =
  | 'ECU'
  | 'Sensor'
  | 'Actuator'
  | 'Splice'
  | 'Ground'
  | 'Fuse'
  | 'Relay'
  | 'Connector'
  | 'Pin'
  | 'Wire'
  | 'Bus'
  | 'Message'
  | 'Signal'

interface Named extends Evidence {
  id: string
  name: string
  name_vi: string
}

export interface Mechanical extends Named {
  kind: MechanicalKind
  parent: string
  joint: string
  xyz_m: Vec
  material?: string
  size_m?: Vec
  mass_kg?: number
  quantity?: number
  type?: string
  thread?: string | null
  grade?: string | null
  torque_nm?: number | null
  length_mm?: number
}

export interface Electrical extends Named {
  kind: ElectricalKind
  rating_a?: number
  device?: string
  connector?: string
  number?: string
  open_reason?: string
  a?: string
  b?: string
  area_mm2?: number
  color?: string
  length_m?: number
  members?: string[]
  protocol?: string
  bus?: string
  sender?: string
  message?: string
  unit?: string
  details?: {
    part?: string
    role?: string
    circuit?: string
    bus?: string
    line?: string
    [key: string]: unknown
  }
}

export type Item = Mechanical | Electrical
export type Circuit = {
  id: string
  source: string
  fuse: string
  relay: string | null
  loads: string[]
  current_a: number
  fuse_a: number
  drop_v: number
  drop_pct: number
}
export type Power = {
  total_current_a: number
  total_power_w: number
  available_power_w: number
  headroom_w: number
  max_voltage_drop_v: number
  max_voltage_drop_pct: number
  wire_length_m: number
  wire_count: number
  circuit_count: number
  channel_count: number
  circuits: Circuit[]
}
export interface Twin {
  vehicle: Vehicle
  mechanical: Mechanical[]
  electrical: Electrical[]
  coverage: Coverage
  metrics: { bom_mass_kg?: number; mass_error_pct?: number; electrical?: Power }
  unknown: (Evidence & { field: string })[]
}

export const isMechanical = (item: Item): item is Mechanical => 'parent' in item
export const title = (item: Item, lang: Language) => (lang === 'vi' ? item.name_vi : item.name)
export const vehicleTitle = (v: Vehicle) =>
  [v.make, v.model, v.year, v.trim, v.market].filter(Boolean).join(' · ')
export const norm = (s: string) =>
  s.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').replaceAll('đ', 'd').trim()

export function findItems<T extends Item>(items: T[], query: string) {
  const parts = norm(query).split(/\s+/)
  if (!parts[0]) return items
  return items.filter((item) => {
    const meta = isMechanical(item)
      ? [item.thread, item.material, item.type]
      : [item.protocol, item.color, item.details?.circuit, item.details?.bus, item.number, item.unit]
    const haystack = norm([item.id, item.name, item.name_vi, item.kind, ...meta].join(' '))
    return parts.every((part) => haystack.includes(part))
  })
}

export function grouped<T>(items: T[], by: (item: T) => string | undefined) {
  const result = new Map<string, T[]>()
  for (const item of items) {
    const key = by(item)
    if (key === undefined) continue
    const list = result.get(key)
    if (list) list.push(item)
    else result.set(key, [item])
  }
  return result
}

export function inventory(twin: Twin) {
  const all = [...twin.mechanical, ...twin.electrical]
  const byID = new Map(all.map((x) => [x.id, x]))
  const children = grouped(twin.mechanical, (x) => x.parent)
  const ancestors = (id: string) => {
    const result: Mechanical[] = []
    let next = byID.get(id)
    while (next && isMechanical(next)) {
      result.unshift(next)
      next = byID.get(next.parent)
    }
    return result
  }
  const descendant = (id: string) => {
    const tail = [id]
    const result: Mechanical[] = []
    for (const key of tail)
      for (const child of children.get(key) ?? []) {
        result.push(child)
        tail.push(child.id)
      }
    return result
  }
  return { all, byID, children, ancestors, descendant, kinds: grouped(all, (x) => x.kind), twin }
}
export type Inventory = ReturnType<typeof inventory>

// Treat raw CSV cells as untrusted text when opened in spreadsheet applications.
export function csvCell(value: unknown) {
  const text = value == null ? '' : typeof value === 'object' ? JSON.stringify(value) : String(value)
  const prefix = typeof value === 'string' && /^\s*[=+@-]/.test(text) ? "'" : ''
  return `"${prefix}${text.replaceAll('"', '""')}"`
}
export function csv(twin: Twin) {
  const rows: Record<string, unknown>[] = [
    { kind: 'Vehicle', ...twin.vehicle, coverage: twin.coverage },
    ...twin.mechanical.map((x) => ({ ...x })),
    ...twin.electrical.map((x) => ({ ...x })),
    ...twin.unknown.map((x) => ({ kind: 'Unknown', ...x })),
  ]
  const fields = [
    ...new Set([
      'kind',
      'id',
      'name',
      'name_vi',
      'confidence',
      'source_url',
      'license',
      'retrieved_at',
      ...rows.flatMap((x) => Object.keys(x)),
    ]),
  ]
  return `\uFEFF${[fields.join(','), ...rows.map((row) => fields.map((key) => csvCell(row[key])).join(','))].join('\r\n')}`
}

export function exportTwin(twin: Twin, format: 'csv' | 'json') {
  const data = format === 'csv' ? csv(twin) : JSON.stringify(twin, null, 2)
  const file = new Blob([data], {
    type: `${format === 'csv' ? 'text/csv' : 'application/json'};charset=utf-8`,
  })
  const anchor = document.createElement('a')
  anchor.download = `${twin.vehicle.id}.${format}`
  anchor.href = URL.createObjectURL(file)
  anchor.click()
  window.setTimeout(() => URL.revokeObjectURL(anchor.href), 1000)
}

export function maskedVin(input: string) {
  const vin = input.trim().toUpperCase()
  return /^[A-HJ-NPR-Z0-9]{17}$/.test(vin) ? `${vin.slice(0, 8)}*${vin.slice(9, 11)}` : null
}

export async function readGenerated<T>(id: string, signal: AbortSignal) {
  const response = await fetch(`${import.meta.env.BASE_URL}generated/${encodeURIComponent(id)}.json`, {
    signal,
  })
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return (await response.json()) as T
}
