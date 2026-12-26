import { useEffect, useMemo, useState } from 'react'
import {
  Box,
  Cable,
  CarFront,
  ChevronDown,
  ChevronRight,
  ChevronsDownUp,
  CircleDot,
  CircuitBoard,
  Disc3,
  Fan,
  Fuel,
  Gauge,
  Hexagon,
  Layers,
  Lightbulb,
  Monitor,
  Network,
  PanelsTopLeft,
  Radar,
  Search,
  Settings2,
  ShieldCheck,
  Snowflake,
  X,
  Zap,
  type LucideIcon,
} from 'lucide-react'
import {
  type Inventory,
  type Item,
  type Language,
  type Mechanical,
  findItems,
  isMechanical,
  title,
} from './model'
import { IconButton, KindIcon, kindName, words } from './ui'

const symbols: Record<string, LucideIcon> = {
  m_body: CarFront,
  m_chassis: PanelsTopLeft,
  m_wheels: Disc3,
  m_suspension: Settings2,
  m_brakes: CircleDot,
  m_steering: Gauge,
  m_engine: Box,
  m_transmission: Settings2,
  m_driveline: Network,
  m_fuel: Fuel,
  m_exhaust: Hexagon,
  m_cooling: Snowflake,
  m_low_voltage: Zap,
  m_lighting: Lightbulb,
  m_hvac: Fan,
  m_interior: PanelsTopLeft,
  m_safety: ShieldCheck,
  m_adas: Radar,
  m_infotainment: Monitor,
  m_motor: Zap,
  m_hv_battery: CircuitBoard,
  m_bms: Gauge,
}

type Nav = { ix: Inventory; lang: Language; selected?: Item; select: (id: string) => void; electric: boolean }
function List({
  items,
  lang,
  selected,
  select,
}: {
  items: Item[]
  lang: Language
  selected?: Item
  select: (id: string) => void
}) {
  const [limit, setLimit] = useState(60)
  const t = words(lang)
  return (
    <div className="results">
      {items.length === 0 && <p className="muted">{t('Không tìm thấy kết quả', 'No matching records')}</p>}
      {items.slice(0, limit).map((item) => (
        <button
          type="button"
          className="row-result"
          key={item.id}
          onClick={() => select(item.id)}
          aria-current={item.id === selected?.id}
        >
          <KindIcon kind={item.kind} />
          <span>
            {title(item, lang)}
            <small>
              {kindName(item.kind, lang)} · {item.id}
            </small>
          </span>
        </button>
      ))}
      {limit < items.length && (
        <button type="button" className="soft expand-row" onClick={() => setLimit(limit + 80)}>
          {t('Xem thêm', 'Show more')} ({items.length - limit})
        </button>
      )}
    </div>
  )
}

