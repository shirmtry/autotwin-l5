import { useEffect, useRef, useState } from 'react'
import {
  Box,
  Crosshair,
  Eye,
  EyeOff,
  Layers3,
  Maximize2,
  Minimize2,
  Minus,
  MousePointer2,
  Plus,
  RotateCcw,
  Scan,
  UnfoldHorizontal,
} from 'lucide-react'
import { type Inventory, type Language, type Mechanical, title } from './model'
import { createRenderer, type CameraPreset, type ViewMode } from './renderer'
import { IconButton, words } from './ui'

function FlatView({
  ix,
  selected,
  lang,
  exploded,
}: {
  ix: Inventory
  selected?: Mechanical
  lang: Language
  exploded: number
}) {
  const boxes = selected
    ? [selected, ...ix.descendant(selected.id)]
    : ix.twin.mechanical.filter((item) => item.kind === 'Part')
  return (
    <div className="flat-view">
      <svg
        aria-label={words(lang)('Hình chiếu cạnh', 'Side projection')}
        role="img"
        viewBox="-280 -210 560 275"
      >
        <title>{words(lang)('Hình chiếu cạnh', 'Side projection')}</title>
        <path d="M-260 0H260" stroke="#638494" />
        {boxes.map((item) => {
          if (!item.size_m) return null
          const [x, , z] = item.xyz_m
          const [dx, , dz] = item.size_m
          const mx = -x * (100 + exploded * 15),
            mz = -z * (100 + exploded * 20)
          const box =
            item.id.startsWith('m_tyre') || item.id.startsWith('m_rim') ? (
              <circle r={dx * 50} cx={mx} cy={mz} />
            ) : (
              <rect x={mx - dx * 50} y={mz - dz * 50} width={dx * 100} height={dz * 100} />
            )
          return (
            <g
              key={item.id}
              fill={selected ? '#3bd9bf64' : '#78b4da48'}
              stroke={selected ? '#4de7d1' : '#8bbdd6'}
              strokeWidth="0.55"
            >
              {box}
              <title>{title(item, lang)}</title>
            </g>
          )
        })}
      </svg>
      <p>
        {words(lang)(
          'WebGL 2 không khả dụng. Đang hiển thị hình chiếu cạnh từ BOM.',
          'WebGL 2 unavailable. Showing a side projection from BOM data.',
        )}
      </p>
    </div>
  )
}

