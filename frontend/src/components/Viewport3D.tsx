import { Component, useEffect, useMemo, useRef, useState, type ElementRef, type ReactNode } from 'react';
import { Canvas, useThree } from '@react-three/fiber';
import { GizmoHelper, GizmoViewport, Grid, Html, OrbitControls, OrthographicCamera, PerspectiveCamera } from '@react-three/drei';
import { Box, ChevronDown, Focus, Grid2X2, Layers, LoaderCircle, Maximize2, Minimize2, PanelLeftOpen, Ruler, ScanLine, Scissors, Sun } from 'lucide-react';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { toCreasedNormals } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const themes = {
  Studio: '#f3f3f1', White: '#fff', Warm: '#f3ede5',
};

const views = {
  Isometric: [1, 1.26, 1.25],
  Top: [0, 1, 0.0001],
  Front: [0, 0, 1],
  Right: [1, 0, 0],
} as const;
type View = keyof typeof views;

// Procedural softbox reflections, shared by every unpainted mechanical part.
function brushedMetal() {
  const size = 384;
  const pixels = new Uint8Array(size * size * 4);
  const band = (x: number, width: number) => Math.exp(-((x / width) ** 2));
  for (let i = 0; i < size * size; i++) {
    const x = (i % size + 0.5) * 2 / size - 1;
    const y = (Math.floor(i / size) + 0.5) * 2 / size - 1;
    const z = Math.sqrt(Math.max(0, 1 - x*x - y*y));
    const angle = Math.atan2(2 * x * z, 2 * z * z - 1);
    const light = 0.41 + 0.24 * y + 0.10 * z
      + 0.32 * band(y - 0.72 + x * 0.18, 0.30)
      + 0.35 * band(angle + 1.12, 0.49)
      + 0.33 * band(angle - 2.16, 0.56)
      - 0.21 * band(angle - 0.50, 0.47)
      + 0.18 * band(y + 0.58, 0.11) + 0.19 * (1 - z) ** 4;
    const tone = Math.min(250, Math.max(36, light * 255));
    pixels.set([tone * .98, tone, Math.min(255, tone * 1.025), 255], i * 4);
  }
  const texture = new THREE.DataTexture(pixels, size, size);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

const metal = brushedMetal();

class PreviewBoundary extends Component<{ children: ReactNode }, { unavailable: boolean }> {
  state = { unavailable: false };

  static getDerivedStateFromError() {
    return { unavailable: true };
  }

  render() {
    return this.state.unavailable
      ? <p className="viewport-render-error" role="status">3D rendering is unavailable on this device.</p>
      : this.props.children;
  }
}

interface Preview {
  source: string;
  scene: THREE.Group;
  bounds: THREE.Box3;
}

function disposeScene(scene: THREE.Group) {
  const geometries = new Set<THREE.BufferGeometry>();
  const materials = new Set<THREE.Material>();
  scene.traverse((child) => {
    if (child instanceof THREE.Mesh || child instanceof THREE.LineSegments) {
      geometries.add(child.geometry);
      if (child.userData.shaded instanceof THREE.Material) materials.add(child.userData.shaded);
      for (const material of Array.isArray(child.material) ? child.material : [child.material]) materials.add(material);
    }
  });
  geometries.forEach((geometry) => geometry.dispose());
  materials.forEach((material) => material.dispose());
}

function usePreview(source: string | undefined) {
  const [preview, setPreview] = useState<Preview>();
  const [failedSource, setFailedSource] = useState<string>();
  useEffect(() => {
    if (!source) return;
    const request = new AbortController();
    let scene: THREE.Group | undefined;

    const load = async () => {
      try {
        const response = await fetch(source, { signal: request.signal });
        if (!response.ok) throw new Error(`Preview request failed (${response.status})`);
        const gltf = await new GLTFLoader().parseAsync(await response.arrayBuffer(), '');
        scene = gltf.scene;
        if (request.signal.aborted) {
          disposeScene(scene);
          return;
        }
        // CadQuery exports Z-up. The viewer floor and orbit controls use Y-up.
        scene.rotation.x = -Math.PI / 2;
        const bounds = new THREE.Box3().setFromObject(scene);
        if (bounds.isEmpty()) throw new Error('The preview contains no mesh.');

        const meshes: THREE.Mesh[] = [];
        scene.traverse((child) => { if (child instanceof THREE.Mesh) meshes.push(child); });
        const original = new Set<THREE.Material>();
        meshes.forEach((mesh) => {
          (Array.isArray(mesh.material) ? mesh.material : [mesh.material]).forEach((material) => original.add(material));
          const part = (mesh.name || mesh.parent?.name || '').toLowerCase();
          const clear = part.includes('pmma') || part.includes('acrylic');
          if (!mesh.geometry.hasAttribute('normal')) {
            const originalGeometry = mesh.geometry;
            mesh.geometry = toCreasedNormals(originalGeometry, Math.PI / 5);
            if (originalGeometry !== mesh.geometry) originalGeometry.dispose();
          }
          mesh.material = new THREE.MeshMatcapMaterial({
            matcap: metal,
            color: clear ? '#dbeafe' : '#ffffff',
            vertexColors: !clear && (meshes.length > 1 || source === '/impeller.glb') && mesh.geometry.hasAttribute('color'),
            transparent: clear,
            opacity: clear ? 0.36 : 1,
            depthWrite: !clear,
          });
        });
        original.forEach((material) => material.dispose());
        setPreview({ source, scene, bounds });
      } catch {
        if (!request.signal.aborted) setFailedSource(source);
      }
    };

    void load();
    return () => {
      request.abort();
      if (scene) disposeScene(scene);
    };
  }, [source]);
  return { preview: preview?.source === source ? preview : undefined, failed: Boolean(source && failedSource === source) };
}

function Model({ preview, wireframe, edges, section }: {
  preview: Preview;
  wireframe: boolean;
  edges: boolean;
  section: number | null;
}) {
  const { gl, invalidate } = useThree();
  const clip = useMemo(() => new THREE.Plane(new THREE.Vector3(0, -1, 0)), []);
  const clipPlanes = useMemo(() => [clip], [clip]);
  const lineMaterial = useMemo(() => new THREE.MeshBasicMaterial({ color: '#454644', wireframe: true }), []);
  useEffect(() => () => lineMaterial.dispose(), [lineMaterial]);

  useEffect(() => {
    clip.constant = section ?? 0;
    const clipping = section !== null;
    gl.localClippingEnabled = clipping;
    const meshes: THREE.Mesh[] = [];
    preview.scene.traverse((child) => { if (child instanceof THREE.Mesh) meshes.push(child); });

    for (const mesh of meshes) {
      // usePreview assigns a single matcap material to each mesh.
      const shaded: THREE.Material = mesh.userData.shaded ??= mesh.material;
      const material = wireframe ? lineMaterial : shaded;
      material.clippingPlanes = clipping ? clipPlanes : null;
      mesh.material = material;
      let outline = mesh.children.find((child) => child.name === 'feature-edges');
      if (!outline && edges) {
        outline = new THREE.LineSegments(
          new THREE.EdgesGeometry(mesh.geometry, 28),
          new THREE.LineBasicMaterial({ color: '#212423', transparent: true, opacity: 0.62, clippingPlanes: clipPlanes })
        );
        outline.name = 'feature-edges';
        mesh.add(outline);
      }
      if (outline) outline.visible = edges && !wireframe;
    }
    invalidate();
    return () => {
      gl.localClippingEnabled = false;
      for (const mesh of meshes) mesh.material = mesh.userData.shaded;
    };
  }, [preview, wireframe, edges, section, clip, clipPlanes, gl, invalidate, lineMaterial]);

  return <primitive object={preview.scene} />;
}

function Scene({ preview, view, frame, ortho, grid, wireframe, edges, section, annotations, onEdit }: {
  preview?: Preview;
  view: View;
  frame: number;
  ortho: boolean;
  grid: boolean;
  wireframe: boolean;
  edges: boolean;
  section: number | null;
  annotations: boolean;
  onEdit: (name: string) => void;
}) {
  const controls = useRef<ElementRef<typeof OrbitControls>>(null);
  const { camera, size, invalidate } = useThree();
  const sphere = useMemo(() => preview?.bounds.getBoundingSphere(new THREE.Sphere()), [preview]);
  const radius = Math.max(sphere?.radius ?? 36, 0.01);
  const center = useMemo(() => sphere?.center ?? new THREE.Vector3(), [sphere]);
  const gridStep = 10 ** Math.floor(Math.log10(radius / 3));
  const example = preview?.source === '/impeller.glb';

  useEffect(() => {
    if (!controls.current || !size.width || !size.height) return;
    const direction = new THREE.Vector3(...views[view]).normalize();
    const aspect = size.width / size.height;
    const halfFov = THREE.MathUtils.degToRad(21);
    const hero = example && view === 'Isometric';
    const padding = hero ? (aspect < 0.85 ? 0.83 : 0.90) : 1.24;
    const distance = radius * padding / Math.sin(Math.min(halfFov, Math.atan(Math.tan(halfFov) * aspect)));
    const target = center.clone();
    if (hero) target.y = 0;
    camera.position.copy(target).addScaledVector(direction, distance);
    camera.near = radius * 0.005;
    camera.far = Math.max(radius * 100, distance * 3);
    if (camera instanceof THREE.OrthographicCamera) {
      camera.zoom = Math.min(size.width, size.height) / (radius * 2.45);
    }
    camera.updateProjectionMatrix();
    controls.current.target.copy(target);
    controls.current.update();
    invalidate();
  }, [camera, center, radius, view, frame, size.width, size.height, example, invalidate]);

  const floor = preview?.bounds.min.y ?? 0;
  const extent = preview?.bounds.getSize(new THREE.Vector3());
  return (
    <>
      {ortho ? <OrthographicCamera makeDefault /> : <PerspectiveCamera makeDefault fov={42} />}
      {grid && <Grid infiniteGrid position={[center.x, floor - radius * 0.001, center.z]} cellSize={gridStep}
        sectionSize={gridStep * 5} cellColor="#d5d6d2" sectionColor="#b9bcb8"
        fadeDistance={radius * 10} fadeStrength={1.6} />}
      {extent && !wireframe && section === null && view === 'Isometric' && (
        <mesh position={[center.x, floor - radius * 0.003, center.z]} rotation={[-Math.PI / 2, 0, 0]}>
          <planeGeometry args={[extent.x * 1.65, extent.z * 1.65]} />
          <shaderMaterial transparent depthWrite={false}
            vertexShader={`varying vec2 st;
              void main() { st = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`}
            fragmentShader={`varying vec2 st;
              void main() {
                float distance = length(st - vec2(0.515, 0.495));
                float ambient = 0.22 * (1.0 - smoothstep(0.21, 0.46, distance));
                float contact = 0.28 * (1.0 - smoothstep(0.275, 0.32, distance));
                gl_FragColor = vec4(0.08, 0.07, 0.055, ambient + contact);
              }`} />
        </mesh>
      )}
      {preview && <Model preview={preview} wireframe={wireframe} edges={edges} section={section} />}
      {example && annotations && section === null && (
        <>
          <Html position={[6, 38, -6]} zIndexRange={[2, 1]}>
            <button className="callout bore" title="Edit bore diameter" onClick={() => onEdit('bore_diameter')}>
              <span>Ø 16 mm</span>
            </button>
          </Html>
          <Html position={[-36, 6, 48]} zIndexRange={[2, 1]}>
            <button className="callout diameter" title="Edit outer diameter" onClick={() => onEdit('diameter')}>
              <span>Ø 120 mm</span>
            </button>
          </Html>
        </>
      )}
      <OrbitControls ref={controls} makeDefault enableDamping minDistance={radius * 0.06} />
      <GizmoHelper alignment="bottom-right" margin={[55, 60]}>
        <GizmoViewport axisColors={['#ed622a', '#525457', '#808481']} labels={['X', 'Z', '−Y']} labelColor="#fff" />
      </GizmoHelper>
    </>
  );
}

interface ViewportProps {
  source?: string;
  busyLabel: string;
  onEdit: (name: string) => void;
  onExpand?: () => void;
}

export function Viewport3D({ source, busyLabel, onEdit, onExpand }: ViewportProps) {
  const [view, setView] = useState<View>('Isometric');
  const [frame, setFrame] = useState(0);
  const [ortho, setOrtho] = useState(false);
  const [display, setDisplay] = useState('Shaded');
  const [theme, setTheme] = useState<keyof typeof themes>('Studio');
  const [section, setSection] = useState(false);
  const [grid, setGrid] = useState(false);
  const [annotations, setAnnotations] = useState(true);
  const [full, setFull] = useState(false);
  const [sectionFraction, setSectionFraction] = useState(0.5);
  const { preview, failed } = usePreview(source);
  const sectionHeight = preview ? THREE.MathUtils.lerp(preview.bounds.min.y, preview.bounds.max.y, sectionFraction) : null;

  useEffect(() => {
    if (!full) return;
    const escape = (event: KeyboardEvent) => { if (event.key === 'Escape') setFull(false); };
    window.addEventListener('keydown', escape);
    return () => window.removeEventListener('keydown', escape);
  }, [full]);

  return (
    <div className="cad-viewport" data-full={full} data-theme={theme} style={{ backgroundColor: themes[theme] }}>
      <PreviewBoundary>
        <Canvas frameloop="demand" dpr={[1, 1.5]} gl={{ alpha: true }}
          fallback={<p className="viewport-render-error">WebGL is required for the 3D preview.</p>}>
          <Scene preview={preview} view={view} frame={frame} ortho={ortho} grid={grid}
            wireframe={display === 'Wireframe'} edges={display === 'Edges'} section={section ? sectionHeight : null}
            annotations={annotations} onEdit={(name) => { setFull(false); onEdit(name); }} />
        </Canvas>
      </PreviewBoundary>

      <div className="viewport-controls">
        {onExpand && !full && <button className="icon" title="Open panel" aria-label="Open panel" onClick={onExpand}><PanelLeftOpen size={18} /></button>}
        <div className="view-selects">
          <label><Box size={16} />{view}<ChevronDown size={13} />
            <select aria-label="Camera view" value={view} onChange={(event) => setView(event.target.value as View)}>
              {Object.keys(views).map((preset) => <option key={preset}>{preset}</option>)}
            </select>
          </label>
          <label><Layers size={16} />{display}<ChevronDown size={13} />
            <select aria-label="Display style" value={display} onChange={(event) => setDisplay(event.target.value)}>
              <option>Shaded</option><option>Edges</option><option>Wireframe</option>
            </select>
          </label>
        </div>
      </div>
      <div className="view-options">
        <label className="icon" title="Viewport background">
          <Sun size={18} />
          <select aria-label="Viewport background" value={theme} onChange={(event) => setTheme(event.target.value as keyof typeof themes)}>
            {Object.keys(themes).map((name) => <option key={name}>{name}</option>)}
          </select>
        </label>
        <button className="icon" aria-label="Full viewport" title={full ? 'Exit full viewport (Esc)' : 'Full viewport'}
          aria-pressed={full} onClick={() => setFull(!full)}>{full ? <Minimize2 size={18} /> : <Maximize2 size={18} />}</button>
      </div>
      <div className="view-tools">
        <button aria-label="Fit model" title="Fit model" onClick={() => setFrame((previous) => previous + 1)}><Focus size={19} /></button>
        <button aria-label="Orthographic projection" title="Orthographic projection" aria-pressed={ortho}
          onClick={() => setOrtho(!ortho)}><ScanLine size={18} /></button>
        <button aria-label="Floor grid" title="Floor grid" aria-pressed={grid} onClick={() => setGrid(!grid)}><Grid2X2 size={17} /></button>
        <button aria-label="Section cut" title="Section cut" aria-pressed={section} disabled={!preview}
          onClick={() => setSection(!section)}><Scissors size={18} /></button>
        {source === '/impeller.glb' && <button aria-label="Dimensions" title="Dimensions" disabled={section} aria-pressed={annotations}
          onClick={() => setAnnotations(!annotations)}><Ruler size={18} /></button>}
      </div>
      {section && sectionHeight !== null && (
        <label className="viewport-section">
          Section Z <strong>{sectionHeight.toFixed(2)} mm</strong>
          <input aria-label="Section height" type="range" min={0} max={1} step={0.002}
            value={sectionFraction} onChange={(event) => setSectionFraction(Number(event.target.value))} />
        </label>
      )}

      {(busyLabel || !preview) && (
        <div className={preview ? 'viewport-busy' : 'viewport-message'} role="status">
          {failed && !busyLabel ? <Box size={22} /> : <LoaderCircle size={18} className="animate-spin" />}
          <strong>{busyLabel || (failed ? 'Preview unavailable' : 'Loading preview')}</strong>
        </div>
      )}
    </div>
  );
}
