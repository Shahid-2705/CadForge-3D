import React, { Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { Canvas, useThree } from '@react-three/fiber';
import {
  OrbitControls,
  GizmoHelper,
  GizmoViewport,
  Grid,
  Center,
  ContactShadows,
} from '@react-three/drei';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import {
  Layers,
  Box,
  Scissors,
  RefreshCw,
  Maximize2,
  Eye,
  Camera,
  Compass,
} from 'lucide-react';

export type BgThemeKey = 'studio' | 'clean' | 'warm';

export interface BgThemeConfig {
  id: BgThemeKey;
  name: string;
  hex: string;
  isLight: boolean;
  gridCell: string;
  gridSection: string;
  modelColor: number;
  textColor: string;
}

export const BG_THEMES: Record<BgThemeKey, BgThemeConfig> = {
  studio: {
    id: 'studio',
    name: 'Precision Studio',
    hex: '#F3F6FC',
    isLight: true,
    gridCell: '#E2E8F0',
    gridSection: '#CBD5E1',
    modelColor: 0x356ae6,
    textColor: '#163A75',
  },
  clean: {
    id: 'clean',
    name: 'Pure White',
    hex: '#FFFFFF',
    isLight: true,
    gridCell: '#EEF2F6',
    gridSection: '#DFE5EF',
    modelColor: 0x20a69a,
    textColor: '#163A75',
  },
  warm: {
    id: 'warm',
    name: 'Warm Paper',
    hex: '#FAF9F6',
    isLight: true,
    gridCell: '#EBE7DF',
    gridSection: '#D4CFC4',
    modelColor: 0x356ae6,
    textColor: '#263750',
  },
};

interface Viewport3DProps {
  glbBase64?: string;
  glbUrl?: string;
  isCompiling: boolean;
  bgTheme?: BgThemeKey;
  onThemeChange?: (theme: BgThemeKey) => void;
  showEdges?: boolean;
}

// Material shader styling for multi-component microfluidic & mechanical assemblies
function applyComponentMaterials(
  object: THREE.Object3D,
  wireframe: boolean,
  clippingPlanes: THREE.Plane[],
  showEdges: boolean
) {
  object.traverse((child) => {
    if ((child as THREE.Mesh).isMesh) {
      const mesh = child as THREE.Mesh;
      mesh.castShadow = true;
      mesh.receiveShadow = true;

      const partName = (mesh.name || child.parent?.name || '').toLowerCase();

      // Check if already configured or construct material
      let mat: THREE.Material;

      if (wireframe) {
        mat = new THREE.MeshBasicMaterial({
          color: 0x163a75,
          wireframe: true,
          clippingPlanes,
        });
      } else if (partName.includes('pmma') || partName.includes('acrylic')) {
        // High-clarity optical PMMA with cool-blue edge refraction
        mat = new THREE.MeshPhysicalMaterial({
          color: new THREE.Color(0xdce8fc),
          transmission: 0.88,
          opacity: 0.38,
          transparent: true,
          roughness: 0.08,
          metalness: 0.05,
          ior: 1.49,
          thickness: 3.5,
          clippingPlanes,
          clipShadows: true,
        });
      } else if (
        partName.includes('top_pdms') ||
        partName.includes('vascular') ||
        partName.includes('pink')
      ) {
        // Vascular PDMS layer: translucent soft rose
        mat = new THREE.MeshStandardMaterial({
          color: new THREE.Color(0xf472b6),
          opacity: 0.68,
          transparent: true,
          roughness: 0.22,
          metalness: 0.05,
          clippingPlanes,
          clipShadows: true,
        });
      } else if (
        partName.includes('bottom_pdms') ||
        partName.includes('brain') ||
        partName.includes('blue')
      ) {
        // Brain-side PDMS layer: translucent cyan-blue
        mat = new THREE.MeshStandardMaterial({
          color: new THREE.Color(0x60a5fa),
          opacity: 0.68,
          transparent: true,
          roughness: 0.22,
          metalness: 0.05,
          clippingPlanes,
          clipShadows: true,
        });
      } else if (partName.includes('membrane') || partName.includes('pet')) {
        // 0.4 um PET porous membrane: crisp white / porcelain
        mat = new THREE.MeshStandardMaterial({
          color: new THREE.Color(0xf8fafc),
          opacity: 0.96,
          transparent: true,
          roughness: 0.35,
          metalness: 0.1,
          clippingPlanes,
          clipShadows: true,
        });
      } else if (
        partName.includes('screw') ||
        partName.includes('nut') ||
        partName.includes('fastener')
      ) {
        // M3 Stainless Steel fasteners: satin metallic
        mat = new THREE.MeshStandardMaterial({
          color: new THREE.Color(0xd1d5db),
          metalness: 0.85,
          roughness: 0.25,
          clippingPlanes,
          clipShadows: true,
        });
      } else if (partName.includes('o_ring') || partName.includes('gasket')) {
        // Sealing O-ring gaskets: black fluorosilicone elastomer
        mat = new THREE.MeshStandardMaterial({
          color: new THREE.Color(0x1e293b),
          roughness: 0.55,
          metalness: 0.05,
          clippingPlanes,
          clipShadows: true,
        });
      } else {
        // Standalone single mechanical components: precision royal blue
        mat = new THREE.MeshStandardMaterial({
          color: new THREE.Color(0x356ae6),
          roughness: 0.3,
          metalness: 0.45,
          clippingPlanes,
          clipShadows: true,
        });
      }

      mesh.material = mat;

      // Add edge outline wireframe so transparent surfaces never vanish
      if (showEdges && !mesh.children.some((c) => c.name === '__edge_helper__')) {
        try {
          const edgeGeo = new THREE.EdgesGeometry(mesh.geometry, 28);
          const edgeMat = new THREE.LineBasicMaterial({
            color: partName.includes('pmma') ? 0x163a75 : 0x0f172a,
            transparent: true,
            opacity: partName.includes('pmma') ? 0.35 : 0.2,
            linewidth: 1,
          });
          const edgeLines = new THREE.LineSegments(edgeGeo, edgeMat);
          edgeLines.name = '__edge_helper__';
          mesh.add(edgeLines);
        } catch {
          // ignore geometry edge issues
        }
      }
    }
  });
}

function ModelMesh({
  glbData,
  wireframe,
  clipPlaneZ,
  clipEnabled,
  showEdges,
}: {
  glbData: string;
  wireframe: boolean;
  clipPlaneZ: number;
  clipEnabled: boolean;
  showEdges: boolean;
}) {
  const [scene, setScene] = useState<THREE.Group | null>(null);
  const { gl } = useThree();

  const localClipPlane = useMemo(() => {
    return new THREE.Plane(new THREE.Vector3(0, 0, -1), clipPlaneZ);
  }, [clipPlaneZ]);

  useEffect(() => {
    gl.localClippingEnabled = clipEnabled;
  }, [clipEnabled, gl]);

  useEffect(() => {
    if (!glbData) {
      setScene(null);
      return;
    }

    const loader = new GLTFLoader();
    loader.load(
      glbData,
      (gltf) => {
        applyComponentMaterials(
          gltf.scene,
          wireframe,
          clipEnabled ? [localClipPlane] : [],
          showEdges
        );
        setScene(gltf.scene);
      },
      undefined,
      (err) => {
        console.error('Failed to load GLB mesh:', err);
      }
    );
  }, [glbData, wireframe, clipEnabled, localClipPlane, showEdges]);

  if (!scene) return null;

  return (
    <Center top>
      <primitive object={scene} />
    </Center>
  );
}

// Controls Camera view angles smoothly
function CameraController({
  viewPreset,
  isOrtho,
}: {
  viewPreset: 'iso' | 'top' | 'front' | 'right';
  isOrtho: boolean;
}) {
  const { camera } = useThree();

  useEffect(() => {
    if (viewPreset === 'top') {
      camera.position.set(0, 110, 0.001);
      camera.up.set(0, 0, -1);
    } else if (viewPreset === 'front') {
      camera.position.set(0, 0, 110);
      camera.up.set(0, 1, 0);
    } else if (viewPreset === 'right') {
      camera.position.set(110, 0, 0);
      camera.up.set(0, 1, 0);
    } else {
      camera.position.set(70, 70, 70);
      camera.up.set(0, 1, 0);
    }
    camera.lookAt(0, 0, 0);
  }, [camera, viewPreset, isOrtho]);

  return null;
}

export const Viewport3D: React.FC<Viewport3DProps> = ({
  glbBase64,
  glbUrl,
  isCompiling,
  bgTheme: externalTheme,
  onThemeChange: externalSetTheme,
}) => {
  const [localTheme, setLocalTheme] = useState<BgThemeKey>('studio');
  const currentThemeKey = externalTheme || localTheme;
  const activeTheme = BG_THEMES[currentThemeKey] || BG_THEMES.studio;

  const [wireframe, setWireframe] = useState<boolean>(false);
  const [showEdges, setShowEdges] = useState<boolean>(true);
  const [isOrtho, setIsOrtho] = useState<boolean>(false);
  const [clipEnabled, setClipEnabled] = useState<boolean>(false);
  const [clipZ, setClipZ] = useState<number>(30);
  const [viewPreset, setViewPreset] = useState<'iso' | 'top' | 'front' | 'right'>('iso');
  const [cameraKey, setCameraKey] = useState<number>(0);

  const activeGlbSource = glbBase64 || glbUrl;

  const resetCamera = () => {
    setViewPreset('iso');
    setCameraKey((prev) => prev + 1);
  };

  return (
    <div
      className="relative w-full h-full flex flex-col overflow-hidden select-none transition-colors duration-300"
      style={{ backgroundColor: activeTheme.hex }}
    >
      {/* Top Floating Glass Command Bar (Show, Don't Tell Style) */}
      <div className="absolute top-4 left-4 right-4 z-10 flex items-center justify-between pointer-events-none">
        {/* Left Viewport Controls Pill */}
        <div className="pointer-events-auto flex items-center gap-1 bg-white/90 backdrop-blur-md px-2 py-1.5 rounded-xl border border-[#DFE5EF] shadow-card text-[#263750]">
          {/* Shaded / Wireframe / Edges */}
          <button
            onClick={() => setWireframe(!wireframe)}
            className={`flex items-center gap-1.5 px-2.5 py-1 text-xs font-semibold rounded-lg transition-all ${
              wireframe
                ? 'bg-[#356AE6] text-white shadow-sm'
                : 'text-[#263750] hover:bg-[#EAF1FF] hover:text-[#163A75]'
            }`}
            title="Toggle Wireframe mode"
          >
            <Layers className="w-3.5 h-3.5" />
            <span>{wireframe ? 'Wireframe' : 'Solid B-Rep'}</span>
          </button>

          <button
            onClick={() => setShowEdges(!showEdges)}
            className={`flex items-center gap-1 px-2 py-1 text-xs font-medium rounded-lg transition-all ${
              showEdges
                ? 'bg-[#EAF1FF] text-[#163A75] font-semibold border border-[#356AE6]/30'
                : 'text-[#718096] hover:bg-slate-100 hover:text-[#263750]'
            }`}
            title="Toggle Feature Edge Outlines"
          >
            <Eye className="w-3.5 h-3.5" />
            <span>Edges</span>
          </button>

          <div className="w-[1px] h-4 bg-[#DFE5EF] mx-1" />

          {/* Perspective / Ortho */}
          <button
            onClick={() => setIsOrtho(!isOrtho)}
            className={`flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded-lg transition-all ${
              isOrtho
                ? 'bg-[#356AE6] text-white font-semibold shadow-sm'
                : 'text-[#263750] hover:bg-[#EAF1FF] hover:text-[#163A75]'
            }`}
            title="Switch between Perspective and Orthographic camera projection"
          >
            <Box className="w-3.5 h-3.5" />
            <span>{isOrtho ? 'Ortho (2D)' : 'Perspective'}</span>
          </button>

          {/* Section Cut */}
          <button
            onClick={() => setClipEnabled(!clipEnabled)}
            className={`flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded-lg transition-all ${
              clipEnabled
                ? 'bg-[#E9A65A] text-white font-semibold shadow-sm'
                : 'text-[#263750] hover:bg-[#EAF1FF] hover:text-[#163A75]'
            }`}
            title="Dynamic Cross-Section Inspection Plane"
          >
            <Scissors className="w-3.5 h-3.5" />
            <span>Section</span>
          </button>

          <div className="w-[1px] h-4 bg-[#DFE5EF] mx-1" />

          {/* Reset Camera */}
          <button
            onClick={resetCamera}
            className="p-1.5 rounded-lg text-[#718096] hover:text-[#163A75] hover:bg-[#EAF1FF] transition-all"
            title="Reset Camera Framing"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>

        {/* Right Camera Angle Quick Switcher */}
        <div className="pointer-events-auto flex items-center gap-1 bg-white/90 backdrop-blur-md px-2 py-1.5 rounded-xl border border-[#DFE5EF] shadow-card text-[#263750] text-xs">
          <span className="text-[11px] font-mono text-[#718096] uppercase px-1">View</span>
          {(['iso', 'top', 'front', 'right'] as const).map((v) => (
            <button
              key={v}
              onClick={() => setViewPreset(v)}
              className={`px-2 py-0.5 rounded-lg capitalize transition-all ${
                viewPreset === v
                  ? 'bg-[#163A75] text-white font-semibold shadow-sm'
                  : 'text-[#718096] hover:bg-slate-100 hover:text-[#263750]'
              }`}
            >
              {v}
            </button>
          ))}
        </div>
      </div>

      {/* Cross-Section Cutting Slider Popup */}
      {clipEnabled && (
        <div className="absolute top-16 left-4 z-10 bg-white/95 backdrop-blur-md border border-[#E9A65A]/50 rounded-xl p-3 shadow-card flex items-center gap-3 text-xs text-[#263750]">
          <Scissors className="w-4 h-4 text-[#E9A65A]" />
          <span className="font-mono font-medium">Cut Z: {clipZ} mm</span>
          <input
            type="range"
            min={-80}
            max={80}
            step={1}
            value={clipZ}
            onChange={(e) => setClipZ(parseFloat(e.target.value))}
            className="w-36 accent-[#E9A65A] h-1.5 bg-[#DFE5EF] rounded-lg cursor-pointer"
          />
        </div>
      )}

      {/* Compiling Spinner Overlay */}
      {isCompiling && (
        <div className="absolute inset-0 z-20 bg-white/40 backdrop-blur-sm flex flex-col items-center justify-center pointer-events-none transition-all">
          <div className="w-12 h-12 border-3 border-[#356AE6]/20 border-t-[#356AE6] rounded-full animate-spin mb-3"></div>
          <div className="bg-white px-4 py-1.5 rounded-full shadow-card border border-[#DFE5EF] flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-[#356AE6] animate-ping" />
            <p className="text-xs font-semibold text-[#163A75] font-mono tracking-wide">
              OpenCASCADE Kernel Synthesizing Solid...
            </p>
          </div>
        </div>
      )}

      {/* Three.js R3F Canvas with Light Environment */}
      <div className="flex-1 w-full h-full cursor-grab active:cursor-grabbing">
        <Canvas
          key={`${cameraKey}-${currentThemeKey}`}
          orthographic={isOrtho}
          camera={{
            position: [70, 70, 70],
            fov: 42,
            zoom: isOrtho ? 8 : 1,
            near: 0.1,
            far: 2000,
          }}
          shadows
        >
          {/* Light Theme Background */}
          <color attach="background" args={[activeTheme.hex]} />

          <CameraController viewPreset={viewPreset} isOrtho={isOrtho} />

          {/* Precision Studio Illumination */}
          <ambientLight intensity={0.9} />
          <directionalLight
            position={[80, 140, 80]}
            intensity={1.3}
            castShadow
            shadow-mapSize={[2048, 2048]}
            shadow-bias={-0.0001}
          />
          <directionalLight position={[-80, 50, -80]} intensity={0.5} />
          <directionalLight position={[0, -100, 0]} intensity={0.25} />

          {/* Model Rendering */}
          <Suspense fallback={null}>
            {activeGlbSource ? (
              <>
                <ModelMesh
                  glbData={activeGlbSource}
                  wireframe={wireframe}
                  clipPlaneZ={clipZ}
                  clipEnabled={clipEnabled}
                  showEdges={showEdges}
                />
                {/* Soft Contact Ambient Occlusion Shadows on floor */}
                <ContactShadows
                  position={[0, 0, 0]}
                  opacity={0.3}
                  scale={120}
                  blur={1.8}
                  far={35}
                  color="#163A75"
                />
              </>
            ) : null}
          </Suspense>

          {/* Engineering Floor Grid */}
          <Grid
            renderOrder={-1}
            position={[0, -0.01, 0]}
            infiniteGrid
            cellSize={5}
            sectionSize={25}
            sectionColor={activeTheme.gridSection}
            cellColor={activeTheme.gridCell}
            fadeDistance={280}
            fadeStrength={1.2}
          />

          {/* 3D Orientation Gizmo */}
          <GizmoHelper alignment="bottom-right" margin={[70, 70]}>
            <GizmoViewport
              axisColors={['#EF4444', '#10B981', '#356AE6']}
              labelColor="#163A75"
            />
          </GizmoHelper>

          <OrbitControls
            makeDefault
            enableDamping
            dampingFactor={0.08}
            minDistance={5}
            maxDistance={800}
          />
        </Canvas>
      </div>

      {/* Bottom Floating Status Pill */}
      <div className="absolute bottom-4 left-4 z-10 flex items-center gap-2 px-3 py-1.5 bg-white/90 backdrop-blur-md rounded-xl text-[11px] font-mono text-[#263750] border border-[#DFE5EF] shadow-subtle">
        <span className="w-2 h-2 rounded-full bg-[#20A69A] animate-pulse"></span>
        <span className="font-semibold text-[#163A75]">OpenCASCADE 7.9+</span>
        <span className="text-[#DFE5EF]">|</span>
        <span className="text-[#718096]">ISO AP214 B-Rep Manifold</span>
        <span className="text-[#DFE5EF]">|</span>
        <span className="text-[#718096]">Metric (mm)</span>
      </div>
    </div>
  );
};
