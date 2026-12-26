import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowLeftRight,
  Box,
  Cable,
  ChevronDown,
  CircleAlert,
  Download,
  Files,
  Globe2,
  Hexagon,
  Layers3,
  ListTree,
  LoaderCircle,
  Monitor,
  ScanLine,
  Settings2,
} from 'lucide-react'
import {
  type Language,
  type Summary,
  type Twin,
  inventory,
  isMechanical,
  readGenerated,
  title,
} from './model'
import { Tag, bodyName, number, words } from './ui'
import { InventoryNav } from './Inventory'
import { Inspector, EmptyTwin } from './Inspector'
import { Wiring } from './Wiring'
import { Compare, Downloads, Picker, Vin } from './Dialogs'
import '@fontsource-variable/manrope'
import './base.css'

const Stage = lazy(() => import('./Stage'))
type DialogKey = 'picker' | 'compare' | 'vin' | 'download'
function useData<T>(id: string) {
  const [loaded, setLoaded] = useState<{ id: string; attempt: number; data?: T; error?: boolean }>()
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    if (!id) return
    const controller = new AbortController()
    readGenerated<T>(id, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setLoaded({ id, attempt, data })
      })
      .catch(() => {
        if (!controller.signal.aborted) setLoaded({ id, attempt, error: true })
      })
    return () => controller.abort()
  }, [id, attempt])
  const current = loaded?.id === id && loaded.attempt === attempt ? loaded : undefined
  return {
    data: current?.data,
    error: current?.error,
    retry: () => {
      setAttempt((a) => a + 1)
    },
  }
}

function Pending({ lang }: { lang: Language }) {
  return (
    <div className="waiting">
      <LoaderCircle size={25} />
      {words(lang)('Đang tải mô hình…', 'Loading twin…')}
    </div>
  )
}
function Workspace({ twin, lang }: { twin: Twin; lang: Language }) {
  const ix = useMemo(() => inventory(twin), [twin])
  const [id, setID] = useState('')
  const [expanded, setExpanded] = useState(false)
  const [electric, setElectric] = useState(false)
  const [panel, setPanel] = useState<'model' | 'inventory' | 'details'>('model')
  const selected = ix.byID.get(id)
  const t = words(lang)
  useEffect(() => {
    const onEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && !document.querySelector('dialog[open]')) setExpanded(false)
    }
    document.addEventListener('keydown', onEscape)
    return () => document.removeEventListener('keydown', onEscape)
  }, [])
  const select = (key: string) => {
    const item = ix.byID.get(key)
    const change = item && electric === isMechanical(item)
    if (change) {
      setElectric(!electric)
      setExpanded(false)
    }
    setID(key)
    if ((key && panel === 'inventory') || change) setPanel('model')
  }
  const nav = { ix, lang, selected, select, electric }
  const loaded = !!twin.mechanical.length
  const summary = electric
    ? (['ECU', 'Connector', 'Pin', 'Wire'] as const)
    : (['System', 'Assembly', 'Part', 'Fastener'] as const)
  const labels = {
    System: t('Hệ thống', 'Systems'),
    Assembly: t('Cụm', 'Assemblies'),
    Part: t('Chi tiết', 'Parts'),
    Fastener: t('Liên kết', 'Fasteners'),
    ECU: 'ECU',
    Connector: t('Giắc', 'Connectors'),
    Pin: t('Chân', 'Pins'),
    Wire: t('Dây', 'Wires'),
  }
  const icons = {
    System: Layers3,
    Assembly: Settings2,
    Part: Box,
    Fastener: Hexagon,
    ECU: Monitor,
    Connector: Cable,
    Pin: ListTree,
    Wire: Cable,
  }
  const modes = [
    ['model', t('Mô hình', 'Model'), Box],
    ['inventory', t('Danh mục', 'Inventory'), ListTree],
    ['details', t('Chi tiết', 'Details'), Files],
  ] as const
  return (
    <main
      className={`workspace${expanded ? ' expanded' : ''}${loaded ? '' : ' oem-mode'}`}
      data-panel={panel}
    >
      <div className="workspace-top">
        <div className="model-title">
          <h1>
            {twin.vehicle.make} {twin.vehicle.model}
          </h1>
          <Tag confidence={twin.vehicle.confidence} lang={lang} />
        </div>
        <div className="model-subtitle">
          {[
            twin.vehicle.year,
            bodyName(twin.vehicle, lang),
            twin.vehicle.engine,
            twin.vehicle.trim,
            twin.vehicle.transmission,
          ]
            .filter(Boolean)
            .join('  ·  ')}
        </div>
        {loaded && (
          <div className="mode-switch">
            {[false, true].map((v) => (
              <button
                type="button"
                key={String(v)}
                aria-pressed={v === electric}
                onClick={() => {
                  if (v !== electric) {
                    setID('')
                    setElectric(v)
                  }
                  setPanel('model')
                }}
              >
                {v ? <Cable size={17} /> : <Box size={17} />}
                {v ? t('Sơ đồ điện', 'Wiring') : t('Cơ khí 3D', 'Mechanical 3D')}
              </button>
            ))}
          </div>
        )}
      </div>
      {loaded && (
        <div className="mobile-tabs">
          {modes.map(([key, label, Icon]) => (
            <button type="button" key={key} aria-pressed={key === panel} onClick={() => setPanel(key)}>
              <Icon size={16} />
              {label}
              {key === 'details' && selected && <i />}
            </button>
          ))}
        </div>
      )}
      <div className="layout">
        {loaded ? (
          <>
            <InventoryNav key={electric ? 'wires' : 'mechanical'} {...nav} />
            <div className="canvas-area">
              {electric ? (
                <Wiring
                  ix={ix}
                  selected={selected && !isMechanical(selected) ? selected : undefined}
                  lang={lang}
                  select={select}
                />
              ) : (
                <Suspense fallback={<Pending lang={lang} />}>
                  <Stage
                    ix={ix}
                    lang={lang}
                    selected={selected && isMechanical(selected) ? selected : undefined}
                    select={select}
                    expanded={expanded}
                    expand={() => setExpanded(!expanded)}
                  />
                </Suspense>
              )}
              {selected && (
                <button className="mobile-current" type="button" onClick={() => setPanel('details')}>
                  {title(selected, lang)}
                  <ChevronDown size={14} />
                </button>
              )}
              <div className="summary-strip">
                {summary.map((kind) => {
                  const Icon = icons[kind]
                  return (
                    <div key={kind}>
                      <Icon size={19} />
                      <span>
                        <b>{number(lang, ix.kinds.get(kind)?.length ?? 0)}</b>
                        {labels[kind]}
                      </span>
                    </div>
                  )
                })}
              </div>
            </div>
          </>
        ) : (
          <EmptyTwin ix={ix} lang={lang} />
        )}
        <Inspector {...nav} />
      </div>
    </main>
  )
}

