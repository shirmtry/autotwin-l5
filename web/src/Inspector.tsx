import {
  Box,
  Cable,
  ChevronRight,
  Database,
  ExternalLink,
  Gauge,
  Info,
  Layers3,
  Plug,
  X,
  Zap,
} from 'lucide-react'
import type { ReactNode } from 'react'
import {
  type Electrical,
  type Inventory,
  type Item,
  type Language,
  type Mechanical,
  isMechanical,
  title,
} from './model'
import {
  DetailRows,
  IconButton,
  KindIcon,
  MoreButton,
  Source,
  Sources,
  Tag,
  bodyName,
  evidenceLabels,
  kindName,
  marketName,
  measure,
  number,
  propulsion,
  words,
} from './ui'

export function Coverage({ ix, lang }: { ix: Inventory; lang: Language }) {
  const t = words(lang)
  const { coverage, vehicle } = ix.twin
  const keys = Object.keys(evidenceLabels) as (keyof typeof coverage)[]
  return (
    <section className="coverage">
      <div className="between">
        <h3>{t('Độ phủ bản ghi', 'Record coverage')}</h3>
        <a
          aria-label={t('Quy tắc tính độ phủ', 'Coverage method')}
          href="https://github.com/shirmtry/autotwin-l5/blob/main/schema/CONTRACT.md#validation-and-reporting"
          target="_blank"
          rel="noreferrer"
        >
          <Info size={15} />
        </a>
      </div>
      <div className="coverage-track">
        {keys.map((k) => (
          <i key={k} className={k} style={{ width: `${coverage[k]}%` }} />
        ))}
      </div>
      <div className="legend">
        {keys.map((k) => (
          <div key={k}>
            <i className={k} />
            <span>{t(evidenceLabels[k][0], evidenceLabels[k][1])}</span>
            <b>{number(lang, coverage[k], 2)}%</b>
          </div>
        ))}
      </div>
      <p className="caption">
        {vehicle.confidence === 'reference'
          ? t('Trong phạm vi thiết kế mô phỏng đã khai báo.', 'Within the declared simulation design.')
          : t(
              'Mỗi mục chưa có được tính là một khoảng trống.',
              'Each unavailable section counts as one gap.',
            )}
      </p>
    </section>
  )
}

export function Overview({ ix, lang }: { ix: Inventory; lang: Language }) {
  const { vehicle: v, metrics } = ix.twin
  const t = words(lang)
  return (
    <>
      <section className="inspector-block">
        <h3>{t('Cấu hình xe', 'Vehicle profile')}</h3>
        <DetailRows
          rows={[
            [t('Thân xe', 'Body'), bodyName(v, lang)],
            [t('Động lực', 'Powertrain'), propulsion(v, lang)],
            [t('Động cơ', 'Engine'), v.engine],
            [t('Hộp số', 'Transmission'), v.transmission],
            [t('Phiên bản', 'Trim'), v.trim],
            [t('Thị trường', 'Market'), marketName(v, lang)],
            [t('Khối lượng', 'Mass'), measure(lang, v.mass_kg, 'kg')],
          ]}
        />
        {v.length_m != null && (
          <details>
            <summary>{t('Kích thước và động lực học', 'Dimensions and dynamics')}</summary>
            <DetailRows
              rows={[
                [t('Dài', 'Length'), measure(lang, v.length_m, 'm')],
                [t('Rộng', 'Width'), measure(lang, v.width_m, 'm')],
                [t('Cao', 'Height'), measure(lang, v.height_m, 'm')],
                [t('Chiều dài cơ sở', 'Wheelbase'), measure(lang, v.wheelbase_m, 'm')],
                [t('Lực kéo tối đa', 'Drive force limit'), measure(lang, v.max_drive_n, 'N')],
                [t('Lực phanh tối đa', 'Brake force limit'), measure(lang, v.max_brake_n, 'N')],
                [t('Góc lái tối đa', 'Steering limit'), measure(lang, v.max_steer_rad, 'rad')],
                [t('Khối lượng BOM', 'BOM mass'), measure(lang, metrics.bom_mass_kg, 'kg')],
                [t('Sai số khối lượng', 'Mass error'), measure(lang, metrics.mass_error_pct, '%')],
              ]}
            />
          </details>
        )}
      </section>
      <Coverage ix={ix} lang={lang} />
      <section className="inspector-block">
        <h3>{t('Nguồn dữ liệu', 'Data sources')}</h3>
        <Sources vehicle={v} lang={lang} />
        {v.notes && (
          <details>
            <summary>{t('Ghi chú gốc', 'Source notes')}</summary>
            <p className="caption">{v.notes}</p>
          </details>
        )}
      </section>
    </>
  )
}

