import { useEffect, useMemo, useRef } from 'react'
import { Cable, CircleDot, Network, Zap } from 'lucide-react'
import { type Electrical, type Inventory, type Language, grouped, title } from './model'
import { KindIcon, Tag, kindName, measure, words } from './ui'

const wireColors: Record<string, string> = {
  red: '#ff726c',
  black: '#9aaabd',
  orange: '#ffa33d',
  yellow: '#fadc61',
  green: '#56deb0',
  blue: '#639ff9',
  violet: '#c692ff',
  white: '#f7fbff',
}

export function harness(items: Electrical[]) {
  const map = new Map(items.map((item) => [item.id, item]))
  const wires = items.filter((x) => x.kind === 'Wire')
  const buses = items.filter((x) => x.kind === 'Bus')
  const connectors = grouped(items, (x) => x.device)
  const terminals = grouped(items, (x) => x.connector)
  const runs = grouped(wires, (x) => x.details?.bus ?? x.details?.circuit)
  const device = (pin?: Electrical) => map.get(map.get(pin?.connector ?? '')?.device ?? '')
  function tracks(selected: Electrical): string[] {
    if (selected.kind === 'Bus' || selected.kind === 'Fuse') return [selected.id]
    if (selected.kind === 'Signal') return [map.get(selected.message ?? '')?.bus ?? '']
    if (selected.kind === 'Message') return [selected.bus ?? '']
    const plugs = selected.kind === 'Connector' ? [selected] : (connectors.get(selected.id) ?? [])
    const pins = plugs.flatMap((plug) => terminals.get(plug.id) ?? [])
    const groups = new Set([selected, ...pins].map((p) => p.details?.bus ?? p.details?.circuit))
    return [...groups].filter((key): key is string => !!key && runs.has(key))
  }
  function ends(wire: Electrical) {
    return [map.get(wire.a ?? ''), map.get(wire.b ?? '')]
  }
  return { map, buses, device, tracks, runs, ends }
}

