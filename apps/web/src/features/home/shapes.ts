/** Every shape uses the same number of points, so any shape can turn into any other. */
export const POINTS = 6000;

type Point = [number, number, number];

/** Repeatable random numbers, so the picture is the same on every visit. */
function randomFrom(seed: number) {
  let state = seed;
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let mixed = Math.imul(state ^ (state >>> 15), 1 | state);
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
}

function build(seed: number, point: (random: () => number, index: number) => Point) {
  const random = randomFrom(seed);
  const data = new Float32Array(POINTS * 3);
  for (let index = 0; index < POINTS; index++) data.set(point(random, index), index * 3);
  return data;
}

/** Tips a point towards the viewer, then turns it sideways. */
function view([x, y, z]: Point, tip: number, turn: number): Point {
  const x1 = x * Math.cos(turn) + z * Math.sin(turn);
  const z1 = -x * Math.sin(turn) + z * Math.cos(turn);
  return [x1, y * Math.cos(tip) - z1 * Math.sin(tip), y * Math.sin(tip) + z1 * Math.cos(tip)];
}

/** Where the points come from when the page opens. */
export const scattered = () =>
  build(1, (random) => {
    const angle = random() * Math.PI * 2;
    const reach = 1.2 + random() * 1.6;
    return [Math.cos(angle) * reach, Math.sin(angle) * reach, random() - 0.5];
  });

export const ring = () =>
  build(2, (random) => {
    const angle = random() * Math.PI * 2;
    const stray = random() < 0.05;
    const reach = stray ? 0.4 + random() * 0.62 : 0.68 + (random() + random() - 1) * 0.26;
    return [Math.cos(angle) * reach, Math.sin(angle) * reach, (random() - 0.5) * 0.35];
  });

/** An open book with lines of writing. */
export const book = () =>
  build(3, (random) => {
    const side = random() < 0.5 ? -1 : 1;
    const part = random();
    let across = random();
    let down = random() * 2 - 1;
    if (part < 0.22) across = random() < 0.5 ? 0.01 : 1;
    else if (part < 0.42) down = random() < 0.5 ? -1 : 1;
    else if (part < 0.9) {
      const line = Math.floor(random() * 8);
      down = -0.74 + line * 0.21;
      across = 0.14 + random() * (line === 7 ? 0.4 : 0.72);
    }
    const lift = 0.26 * Math.sin(Math.PI * Math.min(1, across * 0.9 + 0.08)) - 0.1 * across;
    const thickness = part < 0.42 ? -random() * 0.09 : 0;
    return view([side * across * 0.86, lift + thickness, down * 0.56], 0.95, 0);
  });

/** Three building blocks, two carrying one. */
export const blocks = () =>
  build(4, (random) => {
    const corners: Point[] = [
      [-0.37, -0.36, 0],
      [0.37, -0.36, 0],
      [0, 0.34, 0],
    ];
    const at = corners[Math.floor(random() * 3)];
    const half = 0.33;
    const place: Point = [random() * 2 - 1, random() * 2 - 1, random() * 2 - 1];
    const axis = Math.floor(random() * 3);
    place[axis] = random() < 0.5 ? -1 : 1;
    if (random() < 0.72) place[(axis + 1) % 3] = random() < 0.5 ? -1 : 1;
    return view([at[0] + place[0] * half, at[1] + place[1] * half, at[2] + place[2] * half], 0.42, 0.6);
  });

/** A tree that grows from one trunk into many branches. */
export function tree() {
  const random = randomFrom(5);
  const branches: { from: Point; to: Point; level: number }[] = [];
  const grow = (from: Point, angle: number, lean: number, length: number, level: number) => {
    const to: Point = [
      from[0] + Math.sin(angle) * length,
      from[1] + Math.cos(angle) * length,
      from[2] + lean * length,
    ];
    branches.push({ from, to, level });
    if (level === 5) return;
    for (const side of [-1, 1]) {
      const spread = 0.34 + random() * 0.26;
      grow(to, angle + side * spread, random() - 0.5, length * (0.72 + random() * 0.1), level + 1);
    }
  };
  grow([0, -0.92, 0], 0, 0, 0.46, 0);
  const tips = branches.filter(({ level }) => level >= 4);
  const wood = branches.filter(({ level }) => level < 4);
  return build(6, (next) => {
    if (next() < 0.36) {
      const { from, to, level } = wood[Math.floor(next() ** 1.7 * wood.length)];
      const along = next();
      const width = 0.05 / (level + 1);
      return [0, 1, 2].map((axis) => from[axis] + (to[axis] - from[axis]) * along + (next() - 0.5) * width) as Point;
    }
    const { to } = tips[Math.floor(next() * tips.length)];
    const angle = next() * Math.PI * 2;
    const reach = Math.sqrt(next()) * 0.11;
    return [to[0] + Math.cos(angle) * reach, to[1] + Math.sin(angle) * reach, to[2] + (next() - 0.5) * 0.2];
  });
}