type InspectProps = { ix: Inventory; lang: Language; select: (id: string) => void }
function MechanicalInfo({ ix, lang, item, select }: { item: Mechanical } & InspectProps) {
  const t = words(lang)
  const children = ix.children.get(item.id) ?? []
  const devices = ix.twin.electrical.filter((x) => x.details?.part === item.id)
  const rows: [string, ReactNode][] = []
  const total = ix.descendant(item.id).reduce((s, x) => s + (x.mass_kg ?? 0) * (x.quantity ?? 0), 0)
  if (item.material) rows.push([t('Vật liệu', 'Material'), item.material])
  if (item.mass_kg) rows.push([t('Khối lượng', 'Unit mass'), measure(lang, item.mass_kg, 'kg', 5)])
  if (item.quantity) rows.push([t('Số lượng', 'Quantity'), item.quantity])
  if (!item.mass_kg && total) rows.push([t('Khối lượng con', 'Child mass'), measure(lang, total, 'kg')])
  if (item.kind === 'Fastener')
    rows.push(
      [t('Kiểu', 'Type'), item.type],
      [t('Ren', 'Thread'), item.thread],
      [t('Chiều dài', 'Length'), measure(lang, item.length_mm, 'mm')],
      [t('Cấp bền', 'Grade'), item.grade],
      [t('Mô men siết', 'Torque'), measure(lang, item.torque_nm ?? undefined, 'N·m')],
    )
  rows.push(
    [t('Mối ghép', 'Joint'), item.joint],
    [t('Vị trí XYZ', 'XYZ position'), `${item.xyz_m.map((n) => number(lang, n, 6)).join(' · ')} m`],
  )
  if (item.size_m)
    rows.push([t('Kích thước', 'Size'), `${item.size_m.map((n) => number(lang, n * 1000)).join(' × ')} mm`])
  return (
    <>
      <DetailRows rows={rows} />
      {children.length > 0 && (
        <details open={children.length <= 6}>
          <summary>
            {t('Bộ phận con', 'Child records')} ({children.length})
          </summary>
          {children.map((c) => (
            <MoreButton label={title(c, lang)} key={c.id} icon={Box} onClick={() => select(c.id)} />
          ))}
        </details>
      )}
      {devices.length > 0 && (
        <details open={devices.length <= 4}>
          <summary>
            {t('Mạch điện liên quan', 'Electrical references')} ({devices.length})
          </summary>
          {devices.map((c) => (
            <MoreButton label={title(c, lang)} key={c.id} icon={Cable} onClick={() => select(c.id)} />
          ))}
        </details>
      )}
    </>
  )
}

