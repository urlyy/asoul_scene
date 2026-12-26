// Pack evaluated Blender meshes and baked surface colors into self-contained GLBs.
import { readFile, writeFile } from 'node:fs/promises'
import { MeshoptEncoder as encoder, MeshoptSimplifier as simplifier } from 'meshoptimizer'
import { loadCatalog, selectScenes } from './catalog.mjs'

await Promise.all([encoder.ready, simplifier.ready])
const json = async path => JSON.parse(await readFile(path, 'utf8'))
const clamp = x => Math.max(0, Math.min(x, 1))
const asBuffer = a => Buffer.from(a.buffer, a.byteOffset, a.byteLength)
const pad = n => (4 - n % 4) % 4
const compress = 'EXT_meshopt_compression'
const instances = 'EXT_mesh_gpu_instancing'
const flat = 'KHR_materials_unlit'

function simplify(index, pos, copies) {
  const triangles = index.length / 3
  const budget = 4_000_000
  if (copies <= 1 || triangles * copies <= budget) return index
  // Retain at least half the source triangles and preserve open boundaries.
  const goal = Math.ceil(Math.max(triangles / 2, budget / copies)) * 3
  if (goal >= index.length) return index
  const [reduced] = simplifier.simplify(index, pos, 3, goal, .00032, ['LockBorder'])
  return reduced.length * 2 >= index.length ? reduced : index
}

// Diffuse Cycles sampling noise along mesh edges, without crossing the gaps
// between individual objects, UV islands or separate emission groups.
function filterRadiance(color, index, passes) {
  const values = Float32Array.from(color, x => Math.sqrt(x/65535))
  const sum = new Float32Array(values.length)
  const weight = new Float32Array(values.length/3)
  function edge(a,b) {
    const x = a*3, y = b*3
    const delta = (values[x]-values[y])**2 + (values[x+1]-values[y+1])**2 + (values[x+2]-values[y+2])**2
    const w = 1/(1+delta*12)
    weight[a] += w
    weight[b] += w
    for (let k=0; k<3; k++) {
      sum[x+k] += values[y+k]*w
      sum[y+k] += values[x+k]*w
    }
  }
  for (let pass=0; pass<passes; pass++) {
    sum.fill(0)
    weight.fill(0)
    for (let i=0; i<index.length; i+=3) {
      edge(index[i],index[i+1])
      edge(index[i+1],index[i+2])
      edge(index[i+2],index[i])
    }
    for (let v=0; v<weight.length; v++) {
      if (weight[v]>0) for (let k=3*v; k<3*v+3; k++) values[k]=.4*values[k]+.6*sum[k]/weight[v]
    }
  }
  for (let i=0; i<color.length; i++) color[i]=Math.min(65535,Math.round(values[i]**2*65535))
}

