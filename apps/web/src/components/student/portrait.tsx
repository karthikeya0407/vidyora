import type { ReactNode } from "react";

const DARK = "#031716";
const OCEAN = "#0a7075";
const SLATE = "#274d60";
const OLIVE = "#6e8a3e";
const TEAL = "#032f30";
const PALE = "#ebf4f4";

type Person = { back: string; clothes: string; hair?: keyof typeof HAIR; wears?: (keyof typeof WEARS)[] };

const line = { fill: "none", strokeWidth: 2, strokeLinecap: "round", strokeLinejoin: "round" } as const;

const HAIR = {
  short: (
    <path d="M20.500 28C19 17 25 12 32 12s13 5 11.500 16c-1-5-3-7.500-5.500-8-4 1.500-9 1.500-12 .5-2.500 1-4.500 3-5.500 7.500z" />
  ),
  long: <path d="M20.500 28C19 17 25 12 32 12s13 5 11.500 16c-1.500-4-5-7-10-8-3 3.500-8 5-13 8z" />,
  bun: (
    <>
      <circle cx="32" cy="10.500" r="4.500" />
      <path d="M20.500 27C20 17 25 13 32 13s12 4 11.500 14c-2-5-6-7.500-11.500-7.500S22.500 22 20.500 27z" />
    </>
  ),
  turban: (
    <>
      <path d="M17 26C14 12 22 6 32 6s18 6 15 20c-4-3-9-5-15-9-6 4-11 6-15 9z" fill={OLIVE} />
      <path
        d="M32 17C27 13 22 12 18 15M32 17c5-4 10-5 14-2M32 17c-3-5-6-7-9-8M32 17c3-5 6-7 9-8"
        {...line}
        strokeWidth={1.5}
        stroke={PALE}
      />
      <path d="M21 31c0 10 5 13 11 13s11-3 11-13c-2 4-4 5-7 4.500h-8c-3 .5-5-.5-7-4.500z" />
      <path d="M29 38c2 1.500 4 1.500 6 0" {...line} strokeWidth={1.5} stroke={PALE} />
    </>
  ),
};

