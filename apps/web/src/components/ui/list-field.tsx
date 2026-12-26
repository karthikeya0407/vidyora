"use client";

import { useState, type ReactNode } from "react";
import { Button } from "./button";
import { TextField } from "./text-field";

const MAX_ITEMS = 15;

export type List = {
  items: string[];
  draft: string;
  setDraft: (text: string) => void;
  add: () => void;
  remove: (item: string) => void;
  /** Everything entered, including text typed but not yet added. */
  all: () => string[];
};

export function useList(initial: string[]): List {
  const [items, setItems] = useState(initial);
  const [draft, setDraft] = useState("");

  function all() {
    // "Maths, Physics" counts as two entries.
    const typed = draft.split(",").map((text) => text.trim());
    const result = [...items];
    for (const text of typed) {
      const isNew = text && !result.some((item) => item.toLowerCase() === text.toLowerCase());
      if (isNew && result.length < MAX_ITEMS) result.push(text);
    }
    return result;
  }

  return {
    items,
    draft,
    setDraft,
    add() {
      setItems(all());
      setDraft("");
    },
    remove: (removed) => setItems(items.filter((item) => item !== removed)),
    all,
  };
}

/** Lets a person build a list in their own words. */
export function ListField({
  label,
  hint,
  list,
  renderExtra,
}: {
  label: string;
  hint: string;
  list: List;
  renderExtra?: (item: string) => ReactNode;
}) {
  const full = list.items.length >= MAX_ITEMS;
  return (
    <div>
      <div className="flex items-end gap-3">
        <div className="flex-1">
          <TextField
            label={label}
            hint={full ? `That’s the most you can add. Remove one to add another.` : hint}
            value={list.draft}
            maxLength={100}
            disabled={full}
            autoComplete="off"
            onChange={(event) => list.setDraft(event.target.value)}
            onKeyDown={(event) => {
              // Enter adds the entry. While choosing Hindi letters, Enter belongs to the keyboard.
              if (event.key === "Enter" && !event.nativeEvent.isComposing) {
                event.preventDefault();
                list.add();
              }
            }}
          />
        </div>
        <Button look="quiet" onClick={list.add} disabled={full} aria-label={`Add to ${label.toLowerCase()}`}>
          Add
        </Button>
      </div>
      {list.items.length > 0 && (
        <ul className="mt-3 flex flex-wrap gap-3" aria-label={`Added to ${label.toLowerCase()}`}>
          {list.items.map((item) => (
            <li key={item} className="flex max-w-full items-center gap-2 rounded-lg bg-mist py-1 pr-1 pl-4 text-lg">
              <span className="min-w-0 break-words">{item}</span>
              {renderExtra?.(item)}
              <button
                type="button"
                aria-label={`Remove ${item}`}
                onClick={() => list.remove(item)}
                className="size-9 shrink-0 rounded-md text-xl hover:bg-slate hover:text-white"
              >
                <span aria-hidden="true">×</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