type Props = { ix: Inventory; lang: Language; selected?: Electrical; select: (id: string) => void }
export function Wiring({ ix, lang, selected, select }: Props) {
  const t = words(lang)
  const electrical = ix.twin.metrics.electrical
  const net = useMemo(() => harness(ix.twin.electrical), [ix])
  const keys = selected ? net.tracks(selected) : []
  const key = keys[0] ?? electrical?.circuits[0]?.id ?? net.buses[0]?.id
  const active = net.map.get(key)
  const wires = net.runs.get(key) ?? []
  const circuit = electrical?.circuits.find((x) => x.id === key)
  const bus = active?.kind === 'Bus'
  const scroll = useRef<HTMLDivElement>(null)
  const selectedId = selected?.id
  const target = wires.find(
    (wire) => wire.id === selectedId || net.ends(wire).some((pin) => pin?.id === selectedId),
  )
  useEffect(() => {
    const container = scroll.current
    if (!container) return
    const row = target && document.getElementById(`edge-${target.id}`)
    if (!row) {
      container.scrollTop = 0
      return
    }
    const box = row.getBoundingClientRect(),
      bounds = container.getBoundingClientRect()
    if (box.top < bounds.top || box.bottom > bounds.bottom)
      container.scrollTop += box.top - bounds.top - container.clientHeight * 0.3
  }, [target])
  const pinButton = (pin: Electrical | undefined) => {
    if (!pin) return null
    const part = net.device(pin)
    const device = part ? title(part, lang) : pin.connector
    return (
      <div className="terminal">
        <button
          type="button"
          className="device"
          onClick={() => select(part?.id ?? pin.id)}
          aria-current={selectedId === part?.id}
        >
          {part && <KindIcon kind={part.kind} />}
          <span>{device}</span>
        </button>
        <button
          type="button"
          className="pin"
          onClick={() => select(pin.id)}
          data-pin={pin.id}
          aria-pressed={selectedId === pin.id}
          title={title(pin, lang)}
        >
          <CircleDot size={13} />
          {t('Chân', 'Pin')} {pin.number}
        </button>
      </div>
    )
  }
  return (
    <section className="wiring pane">
      <div className="wire-heading">
        <div className="between">
          <h2>
            <Cable size={18} />
            {t('Sơ đồ dây', 'Wire diagram')}
          </h2>
          <Tag confidence={ix.twin.vehicle.confidence} lang={lang} />
        </div>
        <select
          aria-label={t('Chọn mạch điện', 'Select circuit')}
          value={key}
          onChange={(e) => select(e.target.value)}
        >
          <optgroup label={t('Mạch nguồn', 'Power circuits')}>
            {electrical?.circuits.map((c) => {
              const n = net.map.get(c.id)
              return (
                <option key={c.id} value={c.id}>
                  {n ? title(n, lang) : c.id}
                </option>
              )
            })}
          </optgroup>
          <optgroup label={t('Mạng dữ liệu', 'Data networks')}>
            {net.buses.map((b) => (
              <option key={b.id} value={b.id}>
                {title(b, lang)}
              </option>
            ))}
          </optgroup>
        </select>
        {circuit ? (
          <div className="wire-metrics">
            <span>
              <Zap size={14} />
              {measure(lang, circuit.current_a, 'A')}
            </span>
            <span>
              {t('Cầu chì', 'Fuse')} {measure(lang, circuit.fuse_a, 'A')}
            </span>
            <span>
              {t('Sụt áp', 'Drop')} {measure(lang, circuit.drop_v, 'V')} ·{' '}
              {measure(lang, circuit.drop_pct, '%', 2)}
            </span>
          </div>
        ) : (
          active && (
            <div className="wire-metrics">
              <span>
                <Network size={14} />
                {active.protocol}
              </span>
              <span>
                {active.members?.length} {t('thiết bị', 'devices')}
              </span>
              <span>
                {wires.length} {t('dây', 'wires')}
              </span>
            </div>
          )
        )}
        <div className="caption" aria-live="polite">
          {selected?.open_reason
            ? `${t('Chân để hở', 'Open pin')} · ${selected.open_reason}`
            : target
              ? title(target, lang)
              : t(
                  'Chọn một chân để truy dây và đầu đối diện.',
                  'Select a pin to trace the wire to its other end.',
                )}
        </div>
      </div>
      <div className="wiring-run" ref={scroll}>
        {wires.map((wire) => {
          const [a, b] = net.ends(wire)
          const trace = target === wire
          return (
            <div className="wire-row" key={wire.id} id={`edge-${wire.id}`} data-traced={trace}>
              {pinButton(a)}
              <button
                type="button"
                className="wire"
                onClick={() => select(wire.id)}
                aria-label={title(wire, lang)}
                aria-current={wire.id === selectedId}
              >
                <span>{wire.details?.line ?? wire.color}</span>
                <span className="trace" style={{ color: wireColors[wire.color ?? ''] ?? '#74ddcb' }} />
                <span>
                  {measure(lang, wire.length_m, 'm')} · {measure(lang, wire.area_mm2, 'mm²')}
                </span>
              </button>
              {pinButton(b)}
            </div>
          )
        })}
        {bus && (
          <div className="messages">
            <h3>{t('Bản tin và tín hiệu', 'Messages and signals')}</h3>
            {ix.twin.electrical
              .filter((m) => m.bus === key)
              .map((message) => (
                <div key={message.id}>
                  <button
                    type="button"
                    onClick={() => select(message.id)}
                    aria-current={message.id === selectedId}
                  >
                    {title(message, lang)}
                  </button>
                  {ix.twin.electrical
                    .filter((s) => s.message === message.id)
                    .map((signal) => (
                      <button
                        type="button"
                        key={signal.id}
                        onClick={() => select(signal.id)}
                        aria-current={signal.id === selectedId}
                      >
                        {kindName(signal.kind, lang)} · {signal.unit}
                      </button>
                    ))}
                </div>
              ))}
          </div>
        )}
      </div>
      {electrical && (
        <div className="panel-foot">
          <span className="dot" />
          {t('Tải', 'Load')} {measure(lang, electrical.total_power_w, 'W', 1)} /{' '}
          {measure(lang, electrical.available_power_w, 'W', 1)}
          <b>
            {t('Dự trữ', 'Headroom')} {measure(lang, electrical.headroom_w, 'W', 1)}
          </b>
        </div>
      )}
    </section>
  )
}
