import { type FormEvent, type ReactNode, useEffect, useRef, useState } from 'react'
import {
  ArrowRight,
  Check,
  Download,
  ExternalLink,
  FileCode,
  FileSpreadsheet,
  LockKeyhole,
  Search,
} from 'lucide-react'
import { type Language, type Summary, type Twin, exportTwin, maskedVin, norm, vehicleTitle } from './model'
import {
  DetailRows,
  Dialog,
  Sources,
  Tag,
  bodyName,
  marketName,
  measure,
  number,
  propulsion,
  words,
} from './ui'

type Common = { lang: Language; close: () => void }
type Pick = Common & { current: Summary; cars: Summary[]; load: (id: string) => void }
function unique<T>(a: T[]) {
  return [...new Set(a)]
}
export function Picker({ current, cars, load, lang, close }: Pick) {
  const t = words(lang)
  const [make, setMake] = useState('')
  const [model, setModel] = useState('')
  const [year, setYear] = useState('')
  const [term, setTerm] = useState('')
  const byMake = cars.filter((v) => !make || v.make === make)
  const byModel = byMake.filter((v) => !model || v.model === model)
  const matches = byModel.filter(
    (v) =>
      (!year || String(v.year) === year) &&
      norm(`${vehicleTitle(v)} ${v.engine} ${v.transmission}`).includes(norm(term)),
  )
  return (
    <Dialog title={t('Chọn xe', 'Choose vehicle')} lang={lang} close={close} wide>
      <div className="search-field">
        <Search size={16} />
        <input
          type="search"
          aria-label={t('Tìm xe', 'Find vehicle')}
          placeholder={t('Tên xe, phiên bản, động cơ…', 'Model, variant, engine…')}
          value={term}
          onChange={(e) => setTerm(e.target.value)}
        />
      </div>
      <div className="pick-filters">
        <label>
          {t('Hãng', 'Make')}
          <select
            value={make}
            onChange={(e) => {
              setMake(e.target.value)
              setModel('')
              setYear('')
            }}
          >
            <option value="">{t('Tất cả', 'All')}</option>
            {unique(cars.map((v) => v.make)).map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
        </label>
        <label>
          {t('Mẫu', 'Model')}
          <select
            value={model}
            onChange={(e) => {
              setModel(e.target.value)
              setYear('')
            }}
          >
            <option value="">{t('Tất cả', 'All')}</option>
            {unique(byMake.map((v) => v.model)).map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
        </label>
        <label>
          {t('Đời xe', 'Year')}
          <select value={year} onChange={(e) => setYear(e.target.value)}>
            <option value="">{t('Tất cả', 'All')}</option>
            {unique(byModel.map((v) => v.year)).map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
        </label>
      </div>
      <p className="caption">
        {matches.length} {t('biến thể', 'variants')}
      </p>
      <div className="cars">
        {matches.map((v) => (
          <button
            type="button"
            key={v.id}
            aria-current={v.id === current.id}
            onClick={() => {
              load(v.id)
              close()
            }}
          >
            <span>
              <strong>
                {v.make} {v.model}
              </strong>
              <small>
                {[v.year, v.trim, v.engine, v.transmission, marketName(v, lang)].filter(Boolean).join(' · ')}
              </small>
            </span>
            <Tag confidence={v.confidence} lang={lang} />
            {v.id === current.id ? <Check size={17} /> : <ArrowRight size={17} />}
          </button>
        ))}
      </div>
    </Dialog>
  )
}

export function Compare({ current, cars, load, lang, close }: Pick) {
  const t = words(lang)
  const [left, setLeft] = useState(current)
  const [right, setRight] = useState(cars.find((v) => v.id !== current.id))
  function selector(side: Summary, set: (v: Summary) => void, other: Summary) {
    return (
      <select
        aria-label={side === left ? t('Xe thứ nhất', 'First vehicle') : t('Xe thứ hai', 'Second vehicle')}
        value={side.id}
        onChange={(e) => {
          const v = cars.find((v) => v.id === e.target.value)
          if (v) set(v)
        }}
      >
        {cars.map((v) => (
          <option key={v.id} value={v.id} disabled={v.id === other.id}>
            {vehicleTitle(v)}
          </option>
        ))}
      </select>
    )
  }
  const rows: [string, (v: Summary) => ReactNode][] = [
    [t('Nguồn gốc', 'Provenance'), (v) => <Tag lang={lang} confidence={v.confidence} />],
    [t('Năm', 'Year'), (v) => v.year],
    [t('Phiên bản', 'Trim'), (v) => v.trim],
    [t('Thị trường', 'Market'), (v) => marketName(v, lang)],
    [t('Thân xe', 'Body'), (v) => bodyName(v, lang)],
    [t('Động lực', 'Powertrain'), (v) => propulsion(v, lang)],
    [t('Động cơ', 'Engine'), (v) => v.engine],
    [t('Hộp số', 'Transmission'), (v) => v.transmission],
    [t('Khối lượng', 'Mass'), (v) => measure(lang, v.mass_kg, 'kg')],
    [t('Chiều dài cơ sở', 'Wheelbase'), (v) => measure(lang, v.wheelbase_m, 'm')],
    [t('Đã xác minh', 'Verified'), (v) => `${number(lang, v.coverage.verified, 2)}%`],
    [t('Tham chiếu', 'Reference'), (v) => `${number(lang, v.coverage.reference, 2)}%`],
    [t('Ước tính', 'Estimated'), (v) => `${number(lang, v.coverage.estimated, 2)}%`],
    [t('Chưa biết', 'Unknown'), (v) => `${number(lang, v.coverage.unknown, 2)}%`],
    [t('Nguồn', 'Sources'), (v) => <Sources vehicle={v} lang={lang} />],
    [
      t('Mở xe', 'Inspect'),
      (v) => (
        <button
          type="button"
          className="soft"
          onClick={() => {
            load(v.id)
            close()
          }}
        >
          {v.model}
          <ArrowRight size={14} />
        </button>
      ),
    ],
  ]
  return (
    <Dialog title={t('So sánh xe', 'Compare vehicles')} lang={lang} close={close} wide>
      {right ? (
        <>
          <div className="compare-pick">
            {selector(left, setLeft, right)}
            {selector(right, setRight, left)}
          </div>
          <table className="compare">
            <thead>
              <tr>
                <th>{t('Thông số', 'Field')}</th>
                <th>{left.model}</th>
                <th>{right.model}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map(([name, value]) => (
                <tr key={name}>
                  <th scope="row">{name}</th>
                  <td>{value(left) ?? '—'}</td>
                  <td>{value(right) ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="caption">
            {t(
              'Dấu gạch ngang chỉ dữ liệu chưa có. Tỷ lệ tính theo số bản ghi.',
              'A dash marks missing values. Percentages count records.',
            )}
          </p>
        </>
      ) : (
        <p>
          {t(
            'Cần ít nhất hai xe để so sánh. Danh mục hiện có một xe.',
            'Comparison needs two vehicles. The catalogue currently contains one vehicle.',
          )}
        </p>
      )}
    </Dialog>
  )
}

export function Downloads({ twin, lang, close }: Common & { twin: Twin }) {
  const t = words(lang)
  return (
    <Dialog lang={lang} title={t('Xuất dữ liệu', 'Export data')} close={close}>
      <h3>
        {twin.vehicle.make} {twin.vehicle.model} · {twin.vehicle.year}
      </h3>
      <p className="caption">
        {t(
          'Gồm nhãn độ tin cậy và nguồn cho từng bản ghi.',
          'Includes source and confidence for each record.',
        )}
      </p>
      {(['json', 'csv'] as const).map((f) => (
        <button className="download" type="button" key={f} onClick={() => exportTwin(twin, f)}>
          {f === 'csv' ? <FileSpreadsheet size={22} /> : <FileCode size={22} />}
          <span>
            {twin.vehicle.id}.{f}
            <small>
              {f === 'csv'
                ? t('Bảng bản ghi · UTF-8', 'Record table · UTF-8')
                : t('Mô hình đầy đủ và kết quả tính', 'Full twin and computed metrics')}
            </small>
          </span>
          <Download size={17} />
        </button>
      ))}
    </Dialog>
  )
}

interface Decode {
  Make?: string
  Model?: string
  ModelYear?: string
  BodyClass?: string
  Series?: string
  TransmissionStyle?: string
  ErrorText?: string
  ErrorCode?: string
}
export function Vin({ cars, load, lang, close }: Omit<Pick, 'current'>) {
  const t = words(lang)
  const [result, setResult] = useState<Decode>()
  const [phase, setPhase] = useState<'idle' | 'invalid' | 'loading' | 'offline' | 'ready'>('idle')
  const request = useRef<AbortController | null>(null)
  useEffect(() => () => request.current?.abort(), [])
  async function decode(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const masked = maskedVin(String(new FormData(form).get('vin') ?? ''))
    setResult(undefined)
    if (!masked) {
      setPhase('invalid')
      return
    }
    form.reset()
    request.current?.abort()
    const active = new AbortController()
    request.current = active
    const timer = window.setTimeout(() => active.abort(), 12000)
    setPhase('loading')
    try {
      const response = await fetch(
        `https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValues/${masked}?format=json`,
        { signal: active.signal, credentials: 'omit', cache: 'no-store', referrerPolicy: 'no-referrer' },
      )
      if (!response.ok) throw new Error('vPIC unavailable')
      const data = (await response.json()) as { Results: Decode[] }
      if (!data.Results?.[0]) throw new Error('Empty vPIC response')
      if (request.current === active) {
        setResult(data.Results[0])
        setPhase('ready')
      }
    } catch {
      if (request.current === active) setPhase('offline')
    } finally {
      window.clearTimeout(timer)
    }
  }
  const related = result
    ? cars.filter(
        (v) =>
          norm(v.make) === norm(result.Make ?? '') &&
          norm(v.model) === norm(result.Model ?? '') &&
          String(v.year) === result.ModelYear,
      )
    : []
  return (
    <Dialog lang={lang} title={t('Giải mã VIN', 'Decode VIN')} close={close}>
      <div className="privacy">
        <LockKeyhole size={19} />
        <p>
          {t(
            'Khi bạn bấm giải mã, trình duyệt chỉ gửi ký tự 1–8 và 10–11 tới NHTSA vPIC. Số sê-ri và số kiểm tra được bỏ đi. Ứng dụng không lưu VIN.',
            'When you click decode, the browser sends only characters 1–8 and 10–11 to NHTSA vPIC. The serial and check digit are removed. The app does not store your VIN.',
          )}
        </p>
      </div>
      <form className="vin-form" onSubmit={decode} autoComplete="off">
        <input
          type="text"
          name="vin"
          aria-label="VIN"
          autoCapitalize="characters"
          placeholder={t('VIN gồm 17 ký tự', '17-character VIN')}
          required
          maxLength={17}
          spellCheck={false}
          disabled={phase === 'loading'}
        />
        <button type="submit" className="primary" disabled={phase === 'loading'}>
          {phase === 'loading' ? t('Đang tìm…', 'Decoding…') : t('Giải mã', 'Decode')}
        </button>
      </form>
      <div aria-live="polite">
        {phase === 'invalid' && (
          <p className="error">
            {t(
              'Cần 17 chữ số hoặc chữ cái Latin, trừ I, O, Q.',
              'Use 17 letters or digits, excluding I, O, Q.',
            )}
          </p>
        )}
        {phase === 'offline' && (
          <p className="error">
            {t(
              'Không kết nối được vPIC. Hãy kiểm tra mạng rồi thử lại.',
              'Could not reach vPIC. Check the network and retry.',
            )}
          </p>
        )}
        {result && (
          <>
            <h3>{t('Kết quả VIN rút gọn', 'Partial VIN result')}</h3>
            <DetailRows
              rows={[
                [t('Hãng', 'Make'), result.Make || '—'],
                [t('Mẫu', 'Model'), result.Model || '—'],
                [t('Đời xe', 'Year'), result.ModelYear || '—'],
                [t('Thân xe', 'Body'), result.BodyClass || '—'],
                [t('Hộp số', 'Transmission'), result.TransmissionStyle || '—'],
              ]}
            />
            <p className="caption">{result.ErrorText}</p>
            {related.length > 0 && (
              <>
                <h3>{t('Cùng hãng, mẫu và năm', 'Same make, model and year')}</h3>
                {related.map((v) => (
                  <button
                    type="button"
                    key={v.id}
                    className="soft"
                    onClick={() => {
                      load(v.id)
                      close()
                    }}
                  >
                    {vehicleTitle(v)}
                  </button>
                ))}
              </>
            )}
          </>
        )}
      </div>
      <p className="caption">
        {t(
          'Dữ liệu vPIC chủ yếu cho thị trường Mỹ. VIN rút gọn có thể thiếu thông tin hoặc báo mã 6. Kết quả không xác nhận đúng phiên bản.',
          'vPIC primarily covers the US market. A partial VIN can return missing values or code 6. Results cannot confirm an exact trim.',
        )}
      </p>
      <a href="https://vpic.nhtsa.dot.gov/api/" target="_blank" rel="noreferrer">
        NHTSA vPIC <ExternalLink size={14} />
      </a>
    </Dialog>
  )
}