/** Each piece is drawn over the same plain figure, in a 64 by 64 square. */
const WEARS = {
  coat: <path d="M25 46l7 13 7-13 9 3c4 3 6 8 6 15H10c0-7 2-12 6-15z" fill="#fff" />,
  stethoscope: (
    <g {...line} stroke={DARK}>
      <path d="M24 47v5a5 5 0 0 0 10 0v-5M29 57v1" />
      <circle cx="40" cy="55" r="2.500" fill={PALE} />
    </g>
  ),
  tie: (
    <>
      <path d="M25 46l7 10 7-10z" fill="#fff" />
      <path d="M30.500 49h3l2 11-3.500 4-3.500-4z" fill={DARK} />
    </>
  ),
  bands: (
    <>
      <path d="M25 46l7 8 7-8z" fill="#fff" />
      <path d="M29.500 51l-3 11h4.500l1-9 1 9h4.500l-3-11z" fill="#fff" />
    </>
  ),
  blouse: <path d="M25 46l7 8 7-8z" fill={PALE} />,
  glasses: (
    <g {...line} strokeWidth={1.6} stroke={DARK}>
      <circle cx="27.500" cy="29" r="3.600" />
      <circle cx="36.500" cy="29" r="3.600" />
      <path d="M31 29h2" />
    </g>
  ),
  goggles: (
    <>
      <path d="M20.500 27h23" {...line} stroke={DARK} />
      <rect x="23" y="25" width="18" height="8" rx="4" fill={PALE} stroke={DARK} strokeWidth="2" />
    </>
  ),
  headphones: (
    <>
      <path d="M20 29c-1-12 5-18 12-18s13 6 12 18" {...line} strokeWidth={3} stroke={PALE} />
      <rect x="17" y="26" width="5" height="9" rx="2.500" fill={PALE} />
      <rect x="42" y="26" width="5" height="9" rx="2.500" fill={PALE} />
    </>
  ),
  headset: (
    <g {...line} stroke={PALE}>
      <path d="M20 29c-1-12 5-18 12-18s13 6 12 18M44 34c0 4-3 5-7 5" />
      <circle cx="20.500" cy="30" r="2" fill={PALE} />
      <circle cx="43.500" cy="30" r="2" fill={PALE} />
    </g>
  ),
  peakedCap: (
    <>
      <path d="M16 18c2-7 8-10 16-10s14 3 16 10l-5 4H21z" fill={TEAL} />
      <path d="M21 19h22v4H21z" fill={DARK} />
      <path d="M20 23h24c-2 4-22 4-24 0z" fill={DARK} />
      <circle cx="32" cy="16" r="2.600" fill={PALE} />
    </>
  ),
  pilotCap: (
    <>
      <path d="M16 18c2-7 8-10 16-10s14 3 16 10l-5 4H21z" fill="#fff" />
      <path d="M21 19h22v4H21zM20 23h24c-2 4-22 4-24 0z" fill={DARK} />
      <path d="M25 15l7 2 7-2" {...line} stroke={OCEAN} />
    </>
  ),
  sailorCap: (
    <>
      <path d="M20 15c0-4 24-4 24 0l-1 8H21z" fill="#fff" />
      <path d="M20.500 19h23v4h-23z" fill={SLATE} />
    </>
  ),
  beret: (
    <>
      <path d="M19 22c-4-8 3-14 13-13 10 0 17 5 15 10-1 3-5 2-8 3z" fill={TEAL} />
      <circle cx="25" cy="17" r="2.300" fill={PALE} />
    </>
  ),
  hardHat: (
    <>
      <path d="M19 22c0-9 6-13 13-13s13 4 13 13z" fill="#fff" />
      <path d="M29.500 8h5v11h-5z" fill={PALE} stroke={SLATE} strokeWidth="1" />
      <rect x="16" y="20.500" width="32" height="3.500" rx="1.700" fill={DARK} />
    </>
  ),
  chefHat: (
    <>
      <path d="M22 21v-6a6 6 0 0 1 2-11 8 8 0 0 1 16 0 6 6 0 0 1 2 11v6z" fill="#fff" />
      <path d="M22 19h20v3H22z" fill={PALE} stroke={SLATE} strokeWidth="1" />
    </>
  ),
  strawHat: (
    <>
      <path d="M22 20c0-8 4-12 10-12s10 4 10 12z" fill={PALE} />
      <ellipse cx="32" cy="20.500" rx="19" ry="3.700" fill={PALE} />
      <path d="M22 18h20" {...line} strokeWidth={3} stroke={OCEAN} />
    </>
  ),
  nurseCap: (
    <>
      <path d="M22 19l2-9h16l2 9c-6-2-14-2-20 0z" fill="#fff" />
      <path d="M32 11.500v5M29.500 14h5" {...line} stroke={OCEAN} />
    </>
  ),
  vest: <path d="M20 47v17M44 47v17M20 58h24" {...line} strokeWidth={4} stroke={PALE} />,
  apron: <path d="M24 46v7h16v-7M22 53h20v11H22z" fill={PALE} stroke={PALE} strokeWidth="2" />,
  heart: <path d="M41 61c-6-4-7-6-6-8 1-2 4-2 6 0 2-2 5-2 6 0 1 2 0 4-6 8z" fill={PALE} />,
  book: (
    <>
      <path d="M20 54l12 3 12-3v10H20z" fill={PALE} />
      <path d="M32 57v7" {...line} stroke={SLATE} />
    </>
  ),
  brush: (
    <>
      <path d="M44 63l5-14" {...line} strokeWidth={3} stroke={PALE} />
      <path d="M48 49l1-7 4 5-2 4z" fill={DARK} />
    </>
  ),
  code: <path d="M27 53l-5 4 5 4M37 53l5 4-5 4" {...line} strokeWidth={2.5} stroke={PALE} />,
  chart: <path d="M24 62v-5M32 62v-9M40 62v-13" {...line} strokeWidth={4} stroke={PALE} />,
  spanner: <path d="M40 63l6-8a4 4 0 0 1 3-7l-1 4 3 1 2-3a4 4 0 0 1-5 6l-5 8" fill={PALE} />,
  medals: <path d="M38 52h9v3h-9z" fill={PALE} />,
  collar: <path d="M22 47l10 11 10-11" {...line} strokeWidth={4} stroke={SLATE} />,
} satisfies Record<string, ReactNode>;

const PEOPLE = {
  doctor: { back: OCEAN, clothes: SLATE, hair: "short", wears: ["coat", "stethoscope", "glasses"] },
  nurse: { back: SLATE, clothes: OCEAN, hair: "bun", wears: ["nurseCap", "stethoscope"] },
  pharmacist: { back: OLIVE, clothes: OCEAN, hair: "long", wears: ["coat"] },
  scientist: { back: SLATE, clothes: OCEAN, hair: "short", wears: ["coat", "goggles"] },
  lawyer: { back: OCEAN, clothes: DARK, hair: "long", wears: ["bands"] },
  manager: { back: OCEAN, clothes: SLATE, hair: "turban", wears: ["tie"] },
  banker: { back: SLATE, clothes: TEAL, hair: "short", wears: ["tie", "glasses"] },
  seller: { back: OLIVE, clothes: SLATE, hair: "long", wears: ["headset", "blouse"] },
  office: { back: OLIVE, clothes: TEAL, hair: "bun", wears: ["blouse", "glasses"] },
  teacher: { back: OLIVE, clothes: OCEAN, hair: "bun", wears: ["glasses", "book"] },
  coder: { back: SLATE, clothes: OCEAN, hair: "short", wears: ["headphones", "code"] },
  analyst: { back: OCEAN, clothes: TEAL, hair: "long", wears: ["glasses", "chart"] },
  artist: { back: OLIVE, clothes: SLATE, hair: "long", wears: ["beret", "brush"] },
  engineer: { back: OCEAN, clothes: OLIVE, hair: "short", wears: ["hardHat", "vest"] },
  builder: { back: SLATE, clothes: OCEAN, hair: "long", wears: ["hardHat", "vest"] },
  mechanic: { back: OLIVE, clothes: SLATE, hair: "short", wears: ["goggles", "spanner"] },
  pilot: { back: OCEAN, clothes: TEAL, hair: "short", wears: ["pilotCap", "tie"] },
  driver: { back: SLATE, clothes: OLIVE, hair: "short", wears: ["peakedCap", "blouse"] },
  soldier: { back: SLATE, clothes: OLIVE, hair: "short", wears: ["beret", "medals"] },
  sailor: { back: OCEAN, clothes: "#fff", hair: "short", wears: ["sailorCap", "collar"] },
  police: { back: OLIVE, clothes: TEAL, hair: "short", wears: ["peakedCap", "medals"] },
  officer: { back: OCEAN, clothes: DARK, hair: "bun", wears: ["blouse", "medals"] },
  chef: { back: OCEAN, clothes: "#fff", hair: "short", wears: ["chefHat"] },
  host: { back: SLATE, clothes: OLIVE, hair: "bun", wears: ["tie"] },
  farmer: { back: OCEAN, clothes: OLIVE, hair: "short", wears: ["strawHat", "apron"] },
  carer: { back: OCEAN, clothes: OLIVE, hair: "long", wears: ["heart"] },
  cleaner: { back: SLATE, clothes: OCEAN, hair: "bun", wears: ["apron"] },
} satisfies Record<string, Person>;

