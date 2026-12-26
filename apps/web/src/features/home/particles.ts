import { blocks, book, POINTS, ring, scattered, tree } from "./shapes";

export type ShapeName = "ring" | "book" | "blocks" | "tree";

export type Particles = {
  show: (shape: ShapeName) => void;
  setMoving: (moving: boolean) => void;
  /** The mouse or finger is here, in screen pixels. Null when it has left. */
  point: (at: { x: number; y: number } | null) => void;
  /** Turns the shape by a drag of this many pixels. */
  turn: (across: number, down: number) => void;
  dispose: () => void;
};

const VERTEX = `
  attribute vec3 before;
  attribute vec3 after;
  attribute vec4 trait;   // four random numbers for each point
  uniform float change;   // 0 is the old shape, 1 is the new one
  uniform float time;
  uniform vec2 spin;      // how much each shape turns like a wheel
  uniform vec2 scale;
  uniform float pixels;
  uniform vec2 turn;      // how far a drag has turned the shape
  uniform vec3 finger;    // where the mouse is, and how strongly it pushes
  varying vec4 color;

  vec3 turned(vec3 point, float wheel) {
    float a = time * 0.07 * wheel;
    point.xy = mat2(cos(a), sin(a), -sin(a), cos(a)) * point.xy;
    float b = sin(time * 0.35) * 0.3;
    point.xz = mat2(cos(b), sin(b), -sin(b), cos(b)) * point.xz;
    return point;
  }

  void main() {
    float t = smoothstep(trait.x * 0.45, trait.x * 0.45 + 0.55, change);
    vec3 point = mix(turned(before, spin.x), turned(after, spin.y), t);
    float flight = sin(t * 3.14159);
    point.xy += (trait.yz - 0.5) * flight * 0.55;
    point.xy += vec2(sin(time * 0.6 + trait.y * 40.0), cos(time * 0.5 + trait.z * 40.0)) * 0.006;
    point.xz = mat2(cos(turn.x), -sin(turn.x), sin(turn.x), cos(turn.x)) * point.xz;
    point.yz = mat2(cos(turn.y), sin(turn.y), -sin(turn.y), cos(turn.y)) * point.yz;
    float depth = 1.0 / (1.0 - point.z * 0.22);
    vec2 away = point.xy * depth - finger.xy;
    float push = finger.z * exp(-dot(away, away) * 20.0) * (0.12 + trait.y * 0.24);
    point.xy += normalize(away + 0.0001) * push;
    gl_Position = vec4(point.xy * depth * scale, 0.0, 1.0);
    gl_PointSize = (1.6 + trait.w * trait.w * 2.6) * depth * pixels;

    vec3 tint = vec3(0.012, 0.09, 0.086);                      // evergreen #031716
    if (trait.z > 0.93) tint = vec3(0.431, 0.541, 0.243);       // olive   #6E8A3E
    else if (trait.z > 0.52) tint = vec3(0.047, 0.588, 0.612);  // bright  #0C969C
    else if (trait.z > 0.4) tint = vec3(0.039, 0.439, 0.459);   // ocean   #0A7075
    float shine = 0.62 + 0.38 * sin(time * (0.6 + trait.y) + trait.x * 60.0);
    color = vec4(tint, shine);
  }
`;

const FRAGMENT = `
  precision mediump float;
  varying vec4 color;
  void main() {
    float edge = 1.0 - smoothstep(0.3, 0.5, distance(gl_PointCoord, vec2(0.5)));
    float alpha = color.a * edge;
    gl_FragColor = vec4(color.rgb * alpha, alpha);
  }
`;

const CHANGE_SECONDS = 2.2;
const OPENING_ZOOM = 2.6;

