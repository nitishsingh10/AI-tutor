import { useEffect, useRef, useState } from 'react';
import { RotateCcw } from 'lucide-react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

type SceneState = Record<string, any>;
interface ArrayScene3DProps {
  values: unknown[];
  state: SceneState;
  onUnavailable: () => void;
}

function makeLabel(text: string, color: string, fontSize = 40): THREE.Sprite {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 96;
  const context = canvas.getContext('2d');
  if (context) {
    context.clearRect(0, 0, canvas.width, canvas.height);
    context.fillStyle = color;
    context.font = `600 ${fontSize}px "JetBrains Mono", monospace`;
    context.textAlign = 'center';
    context.textBaseline = 'middle';
    context.fillText(text, canvas.width / 2, canvas.height / 2, canvas.width - 16);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.generateMipmaps = false;
  texture.minFilter = THREE.LinearFilter;
  const material = new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false });
  const sprite = new THREE.Sprite(material);
  sprite.userData.textTexture = texture;
  return sprite;
}

export default function ArrayScene3D({ values, state, onUnavailable }: ArrayScene3DProps) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const renderState = useRef({ values, state });
  const fallbackRef = useRef(onUnavailable);
  const redrawRef = useRef<() => void>(() => {});
  const boxesRef = useRef<Array<{ mesh: THREE.Mesh; edge: THREE.LineSegments; homeY: number }>>([]);
  const pointersRef = useRef<Array<{ group: THREE.Group; key: 'low' | 'mid' | 'high'; offsetZ: number }>>([]);
  const intervalRef = useRef<THREE.Mesh | null>(null);
  const controlsRef = useRef<OrbitControls | null>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const [resetVersion, setResetVersion] = useState(0);
  const [ready, setReady] = useState(false);
  const valuesKey = values.map((value) => String(value)).join('\u001f');
  const stateKey = JSON.stringify(state);
  renderState.current = { values, state };
  fallbackRef.current = onUnavailable;

  useEffect(() => {
    const host = hostRef.current;
    if (!host || values.length === 0) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: 'low-power' });
    } catch {
      fallbackRef.current();
      return;
    }

    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#131814');
    scene.fog = new THREE.Fog('#131814', 16, 34);
    const camera = new THREE.PerspectiveCamera(37, 1, 0.1, 80);
    camera.position.set(0, 3.5, 9.6);
    cameraRef.current = camera;

    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.35;
    renderer.domElement.className = 'array-scene-canvas';
    renderer.domElement.setAttribute('aria-label', 'Interactive 3D array scene. Drag to orbit and scroll to zoom. Use the 2D view toggle for a plain text representation.');
    renderer.domElement.setAttribute('role', 'img');
    renderer.domElement.setAttribute('tabindex', '0');
    host.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.target.set(0, 0.2, 0);
    controls.enableDamping = !reducedMotion;
    controls.dampingFactor = 0.08;
    controls.enablePan = false;
    controls.minDistance = 7.8;
    controls.maxDistance = 21;
    controls.minPolarAngle = 0.74;
    controls.maxPolarAngle = 1.46;
    controls.saveState();
    controlsRef.current = controls;

    const ambient = new THREE.HemisphereLight(0xc4d0bd, 0x151a16, 2.1);
    scene.add(ambient);
    const keyLight = new THREE.DirectionalLight(0xe7f0df, 3.1);
    keyLight.position.set(-4, 8, 7);
    scene.add(keyLight);
    const fillLight = new THREE.DirectionalLight(0x8ab9a7, 1.15);
    fillLight.position.set(5, 4, -5);
    scene.add(fillLight);

    const count = values.length;
    const spacing = 1.06;
    const left = -((count - 1) * spacing) / 2;
    const platformWidth = Math.max(10.6, count * spacing + 1.55);
    const floorGeometry = new THREE.PlaneGeometry(platformWidth + 3, 5.2);
    const floorMaterial = new THREE.MeshStandardMaterial({ color: '#171d18', roughness: 0.98, metalness: 0.01 });
    const floor = new THREE.Mesh(floorGeometry, floorMaterial);
    floor.rotation.x = -Math.PI / 2;
    floor.position.set(0, -0.08, 0);
    scene.add(floor);

    const grid = new THREE.GridHelper(platformWidth + 3, Math.ceil((platformWidth + 3) / 0.72), '#354036', '#273029');
    grid.position.y = -0.065;
    const gridMaterials = Array.isArray(grid.material) ? grid.material : [grid.material];
    for (const material of gridMaterials) {
      material.transparent = true;
      material.opacity = 0.38;
    }
    scene.add(grid);

    const blockGeometry = new THREE.BoxGeometry(0.91, 0.67, 0.78);
    const blocks: Array<{ mesh: THREE.Mesh; edge: THREE.LineSegments; homeY: number }> = [];
    const blockMaterials: THREE.MeshStandardMaterial[] = [];
    const edgeMaterials: THREE.LineBasicMaterial[] = [];
    values.forEach((value, index) => {
      const material = new THREE.MeshStandardMaterial({ color: '#344035', roughness: 0.68, metalness: 0.12 });
      const mesh = new THREE.Mesh(blockGeometry, material);
      mesh.position.set(left + index * spacing, 0.335, 0);
      mesh.castShadow = false;
      mesh.receiveShadow = true;
      scene.add(mesh);

      const edgeGeometry = new THREE.EdgesGeometry(blockGeometry);
      const edgeMaterial = new THREE.LineBasicMaterial({ color: '#63735e', transparent: true, opacity: 0.76 });
      const edge = new THREE.LineSegments(edgeGeometry, edgeMaterial);
      edge.position.copy(mesh.position);
      scene.add(edge);

      const valueLabel = makeLabel(String(value), '#eff3e9', 60);
      valueLabel.position.set(mesh.position.x, 0.39, 0.405);
      valueLabel.scale.set(0.88, 0.62, 1);
      scene.add(valueLabel);
      const indexLabel = makeLabel(String(index), '#9ca99a', 31);
      indexLabel.position.set(mesh.position.x, -0.13, 0.405);
      indexLabel.scale.set(0.28, 0.13, 1);
      scene.add(indexLabel);
      mesh.userData.labels = [valueLabel, indexLabel];
      blocks.push({ mesh, edge, homeY: 0.335 });
      blockMaterials.push(material);
      edgeMaterials.push(edgeMaterial);
    });
    boxesRef.current = blocks;

    const markerSpecs: Array<{ key: 'low' | 'mid' | 'high'; label: string; color: string; offsetZ: number }> = [
      { key: 'low', label: 'low', color: '#92c5b7', offsetZ: 0.46 },
      { key: 'mid', label: 'mid', color: '#b8ed83', offsetZ: 0 },
      { key: 'high', label: 'high', color: '#e2b46a', offsetZ: -0.46 },
    ];
    const markers: Array<{ group: THREE.Group; key: 'low' | 'mid' | 'high'; offsetZ: number }> = [];
    for (const markerSpec of markerSpecs) {
      const group = new THREE.Group();
      const color = new THREE.Color(markerSpec.color);
      const shaft = new THREE.Mesh(
        new THREE.CylinderGeometry(0.022, 0.022, 0.35, 8),
        new THREE.MeshStandardMaterial({ color, roughness: 0.5, metalness: 0.1 }),
      );
      shaft.position.y = 0.12;
      const point = new THREE.Mesh(
        new THREE.ConeGeometry(0.105, 0.21, 4),
        new THREE.MeshStandardMaterial({ color, roughness: 0.48, metalness: 0.08 }),
      );
      point.rotation.z = Math.PI;
      point.position.y = -0.14;
      const label = makeLabel(markerSpec.label, markerSpec.color, 31);
      label.position.y = 0.47;
      label.scale.set(0.45, 0.17, 1);
      group.add(shaft, point, label);
      group.position.set(0, 1.77, markerSpec.offsetZ);
      group.visible = false;
      scene.add(group);
      markers.push({ group, key: markerSpec.key, offsetZ: markerSpec.offsetZ });
    }
    pointersRef.current = markers;

    const intervalMaterial = new THREE.MeshBasicMaterial({ color: '#71885e', transparent: true, opacity: 0.82 });
    const interval = new THREE.Mesh(new THREE.BoxGeometry(1, 0.035, 0.035), intervalMaterial);
    interval.position.set(0, 0.04, 0.68);
    interval.visible = false;
    scene.add(interval);
    intervalRef.current = interval;

    let animationFrame = 0;
    let previousFrame = performance.now();
    let frame: () => void;
    const requestDraw = () => {
      if (!animationFrame) animationFrame = window.requestAnimationFrame(frame);
    };
    const scratchColor = new THREE.Color();
    frame = () => {
      animationFrame = 0;
      const now = performance.now();
      const delta = Math.min((now - previousFrame) / 1000, 0.05);
      previousFrame = now;
      controls.update();
      const currentState = renderState.current.state;
      const lowIndex = numericValue(currentState.low ?? currentState.left ?? currentState.window_start);
      const highIndex = numericValue(currentState.high ?? currentState.right ?? currentState.window_end);
      const midIndex = numericValue(currentState.mid);
      let isAnimating = false;

      boxesRef.current.forEach(({ mesh, edge, homeY }, index) => {
        const elementState = currentState.element_states?.[index];
        const isFound = elementState === 'found' || (currentState.found === true && midIndex === index);
        const isMid = midIndex === index;
        const outsideInterval = lowIndex !== null && highIndex !== null && (index < lowIndex || index > highIndex);
        const isDiscarded = elementState === 'discarded' || outsideInterval;
        const desired = isFound ? '#92c978' : isMid ? '#dfb975' : isDiscarded ? '#28302a' : '#3b493b';
        const material = mesh.material as THREE.MeshStandardMaterial;
        const targetColor = scratchColor.set(desired);
        if (colorDistance(material.color, targetColor) > 0.008) isAnimating = true;
        material.color.lerp(targetColor, reducedMotion ? 1 : 0.16);
        const edgeMaterial = edge.material as THREE.LineBasicMaterial;
        const edgeColor = scratchColor.set(isFound ? '#ceffa0' : isMid ? '#e2b46a' : isDiscarded ? '#414a42' : '#70806b');
        if (colorDistance(edgeMaterial.color, edgeColor) > 0.008) isAnimating = true;
        edgeMaterial.color.lerp(edgeColor, reducedMotion ? 1 : 0.16);
        const opacity = isDiscarded ? 0.48 : 0.92;
        material.transparent = isDiscarded;
        if (Math.abs(material.opacity - opacity) > 0.01) isAnimating = true;
        material.opacity += (opacity - material.opacity) * (reducedMotion ? 1 : 0.16);
        const lift = isFound ? 0.28 : isMid ? 0.2 : isDiscarded ? -0.15 : 0;
        const targetY = homeY + lift;
        if (Math.abs(targetY - mesh.position.y) > 0.008) isAnimating = true;
        mesh.position.y += (targetY - mesh.position.y) * (reducedMotion ? 1 : Math.min(1, delta * 10));
        edge.position.y = mesh.position.y;
        const labels = mesh.userData.labels as THREE.Sprite[] | undefined;
        if (labels) labels.forEach((label) => {
          if (Math.abs(label.material.opacity - opacity) > 0.01) isAnimating = true;
          label.material.opacity += (opacity - label.material.opacity) * (reducedMotion ? 1 : 0.16);
        });
      });

      let intervalStart: number | null = null;
      let intervalEnd: number | null = null;
      markers.forEach(({ group, key, offsetZ }) => {
        const value = numericValue(currentState[key] ?? (key === 'low' ? currentState.left ?? currentState.window_start : key === 'high' ? currentState.right ?? currentState.window_end : undefined));
        const visible = value !== null && value >= 0 && value < blocks.length;
        group.visible = visible;
        if (!visible || value === null) return;
        if (key === 'low') intervalStart = value;
        if (key === 'high') intervalEnd = value;
        const targetX = left + value * spacing;
        if (Math.abs(targetX - group.position.x) > 0.008 || Math.abs(offsetZ - group.position.z) > 0.008) isAnimating = true;
        group.position.x += (targetX - group.position.x) * (reducedMotion ? 1 : Math.min(1, delta * 12));
        group.position.z += (offsetZ - group.position.z) * (reducedMotion ? 1 : Math.min(1, delta * 12));
      });
      const rail = intervalRef.current;
      if (rail && intervalStart !== null && intervalEnd !== null) {
        rail.visible = true;
        const first = left + intervalStart * spacing - 0.5;
        const last = left + intervalEnd * spacing + 0.5;
        const targetScale = Math.max(0.2, last - first);
        const targetX = (first + last) / 2;
        if (Math.abs(targetScale - rail.scale.x) > 0.008 || Math.abs(targetX - rail.position.x) > 0.008) isAnimating = true;
        rail.scale.x += (targetScale - rail.scale.x) * (reducedMotion ? 1 : Math.min(1, delta * 10));
        rail.position.x += (targetX - rail.position.x) * (reducedMotion ? 1 : Math.min(1, delta * 10));
      } else if (rail) {
        rail.visible = false;
      }
      renderer.render(scene, camera);
      if (isAnimating) requestDraw();
    };
    controls.addEventListener('change', requestDraw);
    redrawRef.current = requestDraw;

    const observer = new ResizeObserver(() => {
      if (!host.clientWidth || !host.clientHeight) return;
      camera.aspect = host.clientWidth / host.clientHeight;
      const fitDistance = Math.max(7.8, (count * spacing + 1) / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect * 0.92));
      camera.position.set(0, fitDistance * 0.34, fitDistance * 0.94);
      camera.lookAt(0, 0.2, 0);
      camera.updateProjectionMatrix();
      renderer.setSize(host.clientWidth, host.clientHeight, false);
      controls.saveState();
      requestDraw();
    });
    observer.observe(host);
    if (host.clientWidth && host.clientHeight) {
      camera.aspect = host.clientWidth / host.clientHeight;
      const fitDistance = Math.max(7.8, (count * spacing + 1) / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect * 0.92));
      camera.position.set(0, fitDistance * 0.34, fitDistance * 0.94);
      camera.lookAt(0, 0.2, 0);
      camera.updateProjectionMatrix();
      renderer.setSize(host.clientWidth, host.clientHeight, false);
      controls.saveState();
      requestDraw();
    }

    requestDraw();
    setReady(true);

    return () => {
      setReady(false);
      window.cancelAnimationFrame(animationFrame);
      redrawRef.current = () => {};
      observer.disconnect();
      controls.removeEventListener('change', requestDraw);
      controls.dispose();
      controlsRef.current = null;
      cameraRef.current = null;
      boxesRef.current = [];
      pointersRef.current = [];
      intervalRef.current = null;
      const disposedGeometries = new Set<THREE.BufferGeometry>();
      const disposedMaterials = new Set<THREE.Material>();
      scene.traverse((object) => {
        if (object instanceof THREE.Mesh || object instanceof THREE.LineSegments) {
          if (!disposedGeometries.has(object.geometry)) {
            object.geometry.dispose();
            disposedGeometries.add(object.geometry);
          }
        }
        if (object instanceof THREE.Mesh || object instanceof THREE.LineSegments || object instanceof THREE.Sprite) {
          const objectMaterials = Array.isArray(object.material) ? object.material : [object.material];
          objectMaterials.forEach((material) => {
            if (material instanceof THREE.SpriteMaterial && material.map) material.map.dispose();
            if (!disposedMaterials.has(material)) {
              material.dispose();
              disposedMaterials.add(material);
            }
          });
        }
      });
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [valuesKey]);

  useEffect(() => {
    redrawRef.current();
  }, [stateKey]);

  useEffect(() => {
    const camera = cameraRef.current;
    const controls = controlsRef.current;
    if (resetVersion && camera && controls) controls.reset();
  }, [resetVersion]);

  return (
    <div className="array-scene-wrap">
      <div className="array-scene-host" ref={hostRef} aria-busy={!ready}>
        {!ready && <div className="array-scene-loading"><span className="status-dot" aria-hidden="true" /> Preparing the 3D trace</div>}
      </div>
      {ready && <div className="scene-controls-hint" aria-hidden="true">Drag to orbit · scroll to zoom</div>}
      {ready && <button type="button" className="scene-reset-camera" onClick={() => setResetVersion((value) => value + 1)}><RotateCcw size={12} aria-hidden="true" /> Reset camera</button>}
      <ol className="sr-only" aria-label="Array values and current pointer positions">
        {values.map((value, index) => {
          const isMid = state.mid === index;
          const elementState = state.element_states?.[index];
          const pointers = [state.low === index && 'low', isMid && 'mid', state.high === index && 'high'].filter(Boolean).join(', ');
          return <li key={`${index}-${String(value)}`}>Index {index}: {String(value)}{pointers ? `, ${pointers} pointer` : ''}{elementState === 'discarded' ? ', eliminated' : ''}{elementState === 'found' ? ', found' : ''}</li>;
        })}
      </ol>
    </div>
  );
}

function numericValue(value: unknown): number | null {
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

function colorDistance(first: THREE.Color, second: THREE.Color): number {
  return Math.abs(first.r - second.r) + Math.abs(first.g - second.g) + Math.abs(first.b - second.b);
}