function MechanicalTree({
  ix,
  lang,
  selected,
  select,
  open,
  setOpen,
}: Omit<Nav, 'electric'> & { open: Set<string>; setOpen: (s: Set<string>) => void }) {
  function toggle(id: string) {
    const next = new Set(open)
    if (next.has(id)) next.delete(id)
    else next.add(id)
    setOpen(next)
  }
  function branch(item: Mechanical, depth: number) {
    const children = ix.children.get(item.id) ?? []
    const expanded = open.has(item.id)
    const Icon = symbols[item.id]
    const name = title(item, lang)
    return (
      <li key={item.id}>
        <div className={`tree-row depth-${Math.min(3, depth)}`} data-active={item.id === selected?.id}>
          {children.length > 0 ? (
            <button
              className="branch-arrow"
              aria-label={`${expanded ? words(lang)('Thu gọn', 'Collapse') : words(lang)('Mở', 'Expand')} ${name}`}
              aria-expanded={expanded}
              type="button"
              onClick={() => toggle(item.id)}
            >
              {expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
            </button>
          ) : (
            <span className="leaf" />
          )}
          <button
            type="button"
            onClick={() => {
              if (children.length && !expanded) toggle(item.id)
              select(item.id)
            }}
            aria-current={item.id === selected?.id}
            title={name}
          >
            {Icon ? <Icon size={16} /> : <KindIcon kind={item.kind} />}
            <span>{name}</span>
            {!!children.length && <small>{children.length}</small>}
          </button>
        </div>
        {expanded && children.length > 0 && <ul>{children.map((child) => branch(child, depth + 1))}</ul>}
      </li>
    )
  }
  return <ul className="tree">{ix.children.get(ix.twin.vehicle.id)?.map((item) => branch(item, 0))}</ul>
}

export function InventoryNav(nav: Nav) {
  const { ix, lang, selected, select, electric } = nav
  const t = words(lang)
  const [query, setQuery] = useState('')
  const [kind, setKind] = useState('')
  const [open, setOpen] = useState(new Set<string>())
  const buckets = useMemo(() => Array.from(new Set(ix.twin.electrical.map((x) => x.kind))), [ix])
  const matches = useMemo(() => {
    if (electric)
      return findItems(
        ix.twin.electrical.filter((x) => !kind || x.kind === kind),
        query,
      )
    return findItems(ix.twin.mechanical, query)
  }, [ix, electric, kind, query])
  useEffect(() => {
    if (!selected || !isMechanical(selected)) return
    const parents = ix.ancestors(selected.id).slice(0, -1)
    setOpen((prev) => new Set([...prev, ...parents.map((item) => item.id)]))
    const frame = window.requestAnimationFrame(() => {
      const row = document.querySelector<HTMLElement>('.tree-row[data-active=true]')
      const list = row?.closest<HTMLElement>('.tree-scroll')
      if (!row || !list) return
      const rect = row.getBoundingClientRect(),
        bounds = list.getBoundingClientRect()
      if (rect.top < bounds.top || rect.bottom > bounds.bottom)
        list.scrollTop += rect.top - bounds.top - list.clientHeight * 0.3
    })
    return () => window.cancelAnimationFrame(frame)
  }, [selected, ix])
  const searching = !!query.trim() || electric
  return (
    <aside className="inventory pane">
      <div className="pane-header">
        <h2>
          {electric ? <Cable size={17} /> : <Layers size={17} />}
          {electric ? t('Mạng điện', 'Electrical network') : t('Cây bộ phận', 'Assembly tree')}
        </h2>
        {!electric ? (
          <IconButton
            icon={ChevronsDownUp}
            onClick={() => {
              setOpen(new Set())
              select('')
            }}
            label={t('Thu gọn tất cả', 'Collapse all')}
          />
        ) : (
          <small>{ix.twin.electrical.length}</small>
        )}
      </div>
      <div className="filter">
        <div className="search-field">
          <Search size={16} />
          <input
            value={query}
            type="search"
            placeholder={
              electric
                ? t('Tìm thiết bị, dây, chân…', 'Search devices, wires, pins…')
                : t('Tìm tên, vật liệu, mã…', 'Search parts, materials, IDs…')
            }
            aria-label={t('Tìm kiếm', 'Search')}
            onChange={(e) => setQuery(e.target.value)}
          />
          {query && (
            <IconButton label={t('Xóa từ khóa', 'Clear search')} icon={X} onClick={() => setQuery('')} />
          )}
        </div>
        {electric && (
          <select
            aria-label={t('Loại bản ghi', 'Record type')}
            value={kind}
            onChange={(e) => setKind(e.target.value)}
          >
            <option value="">{t('Tất cả loại', 'All record types')}</option>
            {buckets.map((k) => (
              <option key={k} value={k}>
                {kindName(k, lang)} ({ix.kinds.get(k)?.length})
              </option>
            ))}
          </select>
        )}
      </div>
      {searching && (
        <small className="match-count">
          {matches.length} {t('kết quả', 'results')}
        </small>
      )}
      <div className="tree-scroll">
        {searching ? (
          <List
            key={`${kind}|${query}`}
            items={matches}
            lang={lang}
            selected={selected}
            select={(id) => {
              select(id)
              if (!electric) setQuery('')
            }}
          />
        ) : (
          <MechanicalTree {...nav} open={open} setOpen={setOpen} />
        )}
      </div>
      <div className="panel-foot">
        <span className="dot" />
        {electric ? t('Sơ đồ tham chiếu', 'Reference harness') : t('Bản kê chi tiết', 'Bill of materials')}{' '}
        <b>{electric ? ix.twin.electrical.length : ix.twin.mechanical.length}</b>
      </div>
    </aside>
  )
}
