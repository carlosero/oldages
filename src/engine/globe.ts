import {
  BufferAttribute,
  BufferGeometry,
  DataTexture,
  Matrix4,
  Mesh,
  PerspectiveCamera,
  Scene,
  ShaderMaterial,
  Vector3,
  WebGLRenderer,
} from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { passGestures } from './gestures';
import { spreadLabels, type Insets, type Placed as Label } from './labels';
import { MapStore, type TextureSet } from './maps';
import { deepName, iceName, momentAt, needsAt, NOW, type Manifest, type Moment, type Pair } from './moment';
import { fragmentShader, vertexShader } from './shaders';

export type { Insets };

export interface Target {
  lat: number;
  lon: number;
  zoom: number;
}

export interface Marker {
  lat: number;
  lon: number;
  element: HTMLElement;
  /** Nombre que acompaña al punto. Se esconde si taparía a otro más importante. */
  label: HTMLElement | null;
  main: boolean;
  /** Qué hacer si alguien se acerca del todo a este punto: entrar en su maqueta. */
  dive?: () => void;
}

type Placed = Marker & Label;

interface Flight {
  from: Target;
  to: Target;
  start: number;
  duration: number;
  dip: number;
}

export interface GlobeOptions {
  base: string;
  start: Target;
  onManifest: (manifest: Manifest) => void;
  onReady: () => void;
  onError: (error: unknown) => void;
}

const FOV = 35;
const MIN_ZOOM = 0.55;
const MAX_ZOOM = 5;
/** A cuántos grados del centro de la vista tiene que estar un lugar para entrar en él al acercarse del todo. */
const DIVE = 4;
/** Parte del hueco libre que ocupa el planeta con zoom 1. */
const FILL = 0.88;
const HALF_VIEW = Math.tan((FOV * Math.PI) / 360);

const radians = (degrees: number) => (degrees * Math.PI) / 180;
const degrees = (value: number) => (value * 180) / Math.PI;
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
const reducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

export function toPoint(lat: number, lon: number, radius = 1, out = new Vector3()): Vector3 {
  const flat = Math.cos(radians(lat)) * radius;
  return out.set(flat * Math.sin(radians(lon)), Math.sin(radians(lat)) * radius, flat * Math.cos(radians(lon)));
}

/** El planeta: carga los mapas de cada fecha, los dibuja y mueve la cámara. */
export class Globe {
  private readonly renderer: WebGLRenderer;
  private readonly scene = new Scene();
  private readonly camera = new PerspectiveCamera(FOV, 1, 0.05, 40);
  private readonly controls: OrbitControls;
  private readonly material: ShaderMaterial;
  private readonly observer: ResizeObserver;
  private readonly listeners = new AbortController();
  private readonly unproject = new Matrix4();
  private readonly point = new Vector3();

  private maps: MapStore | null = null;
  private manifest: Manifest | null = null;
  private years = 0;
  private goalYears = 0;
  private markers: Placed[] = [];

  private width = 1;
  private height = 1;
  private insets: Insets = { top: 0, right: 0, bottom: 0, left: 0 };
  private shift = { x: 0, y: 0, radius: 1 };
  private zoom: number;
  private flight: Flight | null = null;
  private mythTarget = 0;
  private frame = 0;
  private last = 0;
  private slowFrames = 0;
  private dived = false;
  private disposed = false;

  constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly options: GlobeOptions,
  ) {
    this.renderer = new WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));

    const empty = new DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1);
    empty.needsUpdate = true;
    const maps = ['reliefA', 'reliefB', 'moistureA', 'moistureB', 'seaA', 'seaB', 'topA', 'topB', 'iceA', 'iceB'];
    const numbers = { reliefMix: 0, moistureMix: 0, iceMix: 0, iceAmount: 0, equator: 27, pole: -24, plants: 1 };
    const looks = { myth: 0, todayCoast: 1, relief: 20, ready: 0 };
    this.material = new ShaderMaterial({
      vertexShader,
      fragmentShader,
      depthTest: false,
      depthWrite: false,
      uniforms: {
        ...Object.fromEntries(maps.map((name) => [name, { value: empty }])),
        ...Object.fromEntries(Object.entries({ ...numbers, ...looks }).map(([name, value]) => [name, { value }])),
        unproject: { value: this.unproject },
        sun: { value: new Vector3(0, 0, 1) },
      },
    });

    // Un triángulo que cubre toda la pantalla; la esfera la calcula el sombreador.
    const cover = new BufferGeometry();
    cover.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    const mesh = new Mesh(cover, this.material);
    mesh.frustumCulled = false;
    this.scene.add(mesh);

    this.zoom = options.start.zoom;
    this.controls = new OrbitControls(this.camera, canvas);
    this.controls.enablePan = false;
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.07;
    this.controls.zoomSpeed = 0.7;
    this.controls.minPolarAngle = 0.06;
    this.controls.maxPolarAngle = Math.PI - 0.06;
    this.controls.addEventListener('start', () => (this.flight = null));
    this.controls.addEventListener('change', this.invalidate);
    if (canvas.parentElement) passGestures(canvas.parentElement, canvas, this.listeners.signal);
    // Al recuperar la tarjeta gráfica queda en negro hasta que se dibuja otra vez.
    canvas.addEventListener('webglcontextrestored', this.invalidate, { signal: this.listeners.signal });

    this.observer = new ResizeObserver(() => this.resize());
    this.observer.observe(canvas.parentElement ?? canvas);
    this.resize();
    this.place(options.start);
    void this.load();
  }

  /** Años antes del 2000. Si está de viaje, goal es a dónde va: solo se piden esos mapas. */
  setYears(years: number, goal = years) {
    this.years = years;
    this.goalYears = goal;
    this.applyMoment();
  }

  setMyth(on: boolean) {
    this.mythTarget = on ? 1 : 0;
    this.invalidate();
  }

  /** Espacio que ocupan los paneles: el planeta se centra en lo que queda libre. */
  setInsets(insets: Insets, atOnce = false) {
    this.insets = insets;
    if (atOnce) {
      this.shift = this.goal();
      this.frameCamera();
    }
    this.invalidate();
  }

  setMarkers(markers: Marker[]) {
    this.markers = markers.map((marker) => ({ ...marker, x: 0, y: 0, width: marker.label?.offsetWidth ?? 0 }));
    this.invalidate();
  }

  flyTo(target: Target) {
    const from = this.whereAmI();
    let turn = target.lon - from.lon;
    turn -= Math.round(turn / 360) * 360;
    const to = { lat: target.lat, lon: from.lon + turn, zoom: target.zoom };
    if (reducedMotion()) {
      this.flight = null;
      this.place(to);
      return;
    }
    const distance = Math.hypot(to.lat - from.lat, turn) / 180;
    this.flight = {
      from,
      to,
      start: performance.now(),
      duration: 900 + 1100 * Math.min(1, distance),
      dip: Math.min(0.45, distance * 0.7),
    };
    this.invalidate();
  }

  /** Se aleja hasta ver el planeta entero, sin girarlo. */
  stepBack() {
    if (this.zoom > 1.05) this.flyTo({ ...this.whereAmI(), zoom: 1 });
  }

  dispose() {
    this.disposed = true;
    cancelAnimationFrame(this.frame);
    this.listeners.abort();
    this.observer.disconnect();
    this.controls.dispose();
    this.maps?.dispose();
    this.material.dispose();
    this.renderer.dispose();
  }

  private async load() {
    try {
      const { base } = this.options;
      const manifest = await MapStore.manifest(base);
      if (this.disposed) return;
      this.manifest = manifest;
      this.maps = new MapStore(base, manifest.version, () => this.applyMoment());
      this.maps.pin('now/2k', 'now/4k', iceName(0));
      this.options.onManifest(manifest);
      this.applyMoment();

      const connection = (navigator as { connection?: { saveData?: boolean } }).connection;
      if (connection?.saveData) return;
      const sharp = matchMedia('(min-width: 900px)').matches && this.renderer.capabilities.maxTextureSize >= 4096;
      this.maps.prefetch([
        iceName(0),
        ...(sharp ? ['now/4k'] : []),
        ...manifest.ice.map((epoch) => iceName(epoch.years)),
        // Uno de cada diez basta para que arrastrar por el pasado remoto muestre algo al instante.
        ...manifest.deep.filter((epoch) => epoch.age % 50 === 0 || epoch.age === 5).map((epoch) => deepName(epoch.age)),
      ]);
    } catch (error) {
      this.options.onError(error);
    }
  }

  /** «now» es el relieve de hoy: el detallado si ya llegó, o el ligero. */
  private resolve = (names: string[]) => names.map((name) => (name === NOW ? 'now/2k' : name));

  private available = (name: string) =>
    name === NOW ? this.maps!.has('now/4k') || this.maps!.has('now/2k') : this.maps!.has(name);

  private set(name: string): TextureSet {
    if (name === NOW) return this.maps!.get('now/4k') ?? this.maps!.get('now/2k')!;
    return this.maps!.get(name)!;
  }

  private applyMoment() {
    if (!this.maps || !this.manifest) return;
    this.maps.want(this.resolve(needsAt(this.goalYears, this.manifest)));
    const moment = momentAt(this.years, this.manifest, this.available);
    if (!moment) return;
    this.useMoment(moment);
    if (this.uniform('ready') === 0) {
      this.assign('ready', 0.001);
      this.options.onReady();
    }
    this.invalidate();
  }

  private useMoment(moment: Moment) {
    this.usePair(moment.relief, { relief: 'relief' });
    this.usePair(moment.moisture, { moisture: 'moisture' });
    if (moment.ice) this.usePair(moment.ice, { sea: 'sea', surface: 'top', ice: 'ice' });
    this.assign('reliefMix', moment.relief.mix);
    this.assign('moistureMix', moment.moisture.mix);
    this.assign('iceMix', moment.ice?.mix ?? 0);
    this.assign('iceAmount', moment.iceAmount);
    this.assign('equator', moment.equator);
    this.assign('pole', moment.pole);
    this.assign('plants', moment.plants);
  }

  private usePair(pair: Pair, planes: Record<string, string>) {
    const from = this.set(pair.from);
    const to = this.set(pair.to);
    for (const [plane, name] of Object.entries(planes)) {
      this.assign(`${name}A`, from[plane]);
      this.assign(`${name}B`, to[plane]);
    }
  }

  private uniform = (name: string) => this.material.uniforms[name].value;
  private assign(name: string, value: unknown) {
    this.material.uniforms[name].value = value;
  }

  private resize() {
    const box = this.canvas.parentElement ?? this.canvas;
    this.width = Math.max(1, box.clientWidth);
    this.height = Math.max(1, box.clientHeight);
    this.renderer.setSize(this.width, this.height, false);
    this.camera.aspect = this.width / this.height;
    this.shift = this.goal();
    this.frameCamera();
    this.invalidate();
  }

  /** Centro y radio (en píxeles) que debería tener el planeta con zoom 1. */
  private goal() {
    const { top, right, bottom, left } = this.insets;
    const free = { w: Math.max(80, this.width - left - right), h: Math.max(80, this.height - top - bottom) };
    return {
      x: left + free.w / 2 - this.width / 2,
      y: top + free.h / 2 - this.height / 2,
      radius: (Math.min(free.w, free.h) / 2) * FILL,
    };
  }

  /** Distancia a la que el planeta se ve con ese zoom. */
  private distance(zoom: number) {
    return Math.hypot(1, this.height / 2 / (HALF_VIEW * this.shift.radius * zoom));
  }

  private zoomAt(distance: number) {
    return this.height / 2 / (HALF_VIEW * this.shift.radius * Math.sqrt(Math.max(distance * distance - 1, 1e-6)));
  }

  private frameCamera() {
    const { width, height, shift } = this;
    this.camera.setViewOffset(width, height, -shift.x, -shift.y, width, height);
    this.controls.minDistance = this.distance(MAX_ZOOM);
    this.controls.maxDistance = this.distance(MIN_ZOOM);
    this.camera.position.setLength(this.distance(this.zoom));
  }

  private whereAmI(): Target {
    const { x, y, z } = this.camera.position;
    const length = this.camera.position.length();
    return { lat: degrees(Math.asin(y / length)), lon: degrees(Math.atan2(x, z)), zoom: this.zoom };
  }

  private place({ lat, lon, zoom }: Target) {
    this.zoom = Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, zoom));
    toPoint(Math.max(-86, Math.min(86, lat)), lon, this.distance(this.zoom), this.camera.position);
    this.camera.lookAt(0, 0, 0);
    this.invalidate();
  }

  private invalidate = () => {
    if (!this.frame && !this.disposed) this.frame = requestAnimationFrame(this.tick);
  };

  private tick = (now: number) => {
    this.frame = 0;
    const elapsed = this.last ? Math.min((now - this.last) / 1000, 0.1) : 1 / 60;
    const flying = this.stepFlight(now);
    const sliding = this.stepShift(elapsed);
    const dimming = this.stepLooks(elapsed);

    // Girar siempre mueve el suelo lo mismo que el dedo, de cerca o de lejos.
    this.controls.rotateSpeed = Math.min(1, (this.camera.position.length() - 1) * 0.42);
    const turning = !flying && this.controls.update();
    this.zoom = this.zoomAt(this.camera.position.length());
    if (!flying) this.checkDive();

    this.draw();
    const busy = flying || sliding || dimming || turning;
    this.watchSpeed(busy && this.last ? now - this.last : 0);
    this.last = busy ? now : 0;
    if (busy) this.invalidate();
  };

  /** Acercarse hasta el tope sobre un lugar que se puede visitar es pedir entrar. */
  private checkDive() {
    if (this.zoom < MAX_ZOOM * 0.985) {
      this.dived = false;
      return;
    }
    if (this.dived) return;
    this.dived = true;
    const from = this.point.copy(this.camera.position).normalize();
    const [target] = this.markers
      .filter((marker) => marker.dive)
      .map((marker) => ({ marker, away: degrees(from.angleTo(toPoint(marker.lat, marker.lon))) }))
      .filter(({ away }) => away < DIVE)
      .toSorted((a, b) => a.away - b.away);
    target?.marker.dive!();
  }

  private stepFlight(now: number): boolean {
    if (!this.flight) return false;
    const { from, to, start, duration, dip } = this.flight;
    const t = Math.min(1, Math.max(0, (now - start) / duration));
    const e = ease(t);
    const zoom = Math.exp(lerp(Math.log(from.zoom), Math.log(to.zoom), e)) * (1 - dip * Math.sin(Math.PI * e));
    this.place({ lat: lerp(from.lat, to.lat, e), lon: lerp(from.lon, to.lon, e), zoom });
    if (t === 1) this.flight = null;
    return true;
  }

  private stepShift(elapsed: number): boolean {
    const goal = this.goal();
    const gap = Math.abs(goal.x - this.shift.x) + Math.abs(goal.y - this.shift.y) + Math.abs(goal.radius - this.shift.radius);
    if (gap === 0) return false;
    const step = gap < 0.5 || reducedMotion() ? 1 : 1 - Math.exp(-elapsed * 7);
    this.shift = {
      x: lerp(this.shift.x, goal.x, step),
      y: lerp(this.shift.y, goal.y, step),
      radius: lerp(this.shift.radius, goal.radius, step),
    };
    this.frameCamera();
    return step < 1;
  }

  private stepLooks(elapsed: number): boolean {
    let busy = false;
    const approach = (name: string, target: number, speed: number) => {
      const value = this.uniform(name) as number;
      if (value === target) return;
      const step = reducedMotion() ? 1 : elapsed * speed;
      const next = Math.abs(target - value) <= step ? target : value + Math.sign(target - value) * step;
      this.assign(name, next);
      if (next !== target) busy = true;
    };
    approach('myth', this.mythTarget, 1.4);
    if (this.uniform('ready') > 0) approach('ready', 1, 1.3);
    return busy;
  }

  private draw() {
    this.camera.updateMatrixWorld();
    this.unproject.multiplyMatrices(this.camera.matrixWorld, this.camera.projectionMatrixInverse);
    // El sol acompaña a la cámara, desde arriba a la izquierda, para que siempre haya relieve que ver.
    this.uniform('sun').set(-0.52, 0.42, 0.74).normalize().applyQuaternion(this.camera.quaternion);
    this.assign('relief', Math.max(9, 26 / Math.sqrt(Math.max(this.zoom, 0.6))));
    this.renderer.render(this.scene, this.camera);
    this.placeMarkers();
  }

  private placeMarkers() {
    const visible = this.markers.filter((marker) => {
      toPoint(marker.lat, marker.lon, 1, this.point);
      const hidden = this.point.dot(this.camera.position) < 1.03;
      marker.element.toggleAttribute('data-hidden', hidden);
      if (hidden) return false;
      this.point.project(this.camera);
      marker.x = ((this.point.x + 1) / 2) * this.width;
      marker.y = ((1 - this.point.y) / 2) * this.height;
      marker.element.style.transform = `translate3d(${marker.x.toFixed(1)}px, ${marker.y.toFixed(1)}px, 0)`;
      return true;
    });

    spreadLabels(visible, this.width, this.insets);
  }

  /** Si el aparato no da abasto, baja la resolución antes que la fluidez. */
  private watchSpeed(milliseconds: number) {
    if (!milliseconds || milliseconds > 400) return;
    this.slowFrames = milliseconds > 30 ? this.slowFrames + 1 : Math.max(0, this.slowFrames - 0.5);
    const ratio = this.renderer.getPixelRatio();
    if (this.slowFrames < 24 || ratio <= 0.8) return;
    this.slowFrames = 0;
    this.renderer.setPixelRatio(Math.max(0.8, ratio * 0.78));
    this.renderer.setSize(this.width, this.height, false);
  }
}