const fieldNames: Record<string, [string, string]> = {
  current_a: ['Dòng điện (A)', 'Current (A)'],
  voltage_v: ['Điện áp (V)', 'Voltage (V)'],
  rating_a: ['Định mức (A)', 'Rating (A)'],
  length_m: ['Chiều dài (m)', 'Length (m)'],
  color: ['Màu', 'Color'],
  area_mm2: ['Tiết diện (mm²)', 'Section (mm²)'],
  number: ['Số chân', 'Pin number'],
  protocol: ['Giao thức', 'Protocol'],
  unit: ['Đơn vị', 'Unit'],
  role: ['Vai trò', 'Role'],
  limit_a: ['Giới hạn (A)', 'Limit (A)'],
  line: ['Đường tín hiệu', 'Data line'],
  open_reason: ['Lý do chân hở', 'Open reason'],
  capacity_a: ['Khả năng cấp (A)', 'Capacity (A)'],
  rail: ['Đường cấp', 'Rail'],
  port: ['Cổng', 'Port'],
  coil_a: ['Cuộn dây (A)', 'Coil (A)'],
}
function ElectricalInfo({ ix, lang, item, select }: { item: Electrical } & InspectProps) {
  const t = words(lang)
  const rows: [string, ReactNode][] = []
  const related = new Set<string>()
  for (const [key, value] of Object.entries({ ...item, ...item.details })) {
    if (
      [
        'source_url',
        'license',
        'retrieved_at',
        'confidence',
        'kind',
        'name',
        'name_vi',
        'id',
        'details',
      ].includes(key)
    )
      continue
    if (typeof value === 'string' && ix.byID.has(value)) {
      if (value !== item.id) related.add(value)
      continue
    }
    if (Array.isArray(value) && value.every((x) => ix.byID.has(x))) {
      for (const member of value) related.add(member)
      continue
    }
    rows.push([
      fieldNames[key] ? t(...fieldNames[key]) : key,
      Array.isArray(value)
        ? value.join(', ')
        : typeof value === 'object'
          ? JSON.stringify(value)
          : String(value),
    ])
  }
  for (const neighbour of ix.twin.electrical) {
    if (
      [
        neighbour.a,
        neighbour.b,
        neighbour.device,
        neighbour.message,
        neighbour.connector,
        neighbour.bus,
      ].includes(item.id)
    )
      related.add(neighbour.id)
  }
  return (
    <>
      <DetailRows rows={rows} />
      {related.size > 0 && (
        <div className="related">
          <h3>{t('Liên kết', 'Connections')}</h3>
          {Array.from(related, (id) => {
            const other = ix.byID.get(id)
            return other ? (
              <MoreButton
                key={id}
                icon={isMechanical(other) ? Layers3 : Plug}
                label={title(other, lang)}
                onClick={() => select(id)}
              />
            ) : null
          })}
        </div>
      )}
    </>
  )
}
export function Inspector({ ix, lang, selected, select }: { selected?: Item } & InspectProps) {
  const t = words(lang)
  const path = selected ? ix.ancestors(selected.id) : []
  return (
    <aside className="inspector pane">
      <div className="pane-header">
        <h2>
          {selected ? <Database size={17} /> : <Gauge size={17} />}
          {selected ? t('Chi tiết', 'Inspector') : t('Thông số', 'Specifications')}
        </h2>
        {selected && (
          <IconButton label={t('Bỏ chọn', 'Clear selection')} icon={X} onClick={() => select('')} />
        )}
      </div>
      <div className="inner-scroll" key={selected?.id ?? 'root'}>
        {selected ? (
          <>
            <section className="inspector-block">
              <div className="record-type">
                <KindIcon kind={selected.kind} />
                {kindName(selected.kind, lang)}
              </div>
              <h3 className="record-name">{title(selected, lang)}</h3>
              <code>{selected.id}</code>
              {path.length > 1 && (
                <div className="breadcrumb">
                  {path.slice(0, -1).map((parent) => (
                    <button key={parent.id} type="button" onClick={() => select(parent.id)}>
                      {title(parent, lang)}
                      <ChevronRight size={12} />
                    </button>
                  ))}
                </div>
              )}
              {isMechanical(selected) ? (
                <MechanicalInfo ix={ix} lang={lang} item={selected} select={select} />
              ) : (
                <ElectricalInfo ix={ix} lang={lang} item={selected} select={select} />
              )}
            </section>
            <section className="inspector-block">
              <h3>{t('Nguồn bản ghi', 'Record source')}</h3>
              <Source source={selected} lang={lang} />
            </section>
          </>
        ) : (
          <Overview ix={ix} lang={lang} />
        )}
      </div>
    </aside>
  )
}

export function EmptyTwin({ ix, lang }: { ix: Inventory; lang: Language }) {
  const { vehicle, unknown } = ix.twin
  const t = words(lang)
  return (
    <div className="oem pane">
      <div className="inner-scroll">
        <div className="oem-hero">
          <Tag confidence={vehicle.confidence} lang={lang} />
          <h2>
            {vehicle.make} {vehicle.model}
          </h2>
          <p>
            {t(
              'Chỉ có thông tin nhận dạng được công bố. Chưa có BOM, sơ đồ điện hoặc mô hình động lực học cho biến thể này.',
              'Only the published identity is available. This variant has no documented BOM, harness or dynamics model.',
            )}
          </p>
          {vehicle.source_url && (
            <a href={vehicle.source_url} target="_blank" rel="noreferrer">
              {t('Đối chiếu nguồn gốc', 'Inspect original source')}
              <ExternalLink size={14} />
            </a>
          )}
        </div>
        <div className="missing">
          <h3>
            <Zap size={16} /> {t('Dữ liệu còn thiếu', 'Missing records')} ({unknown.length})
          </h3>
          <div>
            {unknown.map((field) => (
              <code key={field.field} title={t('Chưa có nguồn', 'No source available')}>
                {field.field}
              </code>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
