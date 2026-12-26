import { describe, expect, it } from 'vitest'
import { csvCell, maskedVin, norm, inventory, findItems, type Twin } from './model'

describe('catalogue tools', () => {
  it('masks serial and check digit and rejects invalid VIN text', () => {
    expect(maskedVin('5uxwx7c51ba123456')).toBe('5UXWX7C5*BA')
    for (const sample of [
      '5UXWX7C5*BA',
      '5UXWX7C51BA12O456',
      '5UXWX7C51BA12I456',
      '5UXWX7C51BA12Q456',
      '5UXWX7C51BA12-456',
    ])
      expect(maskedVin(sample)).toBeNull()
  })
  it('retains numeric values and escapes quoted text and spreadsheet formula prefixes', () => {
    expect(csvCell('a"b,c')).toBe('"a""b,c"')
    expect(csvCell(' =value')).toBe('"\' =value"')
    expect(csvCell(-3)).toBe('"-3"')
    expect(csvCell(null)).toBe('""')
  })
  it('indexes a hierarchy and finds Vietnamese labels without accents', () => {
    const source = { source_url: null, license: null, retrieved_at: null, confidence: 'unknown' } as const
    const twin: Twin = {
      vehicle: {
        ...source,
        id: 'ref',
        make: 'Example',
        model: 'Demo',
        year: 2026,
        trim: null,
        market: 'Virtual',
        transmission: 'AT',
        body: null,
        engine: null,
        powertrain: null,
      },
      coverage: { unknown: 100, estimated: 0, verified: 0, reference: 0 },
      metrics: {},
      unknown: [],
      mechanical: [
        { kind: 'System', parent: 'ref', id: 'a', name: 'Engine', name_vi: 'Động cơ' },
        { kind: 'Assembly', parent: 'a', id: 'b', name: 'Cylinder', name_vi: 'Xi lanh' },
        { kind: 'Part', parent: 'b', id: 'c', name: 'Ring', name_vi: 'Xéc măng' },
      ].map((n) => ({
        ...source,
        ...n,
        kind: n.kind as 'System' | 'Assembly' | 'Part',
        joint: 'test',
        xyz_m: [0, 0, 0],
      })),
      electrical: [],
    }
    const index = inventory(twin)
    expect(norm('Động cơ')).toBe('dong co')
    expect(findItems(index.all, 'dong co').map((item) => item.id)).toEqual(['a'])
    expect(index.ancestors('c').map((item) => item.id)).toEqual(['a', 'b', 'c'])
    expect(index.descendant('a').map((item) => item.id)).toEqual(['b', 'c'])
  })
})