/** Draws the moving points. Returns nothing if this device cannot. */
export function createParticles(canvas: HTMLCanvasElement, still: boolean): Particles | undefined {
  const gl = canvas.getContext("webgl", { alpha: true, antialias: false, powerPreference: "low-power" });
  if (!gl) return undefined;

  const program = gl.createProgram();
  for (const [kind, source] of [
    [gl.VERTEX_SHADER, VERTEX],
    [gl.FRAGMENT_SHADER, FRAGMENT],
  ] as const) {
    const shader = gl.createShader(kind);
    if (!shader) return undefined;
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return undefined;
  gl.useProgram(program);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);

  const store = (data: Float32Array<ArrayBuffer>) => {
    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    return buffer;
  };
  const connect = (name: string, buffer: WebGLBuffer, size: number) => {
    const place = gl.getAttribLocation(program, name);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.enableVertexAttribArray(place);
    gl.vertexAttribPointer(place, size, gl.FLOAT, false, 0, 0);
  };
  const uniform = (name: string) => gl.getUniformLocation(program, name);

  const shapes = { ring: store(ring()), book: store(book()), blocks: store(blocks()), tree: store(tree()) };
  const start = store(scattered());
  const traits = store(Float32Array.from({ length: POINTS * 4 }, () => Math.random()));
  connect("trait", traits, 4);

  let shown: ShapeName = "ring";
  let change = still ? 1 : 0;
  let time = 0;
  let moving = !still;
  let onScreen = true;
  let frame = 0;
  let last = performance.now();
  let zoom = still ? 1 : OPENING_ZOOM;
  const fit = { x: 1, y: 1 };
  const turned = { x: 0, y: 0 };
  const speed = { x: 0, y: 0 };
  const finger = { x: 0, y: 0, push: 0, goal: 0 };

  function connectShapes(before: WebGLBuffer, after: WebGLBuffer, spinBefore: number, spinAfter: number) {
    connect("before", before, 3);
    connect("after", after, 3);
    gl!.uniform2f(uniform("spin"), spinBefore, spinAfter);
  }
  connectShapes(start, shapes.ring, 1, 1);

  function draw(now: number) {
    frame = 0;
    const seconds = Math.min((now - last) / 1000, 0.05);
    last = now;
    if (moving) time += seconds;
    change = Math.min(1, change + seconds / CHANGE_SECONDS);
    gl!.uniform1f(uniform("time"), time);
    gl!.uniform1f(uniform("change"), change);

    // Moves a value towards its goal, and reports whether it still has some way to go.
    let settling = false;
    const ease = (value: number, goal: number, rate: number) => {
      if (Math.abs(goal - value) < 0.001) return goal;
      settling = true;
      return value + (goal - value) * (1 - Math.exp(-rate * seconds));
    };
    zoom = ease(zoom, 1, 1.5);
    finger.push = ease(finger.push, finger.goal, 6);
    // A turned shape keeps gliding for a moment, then swings gently back to face the viewer.
    turned.x = ease(turned.x + speed.x * seconds, 0, holding() ? 0 : 0.7);
    turned.y = ease(turned.y + speed.y * seconds, 0, holding() ? 0 : 0.7);
    speed.x = ease(speed.x, 0, 3);
    speed.y = ease(speed.y, 0, 3);
    gl!.uniform2f(uniform("scale"), fit.x * zoom, fit.y * zoom);
    gl!.uniform2f(uniform("turn"), turned.x, turned.y);
    gl!.uniform3f(uniform("finger"), finger.x, finger.y, finger.push);
    gl!.clear(gl!.COLOR_BUFFER_BIT);
    gl!.drawArrays(gl!.POINTS, 0, POINTS);
    if (onScreen && (moving || change < 1 || settling)) wake();
  }

  let lastTurn = 0;
  const holding = () => performance.now() - lastTurn < 150;

  function wake() {
    if (frame) return;
    // After a rest, the time spent resting must not count as movement.
    if (performance.now() - last > 100) last = performance.now();
    frame = requestAnimationFrame(draw);
  }

  const sizes = new ResizeObserver(() => {
    const density = Math.min(window.devicePixelRatio, 2);
    canvas.width = Math.round(canvas.clientWidth * density);
    canvas.height = Math.round(canvas.clientHeight * density);
    if (!canvas.width || !canvas.height) return;
    gl.viewport(0, 0, canvas.width, canvas.height);
    const side = Math.min(canvas.width, canvas.height);
    // The canvas is wider than the ring, so points can fly outside it.
    fit.x = (side / canvas.width) * 0.58;
    fit.y = (side / canvas.height) * 0.58;
    gl.uniform1f(uniform("pixels"), density * Math.max(0.8, Math.min(1.3, canvas.clientWidth / 700)));
    wake();
  });
  sizes.observe(canvas);

  const visibility = new IntersectionObserver(([entry]) => {
    onScreen = entry.isIntersecting;
    if (onScreen) wake();
  });
  visibility.observe(canvas);

  return {
    show(next) {
      if (next === shown) return;
      connectShapes(shapes[shown], shapes[next], shown === "ring" ? 1 : 0, next === "ring" ? 1 : 0);
      shown = next;
      change = still ? 1 : 0;
      last = performance.now();
      wake();
    },
    setMoving(next) {
      moving = next && !still;
      last = performance.now();
      wake();
    },
    point(at) {
      if (still) return;
      finger.goal = at ? 1 : 0;
      if (at) {
        const { left, top, width, height } = canvas.getBoundingClientRect();
        finger.x = (((at.x - left) / width) * 2 - 1) / fit.x;
        finger.y = (1 - ((at.y - top) / height) * 2) / fit.y;
      }
      wake();
    },
    turn(across, down) {
      const perPixel = 0.007;
      const elapsed = Math.max(0.008, (performance.now() - lastTurn) / 1000);
      lastTurn = performance.now();
      turned.x += across * perPixel;
      turned.y = Math.max(-0.9, Math.min(0.9, turned.y + down * perPixel));
      const limit = still ? 0 : 5;
      speed.x = Math.max(-limit, Math.min(limit, (across * perPixel) / elapsed));
      speed.y = 0;
      wake();
    },
    dispose() {
      cancelAnimationFrame(frame);
      sizes.disconnect();
      visibility.disconnect();
      for (const buffer of [...Object.values(shapes), start, traits]) gl.deleteBuffer(buffer);
      gl.deleteProgram(program);
    },
  };
}
