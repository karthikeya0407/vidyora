/**
 * A still drawing behind the account pages: a road past a book, building blocks, a compass and a
 * tree to a flag. It sits beside the form, never behind it, so small screens only get the circles.
 */
export function RoadBackdrop() {
  return (
    <div aria-hidden="true" className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      <Circles className="-top-48 -right-48 xl:-top-80 xl:-right-80" />
      <Circles className="-bottom-48 -left-48 xl:-bottom-80 xl:-left-80" />
      <svg viewBox="0 0 600 900" className="absolute inset-y-0 left-0 hidden h-full w-[calc(50%-17rem)] lg:block">
        <Road fade="right" d="M-300 850 C 120 850 235 800 235 690 S 90 560 105 430 S 330 330 420 250 S 540 110 900 110" />
        <Stop x={235} y={690} />
        <Stop x={105} y={430} />
        <Book />
        <Cube x={262} y={530} />
        <Cube x={366} y={530} />
        <Cube x={314} y={440} light />
        <Sparks at={[[190, 200], [70, 270], [500, 420], [90, 700], [540, 870], [330, 90]]} />
      </svg>
      <svg viewBox="0 0 600 900" className="absolute inset-y-0 right-0 hidden h-full w-[calc(50%-17rem)] lg:block">
        <Road fade="left" d="M-300 820 C 100 820 240 800 270 690 S 455 590 455 480 S 265 390 265 300 S 330 190 420 190" />
        <Stop x={270} y={690} />
        <Stop x={455} y={480} />
        <Tree />
        <Compass />
        <Goal />
        <Sparks at={[[120, 180], [90, 330], [560, 380], [540, 610], [160, 860], [230, 80]]} />
      </svg>
    </div>
  );
}

function Circles({ className }: { className: string }) {
  return (
    <svg viewBox="0 0 400 400" className={`absolute size-96 fill-none stroke-ocean/10 xl:size-[44rem] ${className}`}>
      {[60, 95, 130, 165, 197].map((radius) => (
        <circle key={radius} cx="200" cy="200" r={radius} strokeWidth="5" />
      ))}
    </svg>
  );
}

/** The road fades out where it reaches the form. */
function Road({ d, fade }: { d: string; fade: "left" | "right" }) {
  const [from, to] = fade === "right" ? [450, 600] : [150, 0];
  return (
    <g fill="none" mask={`url(#road-${fade})`}>
      <linearGradient id={`fade-${fade}`} gradientUnits="userSpaceOnUse" x1={from} x2={to} y1="0" y2="0">
        <stop stopColor="#fff" />
        <stop offset="1" stopColor="#fff" stopOpacity="0" />
      </linearGradient>
      <mask id={`road-${fade}`} maskUnits="userSpaceOnUse" x="-400" y="0" width="1400" height="900">
        <rect x="-400" width="1400" height="900" fill={`url(#fade-${fade})`} />
      </mask>
      <path d={d} className="stroke-ocean/15" strokeWidth="50" />
      <path d={d} className="stroke-bright" strokeWidth="3" strokeDasharray="16 14" />
    </g>
  );
}

function Stop({ x, y }: { x: number; y: number }) {
  return <circle cx={x} cy={y} r="13" className="fill-white stroke-bright" strokeWidth="5" />;
}

function Book() {
  return (
    <g>
      <path d="M445 712 C 400 690 345 686 298 698 V 838 C 345 826 400 830 445 856 C 490 830 545 826 592 838 V 698 C 545 686 490 690 445 712 Z" className="fill-slate" />
      <path d="M445 700 C 405 672 355 666 312 678 V 812 C 355 800 405 806 445 834 Z" className="fill-ocean" />
      <path d="M445 700 C 485 672 535 666 578 678 V 812 C 535 800 485 806 445 834 Z" className="fill-bright" />
      <g fill="none" strokeWidth="5" strokeLinecap="round">
        <path d="M334 706 C 365 702 395 708 422 722 M334 734 C 365 730 395 736 422 750 M334 762 C 355 759 375 762 392 768" className="stroke-white/60" />
        <path d="M468 722 C 495 708 525 702 556 706 M468 750 C 495 736 525 730 556 734 M468 778 C 485 769 500 764 516 762" className="stroke-evergreen/60" />
      </g>
    </g>
  );
}

function Cube({ x, y, light }: { x: number; y: number; light?: boolean }) {
  return (
    <g>
      <path d={`M${x} ${y - 60} l52 30 l-52 30 l-52 -30 Z`} className={light ? "fill-olive" : "fill-bright"} />
      <path d={`M${x - 52} ${y - 30} l52 30 v60 l-52 -30 Z`} className={light ? "fill-teal-dark" : "fill-ocean"} />
      <path d={`M${x + 52} ${y - 30} l-52 30 v60 l52 -30 Z`} className="fill-slate" />
    </g>
  );
}

function Tree() {
  return (
    <g>
      <path d="M150 650 V 500 M150 585 L 105 535 M150 560 L 198 510" fill="none" strokeWidth="13" strokeLinecap="round" className="stroke-slate" />
      <circle cx="150" cy="440" r="64" className="fill-olive" />
      <circle cx="92" cy="500" r="46" className="fill-ocean" />
      <circle cx="210" cy="488" r="42" className="fill-bright" />
      <path d="M95 652 H 205" strokeWidth="6" strokeLinecap="round" className="stroke-ocean" />
    </g>
  );
}

function Compass() {
  return (
    <g>
      <circle cx="465" cy="740" r="78" className="fill-white stroke-ocean" strokeWidth="9" />
      <path d="M465 680 v14 M465 786 v14 M405 740 h14 M511 740 h14" strokeWidth="5" strokeLinecap="round" className="stroke-evergreen/60" />
      <path d="M500 696 L 479 752 L 451 728 Z" className="fill-evergreen" />
      <path d="M430 784 L 451 728 L 479 752 Z" className="fill-bright" />
    </g>
  );
}

function Goal() {
  return (
    <g>
      <circle cx="420" cy="190" r="62" className="fill-white stroke-ocean" strokeWidth="5" />
      <circle cx="420" cy="190" r="36" className="fill-ocean" />
      <path d="M420 190 V 52" strokeWidth="7" strokeLinecap="round" className="stroke-evergreen" />
      <path d="M423 56 L 520 86 L 423 120 Z" className="fill-olive" />
    </g>
  );
}

/** Small crosses that fill the empty places. */
function Sparks({ at }: { at: [number, number][] }) {
  return (
    <path
      d={at.map(([x, y]) => `M${x - 9} ${y} h18 M${x} ${y - 9} v18`).join(" ")}
      strokeWidth="4"
      strokeLinecap="round"
      className="stroke-ocean"
    />
  );
}
