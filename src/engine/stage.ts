import { NeutralToneMapping, PerspectiveCamera, Raycaster, Scene, Vector2, Vector3, WebGLRenderer } from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { passGestures, SLACK } from './gestures';
import { spreadLabels, type Box, type Insets, type Placed as Label } from './labels';
import { clipOf, limitsOf, type Limits } from './limits';
import { Maquette, type Source, type Touch } from './maquette';
import { ruleFor } from './ruler';
import { BACKDROP, EXPOSURE, presenceOf } from './sky';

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

export interface Show extends Source {
  view: Shot;
  /** Dónde está el disco. Si no cambia de una versión a otra, se comparan sin mover la cámara. */
  ground: string;
  /** Metros desde los que se mira la pieza que se ve más de cerca. */
  nearest: number;
  /** En qué parada empieza el mar. */
  tide: number;
}

export interface StageOptions {
  onReady: () => void;
  onError: (error: unknown) => void;
  /** El navegador soltó la tarjeta gráfica. Si la devuelve, la maqueta se carga otra vez y avisa con `onReady`. */
  onStop: () => void;
  /** Se tocó una pieza, o el vacío. */
  onTouch: (touch: Touch | null) => void;
}

interface Flight {
  from: Shot;
  to: Shot;
  start: number;
  duration: number;
  /** Sale de dentro de algo que acaba de volverse sólido: en el camino lo atraviesa. */
  leaving?: boolean;
}

type Marker = StageMarker & Label;

