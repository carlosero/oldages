import { NeutralToneMapping, PerspectiveCamera, Raycaster, Scene, Vector2, Vector3, WebGLRenderer } from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { passGestures, SLACK } from './gestures';
import { spreadLabels, type Box, type Insets, type Placed as Label } from './labels';
import { BACKDROP, Maquette, type PieceLook, type Touch } from './maquette';

export type { Touch };

/** Un punto de la maqueta: metros hacia el este, altura y metros hacia el sur, desde su centro. */
export type Point = readonly [number, number, number];

/** Un encuadre: qué se mira y desde dónde (rumbo desde el norte, altura en grados y distancia en metros). */
export interface Shot {
  at: Point;
  from: readonly [azimuth: number, height: number, distance: number];
}

export interface StageMarker {
  piece: string;
  at: Point;
  /** A qué distancia se mira la pieza de cerca. */
  near: number;
  element: HTMLElement;
  label: HTMLElement | null;
  main: boolean;
}

export interface Show {
  base: string;
  file: string;
  version: string;
  looks: PieceLook[];
  view: Shot;
}

export interface StageOptions {
  onReady: () => void;
  onError: (error: unknown) => void;
  /** Se tocó una pieza, o el vacío. */
  onTouch: (touch: Touch | null) => void;
}

interface Flight {
  from: Shot;
  to: Shot;
  start: number;
  duration: number;
}

type Marker = StageMarker & Label;

const FOV = 40;
const HALF_VIEW = Math.tan((FOV * Math.PI) / 360);
const RADIUS = 1200;
/** Proporción de la pantalla para la que se pensaron los encuadres. */
const WIDE = 1.1;
/** Lo más que baja la cámara, en grados sobre el horizonte. */
const LOWEST = 4;
/** Hasta cuántas veces su vista propia se considera que una pieza ya está cerca. */
const NEAR_ENOUGH = 1.5;
/** Desde cuántas veces su vista propia se quita la marca de una pieza menor, como en un mapa. */
const TOO_FAR = 5;

const radians = (degrees: number) => (degrees * Math.PI) / 180;
const degrees = (value: number) => (value * 180) / Math.PI;
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const clamp = (value: number, low: number, high: number) => Math.min(high, Math.max(low, value));
const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
const reducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

/** El escenario: la cámara, los gestos y las marcas alrededor de la maqueta. */
export class Stage {
  private readonly renderer: WebGLRenderer;
  private readonly scene = new Scene();
  private readonly camera = new PerspectiveCamera(FOV, 1, 2, 9000);
  private readonly controls: OrbitControls;
  private readonly observer: ResizeObserver;
  private readonly ray = new Raycaster();
  private readonly point = new Vector3();
  private readonly listeners = new AbortController();

  private maquette: Maquette | null = null;
  private turn = 0;
  private markers: Marker[] = [];
  private buttons: Element[] = [];
  private blocked: Box[] = [];
  private width = 1;
  private height = 1;
  private insets: Insets = { top: 0, right: 0, bottom: 0, left: 0 };
  private shift = { x: 0, y: 0 };
  private flight: Flight | null = null;
  private press: { id: number; x: number; y: number; at: number } | null = null;
  private splitGoal = 0;
  private picked: string | null = null;
  private frame = 0;
  private last = 0;
  private drawn = 0;
  private time = 0;
  private slowFrames = 0;
  private stale = true;
  private disposed = false;

  constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly options: StageOptions,
  ) {
    this.renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.renderer.setClearColor('#070a0c');
    this.renderer.toneMapping = NeutralToneMapping;
    this.renderer.toneMappingExposure = 1.08;

    this.controls = new OrbitControls(this.camera, canvas);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.07;
    this.controls.zoomSpeed = 0.8;
    this.controls.screenSpacePanning = false;
    this.controls.minDistance = 70;
    this.controls.minPolarAngle = radians(2);
    this.controls.maxPolarAngle = radians(90 - LOWEST);
    this.controls.cursor.set(0, 20, 0);
    this.controls.maxTargetRadius = RADIUS;
    this.controls.addEventListener('start', () => (this.flight = null));
    this.controls.addEventListener('change', this.invalidate);
    this.listen();

    this.observer = new ResizeObserver(() => this.resize());
    this.observer.observe(canvas.parentElement ?? canvas);
    this.resize();
  }

  /** Carga una versión. Si ya había otra, la cámara se queda donde está para poder compararlas. */
  async show({ base, file, version, looks, view }: Show) {
    const turn = ++this.turn;
    try {
      const next = await Maquette.load(base, file, version, looks);
      if (turn !== this.turn || this.disposed) return next.dispose();
      const first = !this.maquette;
      if (first) this.place(view);
      this.scene.add(next.root);
      if (this.maquette) this.maquette.root.visible = false;
      await this.renderer.compileAsync(this.scene, this.camera);
      if (turn !== this.turn || this.disposed) return next.dispose();
      if (this.maquette) {
        this.scene.remove(this.maquette.root);
        this.maquette.dispose();
      }
      this.maquette = next;
      next.split = this.splitGoal;
      if (first && !reducedMotion()) {
        const [azimuth, height, distance] = view.from;
        this.place({ at: view.at, from: [azimuth - 26, height + 14, distance * 1.35] });
        this.flyTo(view, 2600);
      }
      this.stale = true;
      this.invalidate();
      this.options.onReady();
    } catch (error) {
      if (turn === this.turn && !this.disposed) this.options.onError(error);
    }
  }

  setInsets(insets: Insets, atOnce = false) {
    this.insets = insets;
    if (atOnce) this.shift = this.goal();
    this.frameCamera();
    this.stale = true;
    this.invalidate();
  }

  /** Las marcas y los botones que flotan sobre el dibujo, para que no se encimen. */
  setMarkers(markers: StageMarker[], buttons: Element[]) {
    this.markers = markers.map((marker) => ({ ...marker, x: 0, y: 0, width: marker.label?.offsetWidth ?? 0 }));
    this.buttons = buttons;
    this.measureButtons();
    this.stale = true;
    this.invalidate();
  }

  setSplit(on: boolean) {
    this.splitGoal = on ? 1 : 0;
    this.invalidate();
  }

  select(piece: string | null) {
    this.picked = piece;
    this.invalidate();
  }

  flyTo(shot: Shot, duration?: number) {
    const from = this.whereAmI();
    const to: Shot = { at: shot.at, from: [...shot.from] };
    if (reducedMotion()) {
      this.flight = null;
      this.place(to);
      return;
    }
    let turn = to.from[0] - from.from[0];
    turn -= Math.round(turn / 360) * 360;
    const way = Math.hypot(...to.at.map((value, i) => value - from.at[i])) / 900 + Math.abs(turn) / 120 + Math.abs(Math.log(to.from[2] / from.from[2])) / 2;
    this.flight = {
      from,
      to: { at: to.at, from: [from.from[0] + turn, to.from[1], to.from[2]] },
      start: performance.now(),
      duration: duration ?? 700 + 1100 * Math.min(1, way),
    };
    this.invalidate();
  }

  /**
   * Se acerca en línea recta a lo que se tocó, para que nada se ponga en medio. Si ya está cerca, no
   * se mueve: quien toca algo que tiene delante solo quiere leerlo.
   */
  approach({ x, y, z }: Vector3, view: Shot) {
    const { position } = this.camera;
    const [dx, dy, dz] = [position.x - x, position.y - y, position.z - z];
    const away = Math.hypot(dx, dy, dz);
    if (away < view.from[2] * this.stretch() * NEAR_ENOUGH) return;
    const height = degrees(Math.asin(dy / away));
    this.flyTo(height < LOWEST ? view : { at: [x, y, z], from: [degrees(Math.atan2(dx, -dz)), height, view.from[2]] });
  }

  dispose() {
    this.disposed = true;
    cancelAnimationFrame(this.frame);
    this.listeners.abort();
    this.observer.disconnect();
    this.controls.dispose();
    this.maquette?.dispose();
    this.renderer.dispose();
    // Libera la memoria de la gráfica ya: en un teléfono, el globo la necesita enseguida.
    this.renderer.forceContextLoss();
  }

  // --- Gestos -----------------------------------------------------------------------------------

  private listen() {
    const { canvas } = this;
    const { signal } = this.listeners;
    canvas.addEventListener(
      'pointerdown',
      ({ pointerId, clientX, clientY, isPrimary, button }) => {
        this.press = isPrimary && button === 0 ? { id: pointerId, x: clientX, y: clientY, at: performance.now() } : null;
      },
      { signal },
    );
    canvas.addEventListener(
      'pointerup',
      ({ pointerId, clientX, clientY, pointerType }) => {
        const { press } = this;
        this.press = null;
        if (!press || press.id !== pointerId || performance.now() - press.at > 500) return;
        if (Math.hypot(clientX - press.x, clientY - press.y) >= SLACK) return;
        const box = canvas.getBoundingClientRect();
        this.options.onTouch(this.touch(clientX - box.left, clientY - box.top, pointerType === 'mouse' ? 5 : 13));
      },
      { signal },
    );
    canvas.addEventListener('keydown', (event) => this.key(event), { signal });
    if (canvas.parentElement) passGestures(canvas.parentElement, canvas, signal);
    canvas.addEventListener(
      'webglcontextlost',
      () => {
        if (!this.disposed) this.options.onError(new Error('El navegador cerró el dibujo de la maqueta'));
      },
      { signal },
    );
  }

  private key(event: KeyboardEvent) {
    const moves: Record<string, [number, number, number]> = {
      ArrowLeft: [15, 0, 1],
      ArrowRight: [-15, 0, 1],
      ArrowUp: [0, 8, 1],
      ArrowDown: [0, -8, 1],
      '+': [0, 0, 0.75],
      '-': [0, 0, 1.33],
    };
    const move = moves[event.key];
    if (!move || event.ctrlKey || event.metaKey || event.altKey) return;
    event.preventDefault();
    const { at, from } = this.flight?.to ?? this.whereAmI();
    this.flyTo({ at, from: [from[0] + move[0], clamp(from[1] + move[1], LOWEST, 88), from[2] * move[2]] }, 320);
  }

  /** La pieza bajo el dedo. Alrededor se tantea un poco: la gente mide unos pocos píxeles. */
  private touch(x: number, y: number, reach: number): Touch | null {
    const { maquette, camera, ray } = this;
    if (!maquette) return null;
    const aim = (dx: number, dy: number) => {
      ray.setFromCamera(new Vector2(((x + dx) / this.width) * 2 - 1, 1 - ((y + dy) / this.height) * 2), camera);
      return ray;
    };
    const straight = maquette.touch(aim(0, 0));
    if (straight && !BACKDROP.has(straight.piece)) return straight;
    for (const size of [reach / 2, reach]) {
      for (let k = 0; k < 8; k++) {
        const near = maquette.touch(aim(Math.cos((k * Math.PI) / 4) * size, Math.sin((k * Math.PI) / 4) * size), false);
        if (near && !maquette.heights.hides(near.point, camera.position)) return near;
      }
    }
    return straight;
  }

  // --- Cámara -----------------------------------------------------------------------------------

  private resize() {
    const box = this.canvas.parentElement ?? this.canvas;
    this.width = Math.max(1, box.clientWidth);
    this.height = Math.max(1, box.clientHeight);
    this.renderer.setSize(this.width, this.height, false);
    this.camera.aspect = this.width / this.height;
    this.shift = this.goal();
    this.frameCamera();
    this.measureButtons();
    this.stale = true;
    this.invalidate();
  }

  private measureButtons() {
    this.blocked = this.buttons.map((button) => {
      const { left, top, right, bottom } = button.getBoundingClientRect();
      return [left - 4, top - 4, right + 4, bottom + 4];
    });
  }

  private free() {
    const { top, right, bottom, left } = this.insets;
    return { w: Math.max(80, this.width - left - right), h: Math.max(80, this.height - top - bottom) };
  }

  /** Centro, en píxeles, de lo que dejan libre los paneles. */
  private goal() {
    const { w, h } = this.free();
    return { x: this.insets.left + w / 2 - this.width / 2, y: this.insets.top + h / 2 - this.height / 2 };
  }

  /** Cuánto hay que alejarse de más para que un encuadre quepa en el hueco libre. */
  private stretch(): number {
    const { w, h } = this.free();
    return Math.max(this.height / h, (WIDE * this.height) / w);
  }

  private frameCamera() {
    const { width, height, shift } = this;
    const { w, h } = this.free();
    this.camera.setViewOffset(width, height, -shift.x, -shift.y, width, height);
    this.controls.maxDistance = (RADIUS * 1.12 * height) / (HALF_VIEW * Math.min(w, h));
  }

  private whereAmI(): Shot {
    const { target } = this.controls;
    const { x, y, z } = this.point.copy(this.camera.position).sub(target);
    const distance = Math.hypot(x, y, z);
    return {
      at: [target.x, target.y, target.z],
      from: [degrees(Math.atan2(x, -z)), degrees(Math.asin(y / distance)), distance / this.stretch()],
    };
  }

  private place({ at, from: [azimuth, height, distance] }: Shot) {
    const { target } = this.controls;
    target.set(...at);
    const far = clamp(distance * this.stretch(), this.controls.minDistance, this.controls.maxDistance);
    const flat = Math.cos(radians(height)) * far;
    this.camera.position.set(
      target.x + Math.sin(radians(azimuth)) * flat,
      target.y + Math.sin(radians(height)) * far,
      target.z - Math.cos(radians(azimuth)) * flat,
    );
    this.camera.lookAt(target);
    this.invalidate();
  }

  /** La cámara nunca se mete bajo el suelo ni dentro de una pirámide. */
  private keepAbove() {
    const { position } = this.camera;
    const floor = (this.maquette?.heights.at(position.x, position.z) ?? -Infinity) + 7;
    if (position.y >= floor) return;
    position.y = floor;
    this.camera.lookAt(this.controls.target);
  }

  // --- Cada cuadro ------------------------------------------------------------------------------

  private invalidate = () => {
    if (!this.frame && !this.disposed) this.frame = requestAnimationFrame(this.tick);
  };

  private tick = (now: number) => {
    this.frame = 0;
    const elapsed = this.last ? Math.min((now - this.last) / 1000, 0.1) : 1 / 60;
    const flying = this.stepFlight(now);
    const sliding = this.stepShift(elapsed);
    const changing = this.stepLooks(elapsed);
    const turning = !flying && this.controls.update();
    const busy = flying || sliding || changing || turning;
    const alive = this.maquette !== null && !reducedMotion();
    // Con la cámara quieta solo camina la gente: con la mitad de cuadros basta y gasta menos batería.
    if (busy || this.stale || now - this.drawn > 30) {
      if (alive) this.time += Math.min((now - (this.drawn || now)) / 1000, 0.1);
      this.draw();
      this.watchSpeed(busy && this.last ? now - this.last : 0);
      this.drawn = now;
      this.stale = false;
    }
    this.last = busy ? now : 0;
    if (busy || alive) this.invalidate();
  };

  private stepFlight(now: number): boolean {
    if (!this.flight) return false;
    const { from, to, start, duration } = this.flight;
    const t = clamp((now - start) / duration, 0, 1);
    const e = ease(t);
    this.place({
      at: [lerp(from.at[0], to.at[0], e), lerp(from.at[1], to.at[1], e), lerp(from.at[2], to.at[2], e)],
      from: [
        lerp(from.from[0], to.from[0], e),
        lerp(from.from[1], to.from[1], e),
        Math.exp(lerp(Math.log(from.from[2]), Math.log(to.from[2]), e)),
      ],
    });
    if (t === 1) this.flight = null;
    return true;
  }

  private stepShift(elapsed: number): boolean {
    const goal = this.goal();
    const gap = Math.abs(goal.x - this.shift.x) + Math.abs(goal.y - this.shift.y);
    if (gap === 0) return false;
    const step = gap < 0.5 || reducedMotion() ? 1 : 1 - Math.exp(-elapsed * 7);
    this.shift = { x: lerp(this.shift.x, goal.x, step), y: lerp(this.shift.y, goal.y, step) };
    this.frameCamera();
    return step < 1;
  }

  private stepLooks(elapsed: number): boolean {
    const { maquette } = this;
    if (!maquette) return false;
    const step = reducedMotion() ? 1 : elapsed * 2.2;
    const gap = this.splitGoal - maquette.split;
    if (gap !== 0) maquette.split = Math.abs(gap) <= step ? this.splitGoal : maquette.split + Math.sign(gap) * step;
    const glowing = maquette.highlight(this.picked, step * 2);
    return gap !== 0 || glowing;
  }

  private draw() {
    this.keepAbove();
    const far = this.camera.position.distanceTo(this.controls.target);
    this.camera.near = clamp(far * 0.02, 1.5, 60);
    this.camera.far = far + 3600;
    this.camera.updateProjectionMatrix();
    this.camera.updateMatrixWorld();
    this.maquette?.update(this.time);
    this.renderer.render(this.scene, this.camera);
    this.placeMarkers();
  }

  private placeMarkers() {
    const { maquette, camera, point } = this;
    const limit = TOO_FAR * this.stretch();
    const visible = this.markers.filter((marker) => {
      point.set(...marker.at);
      const minor = !marker.main && marker.piece !== this.picked;
      const far = minor && camera.position.distanceTo(point) > marker.near * limit;
      const behind = maquette?.heights.hides(point, camera.position) ?? true;
      point.project(camera);
      const x = ((point.x + 1) / 2) * this.width;
      const y = ((1 - point.y) / 2) * this.height;
      const covered = this.blocked.some(([left, top, right, bottom]) => x > left && x < right && y > top && y < bottom);
      const hidden = far || behind || covered || point.z > 1 || Math.abs(point.x) > 1.05 || Math.abs(point.y) > 1.05;
      marker.element.toggleAttribute('data-hidden', hidden);
      if (hidden) return false;
      Object.assign(marker, { x, y });
      marker.element.style.transform = `translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0)`;
      return true;
    });
    spreadLabels(visible, this.width, this.insets, this.blocked);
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
