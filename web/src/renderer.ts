import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { buildBody, type Paint } from './body'
import type { Inventory, Vec } from './model'

export type ViewMode = 'skin' | 'blocks' | 'xray'
export type CameraPreset = 'home' | 'side' | 'front' | 'top'
export interface SceneState {
  mode: ViewMode
  exploded: number
  selected?: string
  isolated: boolean
}

function floor(scene: T.Scene) {
  const grid = new T.GridHelper(30, 60, 0x356372, 0x325268)
  grid.rotation.x = Math.PI / 2
  grid.material.transparent = true
  grid.material.opacity = 0.3
  const canvas = document.createElement('canvas')
  canvas.width = 512
  canvas.height = 256
  const ctx = canvas.getContext('2d')
  if (ctx) {
    ctx.filter = 'blur(16px)'
    ctx.fillStyle = 'rgba(0,5,12,.97)'
    ctx.fillRect(54, 54, 404, 148)
    ctx.filter = 'blur(10px)'
    ctx.fillStyle = 'rgba(0,0,0,.92)'
    for (const x of [137, 375])
      for (const y of [59, 197]) {
        ctx.beginPath()
        ctx.ellipse(x, y, 39, 21, 0, 0, Math.PI * 2)
        ctx.fill()
      }
  }
  const texture = new T.CanvasTexture(canvas)
  const shadow = new T.Mesh(
    new T.PlaneGeometry(5.9, 2.94),
    new T.MeshBasicMaterial({ transparent: true, map: texture, depthWrite: false }),
  )
  shadow.position.z = 0.002
  scene.add(grid, shadow)
  return () => {
    grid.dispose()
    shadow.material.dispose()
    shadow.geometry.dispose()
    texture.dispose()
  }
}

function finish(color: number, metalness = 0.25, roughness = 0.45, emissive = 0x000000) {
  return new T.MeshStandardMaterial({ color, metalness, roughness, emissive, side: T.DoubleSide })
}

function paintShop() {
  const base: Record<Paint, T.MeshStandardMaterial> = {
    shell: finish(0xa3b7cc, 0.65, 0.23),
    glass: finish(0x142532, 0.57, 0.18),
    gasket: finish(0x0d141a, 0.27, 0.5),
    tyre: finish(0x151d27, 0.05, 0.84),
    alloy: finish(0xbed8eb, 0.76, 0.26),
    steel: finish(0x445665, 0.68, 0.31),
    light: finish(0xe2f8ff, 0.1, 0.18, 0xbcf6ff),
    tail: finish(0xf32225, 0.1, 0.23, 0xf42118),
    accent: finish(0x41d6be, 0.56, 0.3, 0x04685b),
  }
  const highlight = finish(0x42ffe0, 0.35, 0.3, 0x0c685e)
  const ghost = new T.MeshBasicMaterial({
    color: 0x78b6d5,
    transparent: true,
    opacity: 0.12,
    depthWrite: false,
  })
  const palette = [
    0x586d86, 0x6e95b7, 0x4dcac7, 0x759ccb, 0xef9260, 0xa7b3cf, 0x4ec3b9, 0xe8ae66, 0x7b92b8, 0x72c1d0,
    0xe88c5f,
  ]
  const systems = palette.map((color) => finish(color))
  return {
    base,
    highlight,
    ghost,
    systems,
    dispose() {
      for (const mat of [...Object.values(base), highlight, ghost, ...systems]) mat.dispose()
    },
  }
}

