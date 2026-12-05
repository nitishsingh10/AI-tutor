import { useEffect, useRef, useState } from 'react';
import { RotateCcw } from 'lucide-react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

interface SortingScene3DProps {
  values: number[];
  comparing: number[];
  sortedFrom: number;
  onUnavailable: () => void;
}
interface Bar { mesh: THREE.Mesh; edge: THREE.LineSegments; valueLabel: THREE.Sprite; lastValue: string; }

function makeLabel(text: string, color: string, fontSize: number) {
  const canvas = document.createElement('canvas');
  canvas.width = 192;
  canvas.height = 72;
  const context = canvas.getContext('2d');
  if (context) {
    context.fillStyle = color;
    context.font = `600 ${fontSize}px "JetBrains Mono", monospace`;
    context.textAlign = 'center';
    context.textBaseline = 'middle';
    context.fillText(text, canvas.width / 2, canvas.height / 2, canvas.width - 12);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.generateMipmaps = false;
  texture.minFilter = THREE.LinearFilter;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false }));
  sprite.userData.labelCanvas = canvas;
  return sprite;
}

function updateLabel(sprite: THREE.Sprite, text: string, color: string) {
  const canvas = sprite.userData.labelCanvas as HTMLCanvasElement;
  const context = canvas.getContext('2d');
  if (!context) return;
  context.clearRect(0, 0, canvas.width, canvas.height);
  context.fillStyle = color;
  context.font = '600 38px "JetBrains Mono", monospace';
  context.textAlign = 'center';
  context.textBaseline = 'middle';
  context.fillText(text, canvas.width / 2, canvas.height / 2, canvas.width - 12);
  (sprite.material as THREE.SpriteMaterial).map!.needsUpdate = true;
}