function App() {
  const [lang, setLang] = useState<Language>('vi')
  const [dialog, setDialog] = useState<DialogKey>()
  const [id, setID] = useState('')
  const index = useData<Summary[]>('index')
  const cars = index.data ?? []
  const current = cars.find((c) => c.id === id) ?? cars[0]
  const doc = useData<Twin>(current?.id ?? '')
  const t = words(lang)
  useEffect(() => {
    document.documentElement.lang = lang
    document.title = `${current?.model ?? 'AutoTwin'} · AutoTwin L5`
  }, [current, lang])
  const close = () => setDialog(undefined)
  const shared = { lang, current, cars, close, load: setID }
  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <img src={`${import.meta.env.BASE_URL}mark.svg`} width="34" height="34" alt="" />
          AutoTwin<small>L5</small>
        </div>
        <button
          className="pick"
          type="button"
          onClick={() => setDialog('picker')}
          disabled={!current}
          title={t('Chọn xe', 'Choose vehicle')}
        >
          <Layers3 size={17} />
          {t('Chọn xe', 'Choose vehicle')}
          <ChevronDown size={15} />
        </button>
        <nav aria-label={t('Công cụ', 'Tools')}>
          <button
            className="nav-action"
            type="button"
            onClick={() => setDialog('compare')}
            disabled={!current}
          >
            <ArrowLeftRight size={17} />
            <span>{t('So sánh', 'Compare')}</span>
          </button>
          <button className="nav-action" type="button" onClick={() => setDialog('vin')}>
            <ScanLine size={17} />
            <span>{t('Giải mã VIN', 'Decode VIN')}</span>
          </button>
          <button
            className="nav-action lang"
            type="button"
            onClick={() => setLang(lang === 'vi' ? 'en' : 'vi')}
            aria-label={t('English', 'Tiếng Việt')}
          >
            <Globe2 size={17} />
            {lang === 'vi' ? 'EN' : 'VI'}
          </button>
          <button
            type="button"
            className="primary"
            disabled={!doc.data}
            aria-label={t('Xuất dữ liệu', 'Export data')}
            onClick={() => setDialog('download')}
          >
            <Download size={16} />
            <span>{t('Xuất dữ liệu', 'Export data')}</span>
          </button>
        </nav>
      </header>
      {index.error || doc.error || (index.data && !current) ? (
        <div className="unavailable">
          <CircleAlert size={32} />
          <h2>{t('Không có dữ liệu xe', 'Catalogue unavailable')}</h2>
          <p>
            {t(
              'Kiểm tra kết nối hoặc tạo lại chỉ mục nếu chạy trên máy cá nhân.',
              'Check the connection or rebuild the catalogue if running locally.',
            )}
          </p>
          <button
            type="button"
            className="primary"
            onClick={() => {
              index.retry()
              doc.retry()
            }}
          >
            {t('Thử lại', 'Retry')}
          </button>
        </div>
      ) : doc.data ? (
        <Workspace key={doc.data.vehicle.id} twin={doc.data} lang={lang} />
      ) : (
        <Pending lang={lang} />
      )}
      <footer>
        <span>
          {t(
            'Chỉ mô phỏng · Chưa được chứng nhận SAE Level 5',
            'Simulation only · No SAE Level 5 certification',
          )}
        </span>
        <a href="https://github.com/shirmtry/autotwin-l5" target="_blank" rel="noreferrer">
          GitHub ↗
        </a>
      </footer>
      {dialog === 'picker' && current && <Picker {...shared} />}
      {dialog === 'compare' && current && <Compare {...shared} />}
      {dialog === 'vin' && <Vin {...shared} />}
      {dialog === 'download' && doc.data && <Downloads twin={doc.data} lang={lang} close={close} />}
    </div>
  )
}
const root = document.getElementById('root')
if (root) createRoot(root).render(<App />)