export function createRenderer(
  host: HTMLDivElement,
  inventory: Inventory,
  select: (id: string) => void,
  hover: (id: string, x: number, y: number) => void,
) {
  const canvas = document.createElement('canvas')
  const gl = canvas.getContext('webgl2', { antialias: true, alpha: true })
  if (!gl) return null
  const renderer = new T.WebGLRenderer({ canvas, context: gl, antialias: true, alpha: true })
  renderer.toneMapping = T.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.04
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.8))
  host.append(canvas)
  const scene = new T.Scene()
  const env = new RoomEnvironment()
  const pmrem = new T.PMREMGenerator(renderer)
  const studio = pmrem.fromScene(env, 0.035, 0.1, 100, { size: 128 })
  pmrem.dispose()
  env.dispose()
  scene.environment = studio.texture
  scene.environmentIntensity = 0.93
  const day = new T.HemisphereLight(0xe2f7ff, 0x31435c, 1.15)
  day.position.set(0, 0, 1)
  scene.add(day)
  for (const [x, y, z, power, color] of [
    [2, 4, 7, 1.4, 0xf4ffff],
    [-2, -5, 4, 2.4, 0x89caff],
    [5, -4, 2, 0.9, 0x83fbe4],
  ]) {
    const lamp = new T.DirectionalLight(color, power)
    lamp.position.set(x, y, z)
    scene.add(lamp)
  }
  const camera = new T.OrthographicCamera(-3, 3, 3, -3, 0.02, 65)
  camera.up.set(0, 0, 1)
  const clearFloor = floor(scene)
  const controls = new OrbitControls(camera, canvas)
  controls.enableDamping = false
  controls.maxPolarAngle = Math.PI * 0.554
  controls.minZoom = 0.45
  controls.maxZoom = 90
  controls.enablePan = true
  controls.screenSpacePanning = true
  const stock = paintShop()
  const outer = new Set<string>()
  type RenderPart = {
    mesh: T.Mesh
    base: T.Material
    id: string
    shell: boolean
    fixture: boolean
    position: T.Vector3
    offset: T.Vector3
  }
  const parts: RenderPart[] = []
  const geos = new Set<T.BufferGeometry>()
  const box = new T.BoxGeometry(1, 1, 1)
  const bolt = new T.CylinderGeometry(0.5, 0.5, 1, 6)
  const node = inventory.twin.mechanical
  const systems = node.filter((item) => item.kind === 'System')
  const spatial = new Map(
    node.map((item) => {
      const path = inventory.ancestors(item.id)
      const parent = path.at(-2)
      const fixture = item.kind === 'Fastener'
      const system = systems.indexOf(path[0])
      const xyz = fixture && parent ? parent.xyz_m : item.xyz_m
      const offset = new T.Vector3(xyz[0] * 0.4, xyz[1] * 0.98, (xyz[2] - 0.3) * 0.75)
      if (fixture) {
        const normal = new T.Vector3(...item.xyz_m).sub(new T.Vector3(...xyz)).normalize()
        offset.addScaledVector(normal, 0.22)
      }
      return [item.id, { fixture, offset, system }]
    }),
  )
  const add = (
    id: string,
    geo: T.BufferGeometry,
    mat: T.Material,
    shell: boolean,
    pos: Vec = [0, 0, 0],
    rot: Vec = [0, 0, 0],
    scale: Vec = [1, 1, 1],
  ) => {
    geos.add(geo)
    const location = spatial.get(id)
    if (!location) return
    const mesh = new T.Mesh(geo, mat)
    mesh.rotation.set(...rot)
    mesh.position.set(...pos)
    mesh.scale.set(...scale)
    mesh.name = id
    if (shell) outer.add(id)
    parts.push({
      mesh,
      base: mat,
      id,
      shell,
      fixture: location.fixture,
      position: mesh.position.clone(),
      offset: location.offset,
    })
    scene.add(mesh)
  }
  buildBody(inventory, (id, geometry, key, position, rotation) =>
    add(id, geometry, stock.base[key], true, position, rotation),
  )
  for (const item of node) {
    if (!item.size_m) continue
    const info = spatial.get(item.id)
    if (!info) continue
    const [sx, sy, sz] = item.size_m
    if (info.fixture) {
      const z = sz !== sx,
        x = sx !== sy && sy === sz
      const rot: Vec = z ? [Math.PI / 2, 0, 0] : x ? [0, 0, Math.PI / 2] : [0, 0, 0]
      const scale: Vec = z ? [sx, sz, sy] : x ? [sy, sx, sz] : [sx, sy, sz]
      add(item.id, bolt, stock.base.alloy, false, item.xyz_m, rot, scale)
    } else {
      const mat = stock.systems[info.system % stock.systems.length]
      add(item.id, box, mat, false, item.xyz_m, [0, 0, 0], item.size_m)
    }
  }
  let selected = new Set<string>()
  let nextFrame = 0
  const render = () => {
    if (nextFrame) return
    nextFrame = requestAnimationFrame(() => {
      nextFrame = 0
      renderer.render(scene, camera)
    })
  }
  let exploded = 0
  const resize = () => {
    const { clientWidth: w, clientHeight: h } = host
    if (!w || !h) return
    renderer.setSize(w, h, false)
    const half = Math.max(1.64, (2.89 * h) / w) * (1 + exploded * 0.49)
    camera.left = (-half * w) / h
    camera.right = (half * w) / h
    camera.top = half
    camera.bottom = -half
    camera.updateProjectionMatrix()
    render()
  }
  const resizeWatch = new ResizeObserver(resize)
  resizeWatch.observe(host)
  function view(preset: CameraPreset) {
    const eye: Record<CameraPreset, Vec> = {
      home: [6.45, 8.8, 3.6],
      side: [0, 10, 0],
      front: [10, 0, 0],
      top: [0, 0.0001, 10],
    }
    controls.target.set(0, 0, 0.67)
    camera.position.copy(controls.target).add(new T.Vector3(...eye[preset]))
    camera.zoom = 1
    camera.updateProjectionMatrix()
    controls.update()
    render()
  }
  function zoom(multiplier: number) {
    camera.zoom = T.MathUtils.clamp(camera.zoom * multiplier, controls.minZoom, controls.maxZoom)
    camera.updateProjectionMatrix()
    controls.update()
    render()
  }
  function focus() {
    const bounds = new T.Box3()
    for (const part of parts) if (part.mesh.visible && selected.has(part.id)) bounds.expandByObject(part.mesh)
    if (bounds.isEmpty()) return
    const centre = bounds.getCenter(new T.Vector3())
    camera.position.sub(controls.target).add(centre)
    controls.target.copy(centre)
    camera.zoom = T.MathUtils.clamp(
      (Math.min(camera.top, camera.right) * 1.24) / bounds.getSize(new T.Vector3()).length(),
      0.8,
      60,
    )
    camera.updateProjectionMatrix()
    controls.update()
    render()
  }
  let targets: T.Mesh[] = []
  function update(state: SceneState) {
    if (exploded !== state.exploded) {
      exploded = state.exploded
      resize()
    }
    selected = state.selected
      ? new Set([state.selected, ...inventory.descendant(state.selected).map((r) => r.id)])
      : new Set()
    const highlight = selected.size > 0
    targets = []
    for (const part of parts) {
      const chosen = selected.has(part.id)
      const hidden = highlight && !chosen && state.isolated
      const accessible = part.shell || !outer.has(part.id)
      let show = state.mode === 'blocks' ? !part.shell : accessible
      if (state.mode === 'skin' && !highlight && !exploded)
        show = part.shell || part.id.startsWith('m_rim_') || part.id === 'm_gnss' || part.id === 'm_lidar'
      part.mesh.visible = show && !hidden
      if (!part.mesh.visible) continue
      part.mesh.position.copy(part.position).addScaledVector(part.offset, exploded)
      const ghost = !chosen && (highlight || (state.mode === 'xray' && part.shell))
      part.mesh.material = chosen ? stock.highlight : ghost ? stock.ghost : part.base
      if (!ghost) targets.push(part.mesh)
    }
    render()
  }
  const ray = new T.Raycaster()
  const hit = (event: PointerEvent) => {
    const rect = canvas.getBoundingClientRect()
    const pointer = new T.Vector2(
      ((event.clientX - rect.left) / rect.width) * 2 - 1,
      1 - ((event.clientY - rect.top) / rect.height) * 2,
    )
    ray.setFromCamera(pointer, camera)
    return ray.intersectObjects(targets, false)[0]?.object.name ?? ''
  }
  const down = new T.Vector2()
  function start(event: PointerEvent) {
    down.set(event.clientX, event.clientY)
    hover('', 0, 0)
  }
  function end(event: PointerEvent) {
    if (event.button !== 0 || down.distanceTo(new T.Vector2(event.clientX, event.clientY)) > 4) return
    select(hit(event))
  }
  function move(event: PointerEvent) {
    if (event.pointerType === 'touch' || event.buttons) return
    const id = hit(event)
    hover(id, event.offsetX, event.offsetY)
    canvas.style.cursor = id ? 'pointer' : 'grab'
  }
  function leave() {
    hover('', 0, 0)
  }
  canvas.addEventListener('pointerdown', start)
  canvas.addEventListener('pointerup', end)
  canvas.addEventListener('pointermove', move)
  canvas.addEventListener('pointerleave', leave)
  controls.addEventListener('change', render)
  view('home')
  resize()
  function dispose() {
    resizeWatch.disconnect()
    controls.dispose()
    cancelAnimationFrame(nextFrame)
    canvas.removeEventListener('pointerdown', start)
    canvas.removeEventListener('pointerup', end)
    canvas.removeEventListener('pointermove', move)
    canvas.removeEventListener('pointerleave', leave)
    for (const geo of geos) geo.dispose()
    stock.dispose()
    clearFloor()
    studio.dispose()
    renderer.dispose()
    renderer.forceContextLoss()
    canvas.remove()
  }
  return { update, focus, zoom, dispose, view }
}