export default function SortingScene3D({ values, comparing, sortedFrom, onUnavailable }: SortingScene3DProps) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const dataRef = useRef({ values, comparing, sortedFrom });
  const fallbackRef = useRef(onUnavailable);
  const drawRef = useRef<() => void>(() => {});
  const controlsRef = useRef<OrbitControls | null>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const [resetVersion, setResetVersion] = useState(0);
  const [ready, setReady] = useState(false);
  dataRef.current = { values, comparing, sortedFrom };
  fallbackRef.current = onUnavailable;

  useEffect(() => {
    const host = hostRef.current;
    if (!host || !values.length) return;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: 'low-power' });
    } catch {
      fallbackRef.current();
      return;
    }

    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#111411');
    scene.fog = new THREE.Fog('#111411', 16, 34);
    const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 80);
    cameraRef.current = camera;
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.2;
    renderer.domElement.className = 'sorting-scene-canvas';
    renderer.domElement.setAttribute('role', 'img');
    renderer.domElement.setAttribute('tabindex', '0');
    renderer.domElement.setAttribute('aria-label', 'Interactive 3D sorting bars. Drag to orbit and scroll to zoom. Use the 2D view toggle for an accessible bar summary.');
    host.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.target.set(0, 0.65, 0);
    controls.enableDamping = !reducedMotion;
    controls.dampingFactor = 0.08;
    controls.enablePan = false;
    controls.minDistance = 7;
    controls.maxDistance = 20;
    controls.minPolarAngle = 0.64;
    controls.maxPolarAngle = 1.38;
    controlsRef.current = controls;

    scene.add(new THREE.HemisphereLight(0xd8e0d6, 0x161a17, 2.2));
    const keyLight = new THREE.DirectionalLight(0xf0f3e9, 3.2);
    keyLight.position.set(-4, 8, 7);
    scene.add(keyLight);
    const fillLight = new THREE.DirectionalLight(0x98c8ad, 1.3);
    fillLight.position.set(4, 4, -5);
    scene.add(fillLight);

    const count = values.length;
    const spacing = 0.94;
    const left = -((count - 1) * spacing) / 2;
    const floorWidth = Math.max(9.5, count * spacing + 2);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(floorWidth + 2, 5.4), new THREE.MeshStandardMaterial({ color: '#171b18', roughness: 0.95 }));
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -0.06;
    scene.add(floor);
    const grid = new THREE.GridHelper(floorWidth + 2, Math.ceil((floorWidth + 2) / 0.7), '#465048', '#303832');
    grid.position.y = -0.045;
    for (const material of Array.isArray(grid.material) ? grid.material : [grid.material]) {
      material.transparent = true;
      material.opacity = 0.42;
    }
    scene.add(grid);

    const bars: Bar[] = [];
    const baseGeometry = new THREE.BoxGeometry(0.62, 1, 0.66);
    values.forEach((value, index) => {
      const material = new THREE.MeshStandardMaterial({ color: '#596961', roughness: 0.52, metalness: 0.12 });
      const mesh = new THREE.Mesh(baseGeometry, material);
      mesh.position.x = left + index * spacing;
      scene.add(mesh);
      const edge = new THREE.LineSegments(new THREE.EdgesGeometry(baseGeometry), new THREE.LineBasicMaterial({ color: '#a4b0a7', transparent: true, opacity: 0.45 }));
      edge.position.copy(mesh.position);
      scene.add(edge);
      const valueLabel = makeLabel(String(value), '#f1f3ee', 36);
      valueLabel.position.set(mesh.position.x, 1.35, 0.38);
      valueLabel.scale.set(0.63, 0.23, 1);
      scene.add(valueLabel);
      bars.push({ mesh, edge, valueLabel, lastValue: String(value) });
    });

    let raf = 0;
    let previous = performance.now();
    const scratchColor = new THREE.Color();
    const frame = () => {
      raf = 0;
      const now = performance.now();
      const delta = Math.min((now - previous) / 1000, 0.05);
      previous = now;
      const controlsMoving = controls.update();
      const current = dataRef.current;
      const max = Math.max(1, ...current.values.map((value) => Math.abs(Number(value) || 0)));
      let animating = false;
      bars.forEach((bar, index) => {
        const value = Number(current.values[index] ?? 0);
        const height = 0.42 + Math.abs(value) / max * 1.72;
        const targetColor = scratchColor.set(current.comparing.includes(index) ? '#e4b66e' : index >= current.sortedFrom ? '#a8d783' : '#728b7c');
        const material = bar.mesh.material as THREE.MeshStandardMaterial;
        if (Math.abs(material.color.r - targetColor.r) + Math.abs(material.color.g - targetColor.g) + Math.abs(material.color.b - targetColor.b) > 0.01) animating = true;
        material.color.lerp(targetColor, reducedMotion ? 1 : 0.18);
        const factor = reducedMotion ? 1 : Math.min(1, delta * 10);
        if (Math.abs(bar.mesh.scale.y - height) > 0.01) animating = true;
        bar.mesh.scale.y += (height - bar.mesh.scale.y) * factor;
        bar.mesh.position.y = bar.mesh.scale.y / 2;
        bar.edge.scale.y = bar.mesh.scale.y;
        bar.edge.position.y = bar.mesh.position.y;
        bar.valueLabel.position.y = bar.mesh.scale.y + 0.18;
        if (bar.lastValue !== String(value)) {
          updateLabel(bar.valueLabel, String(value), '#f1f3ee');
          bar.lastValue = String(value);
        }
      });
      renderer.render(scene, camera);
      if (animating || controlsMoving) raf = window.requestAnimationFrame(frame);
    };
    const requestDraw = () => { if (!raf) raf = window.requestAnimationFrame(frame); };
    drawRef.current = requestDraw;
    controls.addEventListener('change', requestDraw);

    const resize = () => {
      if (!host.clientWidth || !host.clientHeight) return;
      camera.aspect = host.clientWidth / host.clientHeight;
      const distance = Math.max(7, (count * spacing + 1) / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect * 0.9));
      camera.position.set(0, distance * 0.44, distance * 0.94);
      camera.lookAt(0, 0.68, 0);
      camera.updateProjectionMatrix();
      renderer.setSize(host.clientWidth, host.clientHeight, false);
      controls.saveState();
      requestDraw();
    };
    const observer = new ResizeObserver(resize);
    observer.observe(host);
    resize();
    requestDraw();
    setReady(true);

    return () => {
      setReady(false);
      window.cancelAnimationFrame(raf);
      drawRef.current = () => {};
      observer.disconnect();
      controls.removeEventListener('change', requestDraw);
      controls.dispose();
      controlsRef.current = null;
      cameraRef.current = null;
      const geometries = new Set<THREE.BufferGeometry>();
      const materials = new Set<THREE.Material>();
      scene.traverse((object) => {
        if (object instanceof THREE.Mesh || object instanceof THREE.LineSegments) {
          if (!geometries.has(object.geometry)) { object.geometry.dispose(); geometries.add(object.geometry); }
        }
        if (object instanceof THREE.Mesh || object instanceof THREE.LineSegments || object instanceof THREE.Sprite) {
          const list = Array.isArray(object.material) ? object.material : [object.material];
          list.forEach((material) => {
            if (material instanceof THREE.SpriteMaterial && material.map) material.map.dispose();
            if (!materials.has(material)) { material.dispose(); materials.add(material); }
          });
        }
      });
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [values.length]);

  useEffect(() => { drawRef.current(); }, [values, comparing, sortedFrom]);
  useEffect(() => {
    const camera = cameraRef.current;
    const controls = controlsRef.current;
    if (resetVersion && camera && controls) controls.reset();
  }, [resetVersion]);

  return <div className="sorting-scene-wrap"><div className="sorting-scene-host" ref={hostRef} aria-busy={!ready}>{!ready && <span className="scene-loading">Preparing the 3D sorting scene</span>}</div>{ready && <span className="sorting-scene-hint" aria-hidden="true">Drag to orbit · scroll to zoom</span>}{ready && <button className="scene-reset-camera" type="button" onClick={() => setResetVersion((version) => version + 1)}><RotateCcw size={12} aria-hidden="true" /> Reset camera</button>}</div>;
}
