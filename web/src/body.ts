import * as THREE from 'three'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
import type { Inventory, Mechanical, Vec } from './model'

export type Paint = 'shell' | 'glass' | 'gasket' | 'tyre' | 'alloy' | 'steel' | 'light' | 'tail' | 'accent'
export type Panel = (
  id: string,
  geometry: THREE.BufferGeometry,
  paint: Paint,
  position?: Vec,
  rotation?: Vec,
) => void

// An illustrative skin for the two original designs. Precise BOM envelopes are
// available separately. Surface details pick their parent part, never new IDs.
function skinGeometry(rows: Vec[][]) {
  const vertices: number[] = [],
    indices: number[] = []
  const stride = rows[0].length
  for (const [r, row] of rows.entries())
    for (const [c, position] of row.entries()) {
      vertices.push(...position)
      if (r && c) {
        const p = r * stride + c
        indices.push(p - stride - 1, p - stride, p, p - stride - 1, p, p - 1)
      }
    }
  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3))
  geo.setIndex(indices)
  geo.computeVertexNormals()
  return geo
}

function curve(points: Vec[], radius: number, smooth = false) {
  const route = new THREE.CatmullRomCurve3(
    points.map((p) => new THREE.Vector3(...p)),
    false,
    'catmullrom',
    smooth ? 0.5 : 0,
  )
  return new THREE.TubeGeometry(route, points.length * 4, radius, 6, false)
}

type Section = [number, number, number, number]
function bonnet(shape: Section[]) {
  return skinGeometry(
    shape.map(([x, z, w, camber]) =>
      [-1, -0.94, -0.79, -0.66, -0.61, -0.48, 0, 0.48, 0.61, 0.66, 0.79, 0.94, 1].map((u) => [
        x + (x > 2 ? -0.085 * u * u : 0),
        w * u,
        z - (u * u + 0.045 * Math.cos(u * 10)) * camber,
      ]),
    ),
  )
}

function wheel(item: Mechanical, put: Panel) {
  if (!item.size_m) return
  const [diameter, width] = item.size_m
  const [x, y, z] = item.xyz_m,
    dir = Math.sign(y),
    radius = diameter / 2
  const tyre = item.id.startsWith('m_tyre_')
  const profile = tyre
    ? [
        [0.66, 0.42],
        [0.69, 0.48],
        [0.75, 0.5],
        [0.91, 0.49],
        [0.96, 0.47],
        [0.99, 0.41],
        [1, 0.34],
        [1, 0.245],
        [0.97, 0.225],
        [1, 0.205],
        [1, 0.02],
        [0.97, 0],
        [1, -0.02],
        [1, -0.205],
        [0.97, -0.225],
        [1, -0.245],
        [1, -0.34],
        [0.99, -0.41],
        [0.96, -0.47],
        [0.91, -0.49],
        [0.75, -0.5],
        [0.69, -0.48],
        [0.66, -0.42],
        [0.66, 0.42],
      ]
    : [
        [0.87, 0.4],
        [0.89, 0.48],
        [0.91, 0.51],
        [0.99, 0.48],
        [1, 0.4],
        [1, -0.42],
        [0.96, -0.5],
        [0.9, -0.48],
        [0.9, -0.43],
        [0.9, 0.4],
      ]
  put(
    item.id,
    new THREE.LatheGeometry(
      profile.map(([r, w]) => new THREE.Vector2(radius * r, width * w)),
      48,
    ),
    tyre ? 'tyre' : 'alloy',
    item.xyz_m,
  )
  if (tyre) {
    for (const r of [0.737, 0.958])
      put(
        item.id,
        new THREE.TorusGeometry(radius * r, 0.002, 4, 48),
        'gasket',
        [x, y + dir * width * 0.49, z],
        [Math.PI / 2, 0, 0],
      )
    return
  }
  const hub = y + dir * (width / 2 - 0.006)
  put(item.id, new THREE.CylinderGeometry(radius * 0.29, radius * 0.29, width * 0.12, 32), 'steel', [
    x,
    hub - dir * 0.006,
    z,
  ])
  for (let i = 0; i < 5; i++) {
    const a = i * Math.PI * 0.4 + 0.24
    for (const hand of [-1, 1]) {
      const half = radius * 0.55,
        offset = hand * radius * 0.105
      put(
        item.id,
        new RoundedBoxGeometry(radius * 0.102, 0.025, radius * 0.78, 1, 0.006),
        'alloy',
        [x + Math.sin(a) * half + Math.cos(a) * offset, hub, z + Math.cos(a) * half - Math.sin(a) * offset],
        [0, a + hand * 0.158, 0],
      )
    }
  }
}

