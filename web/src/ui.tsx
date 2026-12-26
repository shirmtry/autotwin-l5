import { type ReactNode, useEffect, useRef } from 'react'
import {
  BadgeCheck,
  BookOpen,
  Box,
  Cable,
  ChevronRight,
  CircleHelp,
  ExternalLink,
  Hexagon,
  Layers3,
  Plug,
  Ruler,
  ScanEye,
  Settings2,
  X,
  type LucideIcon,
} from 'lucide-react'
import type { Confidence, Evidence, Item, Language, Vehicle } from './model'

export const words = (lang: Language) => (vi: string, en: string) => (lang === 'vi' ? vi : en)
export const number = (lang: Language, n: number, digits = 3) =>
  n.toLocaleString(lang === 'vi' ? 'vi-VN' : 'en-US', { maximumFractionDigits: digits })
export const measure = (lang: Language, n: number | undefined, unit: string, digits = 3) =>
  n == null ? '—' : `${number(lang, n, digits)} ${unit}`

const kinds: Record<Item['kind'], [string, string]> = {
  System: ['Hệ thống', 'System'],
  Assembly: ['Cụm', 'Assembly'],
  Part: ['Chi tiết', 'Part'],
  Fastener: ['Liên kết', 'Fastener'],
  ECU: ['Bộ điều khiển', 'Controller'],
  Sensor: ['Cảm biến', 'Sensor'],
  Actuator: ['Bộ chấp hành', 'Actuator'],
  Splice: ['Điểm nối', 'Splice'],
  Ground: ['Điểm mát', 'Ground'],
  Fuse: ['Cầu chì', 'Fuse'],
  Relay: ['Rơ le', 'Relay'],
  Connector: ['Giắc', 'Connector'],
  Pin: ['Chân', 'Pin'],
  Wire: ['Dây', 'Wire'],
  Bus: ['Mạng', 'Bus'],
  Message: ['Bản tin', 'Message'],
  Signal: ['Tín hiệu', 'Signal'],
}
export const kindName = (kind: Item['kind'], lang: Language) => words(lang)(...kinds[kind])
export const icons: Partial<Record<Item['kind'], LucideIcon>> = {
  System: Layers3,
  Assembly: Settings2,
  Part: Box,
  Fastener: Hexagon,
  Wire: Cable,
  Pin: Plug,
  Connector: Plug,
}
export function KindIcon({ kind }: { kind: Item['kind'] }) {
  const Icon = icons[kind] ?? Cable
  return <Icon size={16} />
}

export const evidenceLabels: Record<Confidence, [string, string, LucideIcon]> = {
  verified: ['Đã xác minh', 'Verified', BadgeCheck],
  reference: ['Tham chiếu', 'Reference', BookOpen],
  estimated: ['Ước tính', 'Estimated', Ruler],
  unknown: ['Chưa biết', 'Unknown', CircleHelp],
}
export function Tag({ confidence, lang }: { confidence: Confidence; lang: Language }) {
  const [vi, en, Icon] = evidenceLabels[confidence]
  return (
    <span className={`tag ${confidence}`}>
      <Icon size={13} />
      {words(lang)(vi, en)}
    </span>
  )
}
export function Source({ source, lang }: { source: Evidence; lang: Language }) {
  const t = words(lang)
  return (
    <div className="source">
      <div className="between">
        <Tag confidence={source.confidence} lang={lang} />
        <span>{source.retrieved_at}</span>
      </div>
      {source.source_url ? (
        <a href={source.source_url} target="_blank" rel="noreferrer">
          {new URL(source.source_url).hostname}
          <ExternalLink size={13} />
        </a>
      ) : (
        <span>{t('Chưa có nguồn', 'Source unavailable')}</span>
      )}
      {source.license && <span>{source.license}</span>}
      {source.method && <p>{source.method}</p>}
    </div>
  )
}
export function Sources({ vehicle, lang }: { vehicle: Vehicle; lang: Language }) {
  return (
    <>
      {[vehicle, ...(vehicle.sources ?? [])].map((src) => (
        <Source key={src.source_url} source={src} lang={lang} />
      ))}
    </>
  )
}
export function IconButton({
  label,
  icon: Icon,
  onClick,
  active,
  disabled = false,
  className = '',
}: {
  label: string
  icon: LucideIcon
  onClick: () => void
  active?: boolean
  disabled?: boolean
  className?: string
}) {
  return (
    <button
      type="button"
      className={`icon-button ${className}`}
      title={label}
      aria-label={label}
      disabled={disabled}
      onClick={onClick}
      aria-pressed={active}
    >
      <Icon size={17} />
    </button>
  )
}
export function Dialog({
  lang,
  title,
  children,
  close,
  wide = false,
}: {
  lang: Language
  title: string
  children: ReactNode
  close: () => void
  wide?: boolean
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const dialog = ref.current
    if (!dialog) return
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return (
    <dialog ref={ref} aria-label={title} className={wide ? 'wide' : ''} onCancel={close}>
      <header className="between">
        <h2>{title}</h2>
        <IconButton label={words(lang)('Đóng', 'Close')} icon={X} onClick={close} />
      </header>
      <section className="dialog-content">{children}</section>
    </dialog>
  )
}
export const unknownText = (lang: Language) => words(lang)('Chưa có dữ liệu', 'Data unavailable')
export function DetailRows({ rows }: { rows: [string, ReactNode][] }) {
  return (
    <dl className="pairs">
      {rows.map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{value ?? '—'}</dd>
        </div>
      ))}
    </dl>
  )
}
export function MoreButton({
  label,
  onClick,
  icon: Icon = ScanEye,
}: {
  label: string
  onClick: () => void
  icon?: LucideIcon
}) {
  return (
    <button type="button" className="more" onClick={onClick}>
      <Icon size={16} />
      <span>{label}</span>
      <ChevronRight size={15} />
    </button>
  )
}
export function bodyName(vehicle: Vehicle, lang: Language) {
  const body = vehicle.body
  if (body === 'pickup' && lang === 'vi') return 'Bán tải'
  return body ? body[0].toUpperCase() + body.slice(1) : unknownText(lang)
}
export function marketName(v: Vehicle, lang: Language) {
  if (v.market === 'Virtual') return words(lang)('Mô phỏng', 'Virtual')
  return v.market
}
export function propulsion(vehicle: Vehicle, lang: Language) {
  const type = vehicle.powertrain
  if (!type) return unknownText(lang)
  const t = words(lang)
  return type === 'gasoline'
    ? t('Xăng', 'Gasoline')
    : type === 'BEV'
      ? t('Điện', 'Electric')
      : type === 'diesel'
        ? 'Diesel'
        : type === 'hybrid'
          ? 'Hybrid'
          : type
}