async function assemble(id, stem) {
  const folder = '.work/surfaces/' + id + '/'
  const scene = await json(folder + 'scene.json')
  if (!Number.isFinite(scene.far) || scene.far <= 0.02) throw new Error('场景 ' + stem + ' 的相机远裁剪面无效')
  const raw = await readFile(folder + 'geometry.bin')
  const data = ([offset, size], Type = Float32Array) =>
    new Type(raw.buffer, raw.byteOffset + offset, size / Type.BYTES_PER_ELEMENT)
  const gltf = {
    asset: { version:'2.0', generator:'Scene album' },
    scene:0, scenes:[{name:stem, nodes:[]}], nodes:[], meshes:[], materials:[],
    accessors:[], bufferViews:[], buffers:[], extensionsRequired:[compress],
    extensionsUsed:[compress,flat],
  }
  const chunks = []
  if (scene.relight) gltf.scenes[0].extras = { relight: scene.relight }
  let length = 0, fallback = 0, tris = 0
  function append(bytes) {
    const index = gltf.bufferViews.push({buffer:0,byteOffset:length,byteLength:bytes.length})-1
    chunks.push(bytes, Buffer.alloc(pad(bytes.length)))
    length += bytes.length + pad(bytes.length)
    return index
  }
  function accessor(array, width, extra = {}) {
    const count = array.length / width
    const mode = width === 1 ? 'TRIANGLES' : 'ATTRIBUTES'
    const stride = width * array.BYTES_PER_ELEMENT
    const source = asBuffer(array)
    const view = gltf.bufferViews[append(encoder.encodeGltfBuffer(source, count, stride, mode))]
    view.extensions = { [compress]: {...view, byteStride:stride, count, mode} }
    view.buffer = 1
    view.byteLength = source.length
    view.byteOffset = fallback
    fallback += source.length
    const type = width === 1 ? 'SCALAR' : 'VEC' + width
    const componentType = array instanceof Uint8Array ? 5121 : array instanceof Uint16Array ? 5123 : array instanceof Uint32Array ? 5125 : 5126
    return gltf.accessors.push({bufferView:gltf.bufferViews.length-1,count,type,componentType,...extra})-1
  }

  const textures = new Map(), materials = new Map()
  async function material(mesh) {
    const key = [mesh.material,!!mesh.colors,!!mesh.uv].join(':')
    if (materials.has(key)) return materials.get(key)
    const m = scene.materials[mesh.material]
    const rgb = mesh.colors ? [1,1,1] : m.color
    const pbr = {baseColorFactor:[...rgb.map(c=>clamp(c * m.strength)),clamp(m.alpha)]}
    if (mesh.uv && m.file) {
      if (!textures.has(m.file)) {
        gltf.images ??= []
        gltf.textures ??= []
        const mimeType = m.file.endsWith('.png') ? 'image/png' : 'image/jpeg'
        const bufferView = append(await readFile(folder + m.file))
        const source = gltf.images.push({bufferView,mimeType})-1
        textures.set(m.file, gltf.textures.push({source})-1)
      }
      pbr.baseColorTexture = {index:textures.get(m.file)}
    }
    const alphaMode = m.cutout ? 'MASK' : (m.alpha < .99 || m.contact || m.transmittance) ? 'BLEND' : 'OPAQUE'
    const extras = {surface:!!m.surface, glow:m.glow ?? 1, shade:!m.unlit && !m.surface,wet:!!m.wet}
    if (stem === '2' && m.street) extras.street = m.street
    if (stem === '12' && m.name === '12 · 海面') extras.lounge = 'sea'
    if (m.balloon) extras.balloon = m.balloon
    if (m.van) extras.van = m.van
    if (m.relight) extras.relight = m.relight
    if (m.transmittance) extras.transmittance = m.transmittance
    if (m.floorGlobe) extras.floorGlobe = m.floorGlobe
    if (stem === '14' && m.volcano) extras.volcano = m.volcano
    const index = gltf.materials.push({pbrMetallicRoughness:pbr,alphaMode,
      extensions:{[flat]:{}},doubleSided:true,extras})-1
    materials.set(key,index)
    return index
  }

  for (const mesh of scene.meshes) {
    const positions = data(mesh.positions)
    const copies = mesh.instances ? mesh.instances[1]/40 : 1
    if (!Number.isInteger(copies) || copies < 1 ||
        (mesh.tints && (!mesh.instances || mesh.tints[1] !== copies * 12))) {
      throw new Error('场景 ' + stem + ' 实例变换或颜色数量不匹配')
    }
    const index = simplify(data(mesh.indices, Uint32Array), positions, copies)
    const smoothing = { '6':4, '13':3, '17':4, '19':3, '20':3 }[stem]
    const m = scene.materials[mesh.material]
    if (smoothing && m.surface && m.glow===1 && mesh.colors) {
      filterRadiance(data(mesh.colors,Uint16Array), index, smoothing)
    }
    const [remap, n] = encoder.reorderMesh(index, true, true)
    if (!n) continue
    tris += index.length / 3 * copies
    const points = new Float32Array(3*n)
    const sourceNormals = mesh.normals && data(mesh.normals)
    const normals = sourceNormals && new Float32Array(3*n)
    const ColorArray = scene.materials[mesh.material].surface ? Uint16Array : Uint8Array
    const colors = mesh.colors && new ColorArray(4*n)
    const uv = mesh.uv && new Float32Array(2*n)
    const uvs = mesh.uv && data(mesh.uv)
    const rgb = mesh.colors && data(mesh.colors,ColorArray)
    const min = [Infinity,Infinity,Infinity], max = [-Infinity,-Infinity,-Infinity]
    for (let v=0; v<remap.length; v++) {
      const dst = remap[v]
      if (dst>=n) continue
      for (let j=0;j<3;j++) {
        const value = normals ? positions[v*3+j] : Math.fround(Math.round(positions[v*3+j]*20000)/20000)
        if (normals) normals[dst*3+j] = sourceNormals[v*3+j]
        points[dst*3+j] = value
        min[j] = Math.min(min[j],value)
        max[j] = Math.max(max[j],value)
        if (rgb) colors[dst*4+j]=rgb[v*3+j]
      }
      if (rgb) colors[dst*4+3]=ColorArray===Uint16Array?65535:255
      if (uvs) for (let j=0;j<2;j++) uv[dst*2+j]=Math.round(uvs[v*2+j]*65536)/65536
    }
    const attributes = { POSITION:accessor(points,3,{min,max}) }
    if (normals) attributes.NORMAL = accessor(normals,3)
    if (colors) attributes.COLOR_0 = accessor(colors,4,{normalized:true})
    if (uv) attributes.TEXCOORD_0 = accessor(uv,2)
    const primitive = { attributes,indices:accessor(index,1),material:await material(mesh) }
    const meshId = gltf.meshes.push({primitives:[primitive]})-1
    if (!mesh.instances) {
      gltf.scenes[0].nodes.push(gltf.nodes.push({mesh:meshId})-1)
      continue
    }
    if (!gltf.extensionsUsed.includes(instances)) {
      gltf.extensionsUsed.push(instances)
      gltf.extensionsRequired.push(instances)
    }
    // A parent with non-uniform scale owns a batch of local transforms.
    // Only the instance channels are split. Every batch shares the mesh.
    const trx = data(mesh.instances)
    let first = 0
    for (const {count, matrix} of mesh.instanceBatches ?? [{count:copies}]) {
      if (!Number.isInteger(count) || count < 1 || first+count > copies) throw new Error('场景 ' + stem + ' 实例分组越界')
      const channels = {}
      for (const [name,width,offset] of [['TRANSLATION',3,0],['ROTATION',4,3],['SCALE',3,7]]) {
        const array = new Float32Array(width*count)
        for (let i=0;i<count;i++) {
          const start = 10*(first+i)+offset
          array.set(trx.subarray(start,start+width),width*i)
        }
        channels[name]=accessor(array,width)
      }
      // GLTFLoader maps this custom VEC3 attribute to InstancedMesh.instanceColor.
      if (mesh.tints) channels._COLOR_0 = accessor(data(mesh.tints).subarray(3*first,3*(first+count)),3)
      const node = {mesh:meshId, extensions:{[instances]:{attributes:channels}}}
      if (matrix) node.matrix = matrix
      gltf.scenes[0].nodes.push(gltf.nodes.push(node)-1)
      first += count
    }
    if (first !== copies) throw new Error('场景 ' + stem + ' 实例分组计数不符')
  }
  if (scene.sky) {
    const bufferView = append(await readFile(folder + scene.sky))
    gltf.images ??= []
    gltf.scenes[0].extras ??= {}
    gltf.scenes[0].extras.sky = gltf.images.push({bufferView, mimeType:'image/jpeg'}) - 1
  }
  gltf.buffers = [{byteLength:length},{byteLength:fallback,extensions:{[compress]:{fallback:true}}}]
  const body = Buffer.from(JSON.stringify(gltf))
  const size = body.length+pad(body.length)
  const header = Buffer.alloc(20)
  header.write('glTF')
  header.writeUInt32LE(2,4)
  header.writeUInt32LE(28+size+length,8)
  header.writeUInt32LE(size,12)
  header.write('JSON',16)
  const binary = Buffer.alloc(8)
  binary.writeUInt32LE(length)
  binary.write('BIN',4)
  const glb = Buffer.concat([header,body,Buffer.alloc(pad(body.length),32),binary,...chunks])
  const {position,quaternion,fov,shift} = scene.camera
  await writeFile('models/'+stem+'.glb',glb)
  await writeFile('models/'+stem+'.json',JSON.stringify({camera:{position,quaternion,fov,shift}},null,2)+'\n')
  console.log('场景', stem, 'triangles', tris, 'GLB', (glb.length/1048576).toFixed(2), 'MiB')
  return scene.far
}

const catalog = await loadCatalog()
const before = JSON.stringify(catalog)
for (const scene of selectScenes(catalog, process.argv.slice(2), { surfaceOnly: true })) {
  const far = await assemble(scene.id, scene.code)
  Object.assign(scene, { near: far > 2000 ? .04 : .02, far, lighting: 'surface' })
}
// Parallel jobs only write their own GLB and camera. Run once without
// SCENE_JOB on the same selections to synchronize the shared catalog.
if (!process.env.SCENE_JOB && JSON.stringify(catalog) !== before) {
  await writeFile('models/scenes.json', JSON.stringify(catalog, null, 2) + '\n')
}