export default function Stage({
  ix,
  selected,
  select,
  lang,
  expanded,
  expand,
}: {
  ix: Inventory
  selected?: Mechanical
  select: (id: string) => void
  lang: Language
  expanded: boolean
  expand: () => void
}) {
  const t = words(lang)
  const host = useRef<HTMLDivElement>(null)
  const renderer = useRef<ReturnType<typeof createRenderer>>(null)
  const tip = useRef<HTMLDivElement>(null)
  const [mode, setMode] = useState<ViewMode>('skin')
  const [fallback, setFallback] = useState(false)
  const [isolated, setIsolated] = useState(false)
  const [exploded, setExploded] = useState(0)
  const [preset, setPreset] = useState<CameraPreset>('home')
  const labels = useRef({ select, lang })
  labels.current = { select, lang }
  useEffect(() => {
    const box = host.current
    if (!box) return
    const onHover = (id: string, x: number, y: number) => {
      const hint = tip.current
      if (!hint) return
      const item = ix.byID.get(id)
      hint.hidden = !item
      if (item) {
        hint.textContent = title(item, labels.current.lang)
        hint.style.left = `${Math.min(x + 12, box.clientWidth - hint.offsetWidth - 12)}px`
        hint.style.top = `${Math.max(4, y - 41)}px`
      }
    }
    try {
      renderer.current = createRenderer(box, ix, (id) => labels.current.select(id), onHover)
    } catch (error) {
      console.warn('3D scene unavailable', error)
    }
    if (!renderer.current) setFallback(true)
    return () => {
      renderer.current?.dispose()
      renderer.current = null
    }
  }, [ix])
  useEffect(() => {
    renderer.current?.update({ mode, exploded, isolated, selected: selected?.id })
  }, [mode, exploded, isolated, selected])
  function reset() {
    setPreset('home')
    setExploded(0)
    setIsolated(false)
    setMode('skin')
    renderer.current?.view('home')
    select('')
  }
  const options = [
    ['skin', t('Ngoại thất', 'Exterior'), Box],
    ['xray', t('Xuyên thấu', 'X-ray'), Scan],
    ['blocks', t('Dạng khối', 'Blocks'), Layers3],
  ] as const
  return (
    <section className="stage" aria-label={t('Mô hình 3D', '3D model')}>
      <div ref={host} className="viewport" />
      {fallback && <FlatView ix={ix} selected={selected} lang={lang} exploded={exploded} />}
      <div className="stage-label">
        <div className="button-group">
          {!fallback &&
            options.map(([key, label, Icon]) => (
              <button type="button" key={key} aria-pressed={key === mode} onClick={() => setMode(key)}>
                <Icon size={15} />
                {label}
              </button>
            ))}
        </div>
        <IconButton
          icon={expanded ? Minimize2 : Maximize2}
          onClick={expand}
          label={expanded ? t('Thu gọn', 'Exit expanded view') : t('Mở rộng', 'Expand view')}
        />
      </div>
      <div className="hover-label" ref={tip} hidden />
      {!fallback && (
        <div className="tool-rail">
          <IconButton
            icon={Plus}
            label={t('Phóng to', 'Zoom in')}
            onClick={() => renderer.current?.zoom(1.24)}
          />
          <IconButton
            icon={Minus}
            label={t('Thu nhỏ', 'Zoom out')}
            onClick={() => renderer.current?.zoom(1 / 1.24)}
          />
          <IconButton
            icon={Crosshair}
            label={t('Đưa chi tiết vào giữa', 'Focus selection')}
            onClick={() => renderer.current?.focus()}
            disabled={!selected}
          />
          <IconButton
            icon={isolated ? EyeOff : Eye}
            label={t('Chỉ hiện mục chọn', 'Isolate selection')}
            onClick={() => setIsolated(!isolated)}
            disabled={!selected}
            active={!!selected && isolated}
          />
          <IconButton icon={RotateCcw} label={t('Khôi phục góc nhìn', 'Reset view')} onClick={reset} />
        </div>
      )}
      <div className="scene-controls">
        {!fallback && (
          <select
            className="camera"
            aria-label={t('Góc nhìn', 'View')}
            value={preset}
            onChange={(event) => {
              const key = event.target.value as CameraPreset
              setPreset(key)
              renderer.current?.view(key)
            }}
          >
            <option value="home">{t('Phối cảnh', 'Isometric')}</option>
            <option value="side">{t('Bên trái', 'Left')}</option>
            <option value="top">{t('Từ trên', 'Top')}</option>
            <option value="front">{t('Phía trước', 'Front')}</option>
          </select>
        )}
        <label className="explode">
          <UnfoldHorizontal size={16} />
          <span>{t('Tách lớp', 'Explode')}</span>
          <input
            type="range"
            min={0}
            max={100}
            value={Math.round(exploded * 100)}
            onChange={(event) => setExploded(Number(event.target.value) / 100)}
            aria-label={t('Tách lớp', 'Explode')}
          />
          <output>{Math.round(exploded * 100)}%</output>
        </label>
      </div>
      {!fallback && (
        <div className="stage-footer">
          <span>
            <MousePointer2 size={13} />
            {t('Kéo để xoay · Cuộn để thu phóng', 'Drag to orbit · Scroll to zoom')}
          </span>
          <span>{t('Hình học minh họa', 'Illustrative geometry')}</span>
        </div>
      )}
    </section>
  )
}