type Name = keyof typeof PEOPLE;

/** Every field in careers.json and jobs.json. A test checks that none is missing. */
export const FIELDS: Record<string, Name> = {
  Aviation: "pilot",
  "Business and finance": "banker",
  Defence: "soldier",
  Design: "artist",
  Education: "teacher",
  Engineering: "engineer",
  Health: "doctor",
  Hospitality: "host",
  Law: "lawyer",
  "Public service": "officer",
  "Skilled trades": "mechanic",
  Technology: "coder",
  "Armed forces": "soldier",
  "Arts, design, media and sport": "artist",
  "Building and construction": "builder",
  "Cleaning and gardening": "cleaner",
  "Community and social work": "carer",
  "Computers and mathematics": "coder",
  "Engineering and architecture": "engineer",
  "Factories and production": "scientist",
  "Farming, fishing and forestry": "farmer",
  "Food and cooking": "chef",
  "Health support": "nurse",
  "Installation and repair": "mechanic",
  Management: "manager",
  "Office work": "office",
  "Personal care and service": "carer",
  "Police, fire and security": "police",
  Sales: "seller",
  Science: "scientist",
  "Teaching and libraries": "teacher",
  "Transport and delivery": "driver",
};

/** Careers that need a picture of their own. The others use their department's. */
const CAREERS: Record<string, Name> = {
  nurse: "nurse",
  pharmacist: "pharmacist",
  physiotherapist: "carer",
  dentist: "scientist",
  cook: "chef",
  architect: "builder",
  electrician: "builder",
  "data-scientist": "scientist",
  "data-analyst": "analyst",
  "college-lecturer": "office",
  "marketing-officer": "seller",
  "hr-officer": "office",
  "relationship-manager": "manager",
  "ips-officer": "police",
  "central-police-constable": "police",
  "telangana-police-constable": "police",
  "railway-staff": "driver",
  "ssc-clerk": "office",
  "bank-clerk": "office",
  "navy-agniveer": "sailor",
  "air-force-agniveer": "pilot",
};

const SIZES = { small: "size-12", large: "size-20 sm:size-24" };

/** A drawn person in the clothes of a department. The words beside it already say which one. */
export function Portrait({
  field,
  career,
  size = "small",
}: {
  field: string;
  career?: string;
  size?: keyof typeof SIZES;
}) {
  const person: Person = PEOPLE[(career && CAREERS[career]) || FIELDS[field] || "office"];
  return (
    <svg viewBox="0 0 64 64" aria-hidden="true" className={`shrink-0 rounded-full ${SIZES[size]}`}>
      <rect width="64" height="64" fill={person.back} />
      {person.hair === "long" && <path d="M18 46V27c0-10 6-15 14-15s14 5 14 15v19z" fill={DARK} />}
      <path d="M10 64c0-13 8-19 22-19s22 6 22 19z" fill={person.clothes} />
      <path d="M27 36h10v9c0 3-10 3-10 0z" fill="#c9dbdb" />
      <ellipse cx="32" cy="28.500" rx="11" ry="12" fill={PALE} />
      <circle cx="27.500" cy="29" r="1.300" fill={DARK} />
      <circle cx="36.500" cy="29" r="1.300" fill={DARK} />
      <path d="M28.500 34.500c2 2 5 2 7 0" fill="none" stroke={DARK} strokeWidth="1.500" strokeLinecap="round" />
      {person.hair && <g fill={DARK}>{HAIR[person.hair]}</g>}
      {person.wears?.map((piece) => (
        <g key={piece}>{WEARS[piece]}</g>
      ))}
      <circle cx="32" cy="32" r="30.500" fill="none" stroke={person.back} strokeWidth="3" />
    </svg>
  );
}
