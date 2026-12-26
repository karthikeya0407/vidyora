"use client";

import { useEffect, useRef, useState, type PointerEvent } from "react";
import { createParticles, type Particles, type ShapeName } from "./particles";

const IDEAS: { word: string; shape: ShapeName }[] = [
  { word: "Learn", shape: "book" },
  { word: "Build", shape: "blocks" },
  { word: "Evolve", shape: "tree" },
];
const ORDER: ShapeName[] = ["ring", "book", "ring", "blocks", "ring", "tree"];
const HOLD_MS = 7000;
const SWIPE_ORDER: ShapeName[] = ["ring", "book", "blocks", "tree"];
const SWIPE_PIXELS = 60;
const SWIPE_MS = 350;

/** The six onboarding questions, placed around the ring like hours on a clock. */
const QUESTIONS = [
  { name: "Place", angle: -90 },
  { name: "Studies", angle: -38 },
  { name: "Goal", angle: 50 },
  { name: "Skills", angle: 90 },
  { name: "Learning", angle: 135 },
  { name: "Time", angle: 180 },
];

export function ParticleScene() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const particles = useRef<Particles>(undefined);
  const [turn, setTurn] = useState(0);
  const [chosen, setChosen] = useState<ShapeName | null>(null);
  const [paused, setPaused] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [canMove, setCanMove] = useState(false);
  const drag = useRef<{ startX: number; startTime: number; x: number; y: number }>(undefined);
  const shape = chosen ?? ORDER[turn % ORDER.length];

  useEffect(() => {
    if (!canvas.current) return;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const drawing = createParticles(canvas.current, still);
    particles.current = drawing;
    // Drawing needs the browser, so this is only known after the page has loaded.
    setCanMove(drawing !== undefined && !still);
    return () => drawing?.dispose();
  }, []);

  useEffect(() => particles.current?.show(shape), [shape]);
  useEffect(() => particles.current?.setMoving(!paused), [paused]);

  useEffect(() => {
    if (!canMove || paused || chosen || dragging) return;
    const timer = setInterval(() => setTurn((current) => current + 1), HOLD_MS);
    return () => clearInterval(timer);
  }, [canMove, paused, chosen, dragging]);

  // Particles part around the mouse wherever it is on the page.
  useEffect(() => {
    const follow = (event: globalThis.PointerEvent) => {
      particles.current?.point({ x: event.clientX, y: event.clientY });
    };
    const leave = () => particles.current?.point(null);
    const lift = (event: globalThis.PointerEvent) => event.pointerType !== "mouse" && leave();
    window.addEventListener("pointermove", follow);
    window.addEventListener("pointerup", lift);
    window.addEventListener("pointercancel", leave);
    document.documentElement.addEventListener("pointerleave", leave);
    return () => {
      window.removeEventListener("pointermove", follow);
      window.removeEventListener("pointerup", lift);
      window.removeEventListener("pointercancel", leave);
      document.documentElement.removeEventListener("pointerleave", leave);
    };
  }, []);

  function startDrag(event: PointerEvent<HTMLCanvasElement>) {
    if (!event.isPrimary || event.button !== 0) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    setDragging(true);
    drag.current = { startX: event.clientX, startTime: event.timeStamp, x: event.clientX, y: event.clientY };
  }

  function moveDrag(event: PointerEvent) {
    if (!drag.current || !event.isPrimary) return;
    particles.current?.turn(event.clientX - drag.current.x, event.clientY - drag.current.y);
    drag.current.x = event.clientX;
    drag.current.y = event.clientY;
  }

  function stopDrag() {
    drag.current = undefined;
    setDragging(false);
  }

  /** A quick flick changes the shape. A slow drag only turns it. */
  function endDrag(event: PointerEvent) {
    if (!drag.current || !event.isPrimary) return;
    const across = event.clientX - drag.current.startX;
    const quick = event.timeStamp - drag.current.startTime < SWIPE_MS;
    stopDrag();
    if (!quick || Math.abs(across) < SWIPE_PIXELS) return;
    const step = across < 0 ? 1 : SWIPE_ORDER.length - 1;
    setChosen(SWIPE_ORDER[(SWIPE_ORDER.indexOf(shape) + step) % SWIPE_ORDER.length]);
  }

  return (
    <>
      <div className="home-ring" aria-hidden="true">
        <canvas
          ref={canvas}
          className="home-canvas"
          onPointerDown={startDrag}
          onPointerMove={moveDrag}
          onPointerUp={endDrag}
          onPointerCancel={stopDrag}
        />
        {QUESTIONS.map(({ name, angle }) => (
          <span
            key={name}
            className={`home-question ${shape === "ring" ? "" : "opacity-0"}`}
            style={{
              left: `${50 + 56 * Math.cos((angle * Math.PI) / 180)}%`,
              top: `${50 + 56 * Math.sin((angle * Math.PI) / 180)}%`,
            }}
          >
            {name}
          </span>
        ))}
      </div>
      <div className="home-ideas" role="group" aria-label="What VIDYORA is for">
        {IDEAS.map((idea) => (
          <button
            key={idea.word}
            type="button"
            aria-pressed={shape === idea.shape}
            onClick={() => setChosen(chosen === idea.shape ? null : idea.shape)}
            className={`block min-h-8 text-right underline-offset-4 hover:underline ${shape === idea.shape ? "font-semibold text-evergreen" : "text-ocean"}`}
          >
            {idea.word}
          </button>
        ))}
      </div>
      {canMove && (
        <div className="home-pause font-mono text-sm text-evergreen/75">
          <p>Drag to turn, swipe to change</p>
          <button
            type="button"
            onClick={() => setPaused(!paused)}
            className="min-h-8 underline underline-offset-4 hover:text-evergreen"
          >
            {paused ? "Play motion" : "Pause motion"}
          </button>
        </div>
      )}
    </>
  );
}
