// One shared way to match what someone typed against a room or building, so every search box
// finds "Javits Rm 101", "javitz 101", "101 javits" and "SAC" the same way.
import { ROOM_ALIASES } from "./roomAliases.js";

const STOP = new Set(["of", "the", "and", "for", "at", "in", "a"]);
// Short ways of writing a word -> the full word.
const WORDS = { rm: "room", bldg: "building", ctr: "center", cntr: "center", centre: "center", hall: "hall", lib: "library",
  auditorium: "auditorium", aud: "auditorium", theatre: "theater", lab: "lab", labs: "lab" };

// Words people add out of habit ("Javits Rm 101" for a room called "Javits 101"). They never have to match.
const FILLER = new Set(["room", "building"]);

export function normalize(text) {
  return String(text ?? "")
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "")          // é -> e
    .toLowerCase()
    .replace(/&/g, " and ")
    .replace(/([a-z])(\d)/g, "$1 $2").replace(/(\d)([a-z])/g, "$1 $2")   // "sac236" -> "sac 236"
    .replace(/[^a-z0-9]+/g, " ")                                // punctuation, hyphens, slashes
    .trim();
}

export function tokens(text) {
  return normalize(text).split(" ").filter(Boolean).map(t => WORDS[t] || t);
}

// "Student Activities Center" -> "sac" (skips little words like "of"; needs 2+ words).
function initials(text) {
  const words = tokens(text).filter(t => !STOP.has(t) && /^[a-z]/.test(t));
  return words.length >= 2 ? words.map(w => w[0]).join("") : "";
}

// Edit distance, giving up early once it is bigger than `max`.
function within(a, b, max) {
  if (Math.abs(a.length - b.length) > max) return false;
  let prev = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const cur = [i];
    let best = i;
    for (let j = 1; j <= b.length; j++) {
      cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      best = Math.min(best, cur[j]);
    }
    if (best > max) return false;
    prev = cur;
  }
  return prev[b.length] <= max;
}

// Does one typed word match one word of the room? Exact, the start of it, or a small typo.
// Anything with a digit must match exactly or by its start, so "101" never matches "102".
function wordMatches(typed, word) {
  if (word === typed || word.startsWith(typed)) return true;
  if (/\d/.test(typed) || /\d/.test(word) || typed.length < 4) return false;
  const allowed = typed.length >= 8 ? 2 : 1;
  return within(typed, word, allowed) || within(typed, word.slice(0, typed.length), allowed);
}

const aliasIndex = new Map(Object.entries(ROOM_ALIASES).map(([name, list]) => [normalize(name), list]));

// Every word a field can be found by: its own words, its initials, and any nicknames.
function wordsOf(field) {
  const out = new Set(tokens(field));
  const ini = initials(field);
  if (ini) out.add(ini);
  for (const nick of aliasIndex.get(normalize(field)) || []) {
    tokens(nick).forEach(t => out.add(t));
    const nini = initials(nick);
    if (nini) out.add(nini);
  }
  return [...out];
}

// matches("javitz 101", "Javits Lecture Center 101", "Javits Lecture Center")
// Every word typed must match some word of the fields. An empty search matches everything.
export function roomMatches(query, ...fields) {
  const all = tokens(query);
  if (!all.length) return true;
  const typed = all.filter(t => !FILLER.has(t));
  if (!typed.length) return true;
  const words = [...new Set(fields.flatMap(wordsOf))];
  return typed.every(t => words.some(w => wordMatches(t, w)));
}