const FOV = 40;
const HALF_VIEW = Math.tan((FOV * Math.PI) / 360);
/** Proporción de la pantalla para la que se pensaron los encuadres. */
const WIDE = 1.1;
/** Lo más que baja la cámara, en grados sobre el horizonte, si se mira algo a ras de suelo. */
const LOWEST = 4;
/** Hasta cuántas veces su vista propia se considera que una pieza ya está cerca. */
const NEAR_ENOUGH = 1.5;
/** Desde cuántas veces su vista propia se quita la marca de una pieza menor, como en un mapa. */
const TOO_FAR = 5;
/** Milisegundos que sigue encendida la pieza elegida al llegar a ella, y cuánto le queda después. */
const SPOT = { time: 1600, rest: 0.12 };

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
  private limits: Limits = limitsOf({ radius: 1000, reach: 1000, low: 0, high: 0, ground: 0 });
  private ground = '';
  private turn = 0;
  /** Lo último que se pidió: si se pierde la tarjeta gráfica, hay que cargarlo otra vez. */
  private wanted: Show | null = null;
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
  private tideGoal = 0;
  private ruler: HTMLElement | null = null;
  private rule = '';
  private picked: string | null = null;
  private pickedAt = 0;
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
    this.renderer.setClearColor(BACKDROP);
    this.renderer.toneMapping = NeutralToneMapping;
    this.renderer.toneMappingExposure = EXPOSURE;

    this.controls = new OrbitControls(this.camera, canvas);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.07;
    this.controls.zoomSpeed = 0.8;
    this.controls.minPolarAngle = radians(2);
    this.controls.addEventListener('start', () => (this.flight = null));
    this.controls.addEventListener('change', this.invalidate);
    this.listen();

    this.observer = new ResizeObserver(() => this.resize());
    this.observer.observe(canvas.parentElement ?? canvas);
    this.resize();
  }

  /** Carga una versión. Si ocupa el mismo sitio que la anterior, la cámara se queda donde está para poder compararlas. */
  async show(show: Show) {
    const { view, ground, nearest, tide, ...source } = show;
    const turn = ++this.turn;
    this.wanted = show;
    let next: Maquette | null = null;
    try {
      next = await Maquette.load(this.renderer, source);
      if (turn !== this.turn || this.disposed) return next.dispose();
      next.tide = this.tideGoal = tide;
      next.split = this.splitGoal;
      // Se prepara todo antes de enseñarla: mientras tanto se sigue viendo la anterior.
      await this.renderer.compileAsync(next.root, this.camera, this.scene);
      if (turn !== this.turn || this.disposed) return next.dispose();
      const stay = this.maquette !== null && ground === this.ground;
      if (this.maquette) {
        this.scene.remove(this.maquette.root);
        this.maquette.dispose();
      }
      this.scene.add(next.root);
      this.maquette = next;
      this.ground = ground;
      this.limit(limitsOf(next.extent, nearest));
      if (!stay) {
        const [azimuth, height, distance] = view.from;
        this.place(reducedMotion() ? view : { at: view.at, from: [azimuth - 26, height + 14, distance * 1.35] });
        this.flyTo(view, 2600);
      }
      this.stale = true;
      this.invalidate();
      this.options.onReady();
    } catch (error) {
      if (next && next !== this.maquette) next.dispose();
      if (turn === this.turn && !this.disposed) this.options.onError(error);
    }
  }

  /** Ajusta la cámara al tamaño de la maqueta. */
  private limit(limits: Limits) {
    this.limits = limits;
    this.controls.minDistance = limits.closest;
    this.controls.cursor.set(0, limits.middle, 0);
    this.controls.maxTargetRadius = limits.roam;
    this.controls.screenSpacePanning = limits.climb;
    this.frameCamera();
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

  /** La parada del mar más cercana en la que se ve esa pieza. */
  stopFor(piece: string, height: number, now: number): number {
    return this.maquette?.stopFor(piece, height, now) ?? now;
  }

  /** Lleva el mar a esa parada, o entre dos, poco a poco. */
  setTide(position: number) {
    this.tideGoal = position;
    this.invalidate();
  }

  /** La barra de escala. Su largo y su texto siguen a la cámara. */
  setRuler(element: HTMLElement | null) {
    this.ruler = element;
    this.rule = '';
    this.stale = true;
    this.invalidate();
  }

  setSplit(on: boolean) {
    this.splitGoal = on ? 1 : 0;
    if (!on) this.leave();
    this.invalidate();
  }

  /** Con lo supuesto separado se puede entrar en ello. Al volver a juntarlo se sale poco a poco, no de un salto. */
  private leave() {
    const heights = this.maquette?.heights;
    if (!heights || this.splitGoal === this.maquette!.split) return;
    heights.apart = false;
    const { position } = this.camera;
    const free = heights.escape(position, this.controls.target, this.limits.gap);
    if (!free || position.distanceTo(this.point.copy(free)) < this.limits.gap * 4) return;
    this.flyTo(this.whereAmI(this.point), 900);
    if (this.flight) this.flight.leaving = true;
  }

  select(piece: string | null) {
    if (piece !== this.picked) this.pickedAt = performance.now();
    this.picked = piece;
    this.invalidate();
  }

  flyTo(shot: Shot, duration?: number) {
    const from = this.whereAmI();
    const to: Shot = { at: shot.at, from: [...this.clear(shot).from] };
    if (reducedMotion()) {
      this.flight = null;
      this.place(to);
      return;
    }
    let turn = to.from[0] - from.from[0];
    turn -= Math.round(turn / 360) * 360;
    const way = Math.hypot(...to.at.map((value, i) => value - from.at[i])) / this.limits.pace + Math.abs(turn) / 120 + Math.abs(Math.log(to.from[2] / from.from[2])) / 2;
    this.flight = {
      from,
      to: { at: to.at, from: [from.from[0] + turn, to.from[1], to.from[2]] },
      start: performance.now(),
      duration: duration ?? 700 + 1100 * Math.min(1, way),
    };
    this.invalidate();
  }

  /** En un teléfono se mira desde más lejos, y algo puede quedar en medio: entonces se acerca hasta que deja de tapar. */
  private clear(shot: Shot): Shot {
    const [azimuth, height, distance] = shot.from;
    const stretch = this.stretch();
    const heights = this.maquette?.heights;
    if (!heights || stretch < 1.05) return shot;
    const at = new Vector3(...shot.at);
    const way = new Vector3(Math.sin(radians(azimuth)) * Math.cos(radians(height)), Math.sin(radians(height)), -Math.cos(radians(azimuth)) * Math.cos(radians(height)));
    const nearest = Math.max(distance * 0.8, this.controls.minDistance);
    for (let far = distance * stretch; far >= nearest; far *= 0.93) {
      if (!heights.hides(at, way.clone().multiplyScalar(far).add(at))) return { at: shot.at, from: [azimuth, height, far / stretch] };
    }
    return shot;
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
    this.flyTo(height < this.lowest(y, away) ? view : { at: [x, y, z], from: [degrees(Math.atan2(dx, -dz)), height, view.from[2]] });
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
        if (!this.disposed) this.options.onStop();
      },
      { signal },
    );
    canvas.addEventListener(
      'webglcontextrestored',
      () => {
        // Las imágenes ya no están en la memoria. La cámara y el mar se quedan donde estaban.
        if (this.wanted && !this.disposed) void this.show({ ...this.wanted, tide: this.tideGoal });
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
    const lowest = this.lowest(at[1], from[2] * this.stretch());
    this.flyTo({ at, from: [from[0] + move[0], clamp(from[1] + move[1], lowest, 88), from[2] * move[2]] }, 320);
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
    if (straight && !maquette.isBackdrop(straight.piece)) return straight;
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
    this.controls.maxDistance = (this.limits.whole * height) / (HALF_VIEW * Math.min(w, h));
  }

  /** El encuadre desde donde está la cámara, o desde otro punto. */
  private whereAmI(eye = this.camera.position): Shot {
    const { target } = this.controls;
    const { x, y, z } = this.point.copy(eye).sub(target);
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

  /** Lo más que puede bajar la cámara, en grados. Algo que está en alto se puede mirar desde abajo. */
  private lowest(height: number, distance: number): number {
    const above = Math.max(0, height - (this.maquette?.extent.ground ?? 0) - this.limits.gap * 4);
    return degrees(Math.asin(clamp(Math.sin(radians(LOWEST)) - above / distance, -0.94, 1)));
  }

  /** La cámara nunca se mete bajo el suelo ni dentro de una pirámide. */
  private keepOut() {
    const { position } = this.camera;
    const { target } = this.controls;
    const free = this.flight?.leaving ? null : this.maquette?.heights.escape(position, target, this.limits.gap);
    if (!free) return;
    position.copy(free);
    this.camera.lookAt(target);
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
    const changing = this.stepLooks(elapsed, now);
    const { target } = this.controls;
    this.controls.maxPolarAngle = radians(90 - this.lowest(target.y, this.camera.position.distanceTo(target)));
    const turning = !flying && this.controls.update();
    const clearing = this.stepAir(elapsed);
    const busy = flying || sliding || changing || turning || clearing;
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

  private stepLooks(elapsed: number, now: number): boolean {
    const { maquette } = this;
    if (!maquette) return false;
    const step = reducedMotion() ? 1 : elapsed * 2.2;
    const gap = this.splitGoal - maquette.split;
    if (gap !== 0) maquette.split = Math.abs(gap) <= step ? this.splitGoal : maquette.split + Math.sign(gap) * step;
    // La elegida se enciende para encontrarla y luego casi se apaga: teñida no se verían sus colores.
    if (this.flight) this.pickedAt = now;
    const glow = reducedMotion() ? 0.4 : now - this.pickedAt < SPOT.time ? 1 : SPOT.rest;
    const glowing = maquette.highlight(this.picked, glow, step * (glow === 1 ? 2 : 0.5));
    const rise = this.tideGoal - maquette.tide;
    if (rise !== 0) {
      // Una parada por segundo, más o menos, y más despacio al llegar.
      const pace = reducedMotion() ? Infinity : elapsed * clamp(Math.abs(rise) * 3, 0.15, 1.6);
      maquette.tide = Math.abs(rise) <= pace ? this.tideGoal : maquette.tide + Math.sign(rise) * pace;
    }
    return gap !== 0 || glowing || rise !== 0;
  }

  /** El cielo aparece al bajar y acercarse, y va siempre un poco por detrás de la cámara: así nunca da saltos. */
  private stepAir(elapsed: number): boolean {
    const { maquette } = this;
    if (!maquette) return false;
    const { from: [, height, distance] } = this.whereAmI();
    // Al separar se oscurece un poco: lo translúcido no se vería contra un cielo claro.
    const goal = presenceOf(height, distance / maquette.extent.radius) * (1 - 0.6 * maquette.split);
    const gap = goal - maquette.air;
    if (gap === 0) return false;
    const last = Math.abs(gap) < 0.002 || reducedMotion();
    maquette.air = last ? goal : maquette.air + gap * (1 - Math.exp(-elapsed * 5));
    return !last;
  }

  private draw() {
    const { maquette, camera } = this;
    this.keepOut();
    const { position } = camera;
    const distance = position.distanceTo(this.controls.target);
    if (maquette) {
      [camera.near, camera.far] = clipOf(position, distance, maquette.extent, this.limits.gap, () => maquette.heights.reach(position));
    }
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    maquette?.update(this.time, position, this.renderer.getPixelRatio(), 1 / this.stretch());
    this.renderer.render(this.scene, camera);
    this.placeMarkers();
    this.measure(distance);
  }

  /** La escala vale a la distancia de lo que se mira: más cerca o más lejos, las cosas se ven a otro tamaño. */
  private measure(distance: number) {
    if (!this.ruler || !this.maquette) return;
    const { width, text } = ruleFor((2 * HALF_VIEW * distance) / this.height);
    const rule = `${Math.round(width)} ${text}`;
    if (rule === this.rule) return;
    this.rule = rule;
    this.ruler.style.width = `${Math.round(width)}px`;
    this.ruler.textContent = text;
  }

  private placeMarkers() {
    const { maquette, camera, point } = this;
    const limit = TOO_FAR * this.stretch();
    const visible = this.markers.filter((marker) => {
      const height = maquette?.markerHeight(marker.piece, marker.at[1]) ?? null;
      point.set(marker.at[0], height ?? 0, marker.at[2]);
      const minor = !marker.main && marker.piece !== this.picked;
      const far = minor && camera.position.distanceTo(point) > marker.near * limit;
      const behind = height === null || (maquette?.heights.hides(point, camera.position) ?? true);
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