export function buildBody(index: Inventory, emit: Panel) {
  const { vehicle, mechanical } = index.twin
  const suv = vehicle.body === 'SUV'
  const xScale = (vehicle.wheelbase_m || 2.7) / 2.7
  const yScale = (vehicle.width_m || 1.8) / 1.8
  const zScale = (vehicle.height_m || 1.46) / 1.46
  // Match the vehicle envelope, keeping measured wheel centres and diameters.
  const put: Panel = (id, geo, paint, pos = [0, 0, 0], rot = [0, 0, 0]) => {
    geo.applyMatrix4(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(...rot)))
    geo.translate(...pos).scale(xScale, yScale, zScale)
    emit(id, geo, paint)
  }
  const sample = (id: string) => index.byID.has(id)
  for (const item of mechanical)
    if (item.kind === 'Part') {
      if (/^m_(tyre|rim)_[fr][lr]$/.test(item.id)) wheel(item, emit)
      else if (/^m_(rotor|cap)_[fr][lr]$/.test(item.id) && item.size_m) {
        const [d, w] = item.size_m
        emit(
          item.id,
          new THREE.CylinderGeometry(d / 2, d / 2, w, 36),
          item.id.startsWith('m_cap') ? 'accent' : 'steel',
          item.xyz_m,
        )
      }
    }
  const roofEnd = suv ? -1.675 : -0.936
  put(
    'm_roof',
    bonnet([
      [roofEnd - 0.02, 1.389, 0.677, 0.036],
      [roofEnd + 0.06, 1.418, 0.689, 0.043],
      [-0.61, 1.45, 0.699, 0.058],
      [-0.21, 1.455, 0.699, 0.057],
      [0.24, 1.425, 0.687, 0.043],
      [0.447, 1.365, 0.679, 0.032],
    ]),
    'shell',
  )
  put(
    'm_windscreen',
    bonnet([
      [0.45, 1.363, 0.682, 0.031],
      [0.581, 1.298, 0.715, 0.03],
      [0.871, 1.063, 0.77, 0.034],
      [1.012, 0.945, 0.8, 0.025],
    ]),
    'glass',
  )
  const rear = suv ? -2.06 : -1.545
  put(
    'm_backlight',
    bonnet([
      [rear, 0.947, 0.794, 0.026],
      [rear + 0.14, 1.052, 0.781, 0.031],
      [roofEnd - 0.15, 1.315, 0.701, 0.032],
      [roofEnd - 0.024, 1.386, 0.675, 0.036],
    ]),
    'glass',
  )
  put(
    'm_hood',
    bonnet([
      [1.018, 0.943, 0.788, 0.024],
      [1.18, 0.947, 0.803, 0.037],
      [1.61, 0.903, 0.823, 0.042],
      [1.935, 0.85, 0.811, 0.046],
      [2.141, 0.79, 0.74, 0.037],
      [2.191, 0.759, 0.62, 0.026],
    ]),
    'shell',
  )
  const tail = sample('m_deck') ? 'm_deck' : sample('m_tailgate') ? 'm_tailgate' : 'm_bumper_r'
  put(
    tail,
    bonnet([
      [-2.237, 0.808, 0.765, 0.023],
      [-2.175, 0.898, 0.805, 0.04],
      [-2.096, 0.927, 0.84, 0.04],
      [rear - 0.003, 0.95, 0.794, 0.026],
    ]),
    'shell',
  )
  for (const s of [-1, 1]) {
    const l = s === 1 ? 'l' : 'r'
    const point = (x: number, y: number, z: number): Vec => [x, y * s, z]
    const doorLeft = -0.994
    const wind: Vec[] = [
      point(0.433, 0.683, 1.337),
      point(0.571, 0.714, 1.274),
      point(0.879, 0.773, 1.033),
      point(1.019, 0.815, 0.911),
    ]
    put(`m_pillar_a_${l}`, curve(wind, 0.027, true), 'shell')
    const back: Vec[] = [
      point(roofEnd - 0.015, 0.68, 1.355),
      point(roofEnd - 0.131, 0.708, 1.31),
      point(rear + 0.083, 0.796, 1.002),
      point(rear, 0.811, 0.919),
    ]
    put(`m_pillar_c_${l}`, curve(back, 0.039, true), 'shell')
    const windowShape = (
      x0: number,
      x1: number,
      top0: number,
      top1: number,
      z0: number,
      z1: number,
      owner: string,
    ) => {
      const corners = [
        point(x0, 0.819, 0.913),
        point(x1, 0.819, 0.913),
        point(top1, Math.LN2, z1),
        point(top0, Math.LN2, z0),
      ]
      put(
        owner,
        skinGeometry([
          [corners[0], corners[1]],
          [corners[3], corners[2]],
        ]),
        'glass',
      )
      put(owner, curve([...corners, corners[0]], 0.012), 'gasket')
    }
    windowShape(-0.023, 0.953, -0.06, 0.395, 1.386, 1.33, `m_glass_f${l}`)
    windowShape(doorLeft, -0.079, -0.803, -0.108, 1.36, 1.386, `m_glass_r${l}`)
    if (suv) windowShape(-1.94, -0.99, -1.643, -0.814, 1.33, 1.365, `m_glass_r${l}`)
    else
      put(
        `m_pillar_c_${l}`,
        skinGeometry([
          [point(-1.56, 0.817, 0.908), point(doorLeft, 0.827, 0.91)],
          [point(-0.992, 0.692, 1.338), point(-0.803, 0.694, 1.367)],
        ]),
        'shell',
      )
    put(`m_pillar_b_${l}`, curve([point(-0.049, 0.822, 0.909), point(-0.081, 0.69, 1.395)], 0.038), 'gasket')
    put(
      `m_rail_${l}`,
      curve(
        [
          point(rear, 0.804, 0.923),
          point(roofEnd - 0.058, 0.69, 1.339),
          point(-0.69, 0.69, 1.397),
          point(-0.12, 0.695, 1.399),
          point(0.386, 0.683, 1.351),
          point(1.008, 0.799, 0.913),
        ],
        0.015,
        true,
      ),
      'alloy',
    )
    put(`m_sill_${l}`, new RoundedBoxGeometry(2, 0.083, 0.106, 2, 0.018), 'steel', point(0, 0.808, 0.221))
    put(`m_sill_${l}`, new RoundedBoxGeometry(1.974, 0.026, 0.019, 1, 0.005), 'alloy', point(0, 0.859, 0.217))
    for (const end of [-1, 1]) {
      const front = end > 0,
        key = (front ? 'f' : 'r') + l
      const start = front ? -0.046 : doorLeft,
        stop = front ? 0.964 : -0.056
      const cross = (x: number) => [
        point(x, 0.847, 0.253),
        point(x, 0.858, 0.313),
        point(x, 0.868, 0.351),
        point(x, 0.858, 0.44),
        point(x, 0.882, 0.751),
        point(x, 0.887, 0.813),
        point(x, 0.878, 0.851),
        point(x, 0.82, 0.909),
      ]
      put(`m_door_${key}`, skinGeometry([cross(start), cross(stop)]), 'shell')
      put(`m_seal_${key}`, curve([point(start, 0.82, 0.911), point(stop, 0.82, 0.911)], 0.008), 'alloy')
      put(
        `m_catch_${key}`,
        new RoundedBoxGeometry(0.157, 0.021, 0.031, 2, 0.01),
        'steel',
        point(start + 0.166, 0.887, 0.8),
      )
      put(
        `m_catch_${key}`,
        new RoundedBoxGeometry(0.111, 0.024, 0.012, 2, 0.006),
        'alloy',
        point(start + 0.177, 0.896, 0.803),
      )
      const arch: Vec[] = [],
        fender: Vec[][] = []
      for (let i = 0; i <= 32; i++) {
        const angle = (i / 32) * Math.PI * 1.108 - 0.054 * Math.PI
        const x = 1.35 - 0.372 * Math.cos(angle),
          z = 0.32 + 0.369 * Math.sin(angle)
        const crown = front ? 0.908 - (x - 0.974) * 0.087 : 0.91 - (x - 0.974) * 0.008
        arch.push(point(x * end, 0.895, z))
        fender.push([
          point(x * end, 0.893, z),
          point(x * end, 0.895, z + 0.052),
          point(x * end, 0.88, crown - 0.072),
          point(x * end, 0.859, crown - 0.032),
          point(x * end, 0.837, crown - 0.009),
          point(x * end, 0.775, crown),
        ])
      }
      put(`m_fender_${key}`, skinGeometry(fender), 'shell')
      put(`m_fender_${key}`, curve(arch, 0.012), 'steel')
      const cornerShape = (x: number, y: number, z: number) => [
        point(end * x, y - 0.05, 0.244),
        point(end * x, y, 0.321),
        point(end * x, y, 0.658),
        point(end * x, y - 0.009, z - 0.051),
        point(end * x, y - 0.06, z),
        point(end * x, 0.689, z),
      ]
      put(
        `m_corner_${key}`,
        skinGeometry([
          cornerShape(1.716, 0.891, front ? 0.842 : 0.91),
          cornerShape(1.901, 0.886, front ? 0.804 : 0.904),
          cornerShape(2.088, 0.858, front ? 0.772 : 0.859),
          cornerShape(2.204, 0.78, front ? 0.725 : 0.823),
        ]),
        'shell',
      )
      const lamp = front
        ? [
            point(2.247, 0.382, 0.65),
            point(2.226, 0.681, 0.659),
            point(2.162, 0.824, 0.695),
            point(1.967, 0.871, 0.734),
          ]
        : [
            point(-2.256, 0.329, 0.706),
            point(-2.242, 0.708, 0.711),
            point(-2.169, 0.829, 0.722),
            point(-1.946, 0.886, 0.754),
          ]
      put(`m_lamp_${key}`, curve(lamp, 0.061, true), 'glass')
      put(
        `m_lamp_${key}`,
        curve(
          lamp.map(([x, y, z]) => [x + 0.049 * end, y + 0.038 * s, z + 0.035]),
          0.015,
          true,
        ),
        front ? 'light' : 'tail',
      )
      put(
        `m_lamp_${key}`,
        curve(
          lamp.slice(0, 3).map(([x, y, z]) => [x + 0.054 * end, y + 0.035 * s, z - 0.019]),
          0.009,
          true,
        ),
        front ? 'light' : 'tail',
      )
    }
    put(
      `m_mirror_${l}`,
      curve([point(Math.SQRT1_2, 0.812, 0.935), point(0.694, 0.948, 0.998)], 0.024),
      'gasket',
    )
    put(
      `m_mirror_${l}`,
      new RoundedBoxGeometry(0.146, 0.186, 0.082, 3, 0.038),
      'shell',
      point(0.677, 0.949, 1.01),
    )
    put(
      `m_mirror_${l}`,
      new RoundedBoxGeometry(0.029, 0.158, 0.067, 2, 0.014),
      'glass',
      point(0.613, 0.948, 1.009),
    )
  }
  for (const end of [-1, 1]) {
    const id = end > 0 ? 'm_bumper_f' : 'm_bumper_r'
    const face = (u: number) => {
      const x = end * (2.277 - 0.079 * u * u)
      return [
        [x - 0.032 * end, 0.753 * u, 0.203],
        [x, 0.797 * u, 0.26],
        [x, 0.811 * u, 0.349],
        [x - 0.016 * end, 0.788 * u, 0.523],
        [x - 0.027 * end, 0.776 * u, 0.661],
        [x - 0.043 * end, 0.772 * u, end > 0 ? 0.739 : 0.823],
        [x - 0.124 * end, 0.735 * u, end > 0 ? 0.767 : 0.889],
      ] as Vec[]
    }
    put(id, skinGeometry([-0.999, -0.91, -0.7, -0.3, 0, 0.3, 0.7, 0.91, 0.999].map(face)), 'shell')
    put(id, new RoundedBoxGeometry(0.055, 1.601, 0.061, 2, 0.017), 'gasket', [2.244 * end, 0, 0.217])
    put(id, new RoundedBoxGeometry(0.043, 1.152, 0.137, 2, 0.02), 'gasket', [2.275 * end, 0, 0.351])
    for (const s of [-1, 1])
      put(id, new RoundedBoxGeometry(0.072, 0.176, 0.201, 2, 0.029), 'steel', [2.227 * end, s * 0.682, 0.405])
  }
  const grille = sample('m_grille') ? 'm_grille' : 'm_bumper_f'
  put(grille, new RoundedBoxGeometry(0.076, 0.889, 0.163, 2, 0.05), 'gasket', [2.248, 0, 0.635])
  for (const z of [0.58, 0.61, 0.64, 0.67, 0.7])
    put(grille, new THREE.BoxGeometry(0.009, 0.808, 0.009), 'steel', [2.288, 0, z])
  put(grille, new THREE.BoxGeometry(0.022, 0.079, 0.08), 'accent', [2.296, 0, 0.639], [Math.PI / 4, 0, 0])
  put('m_bumper_f', new RoundedBoxGeometry(0.036, 0.359, 0.093, 2, 0.013), 'steel', [2.309, 0, 0.424])
}
