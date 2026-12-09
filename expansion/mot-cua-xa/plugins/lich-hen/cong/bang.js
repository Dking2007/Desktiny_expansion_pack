// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
// What the waiting-room board shows, from GET api/bang: kept apart from the page so it can be tested without a browser.

const RECENT = 6
const key = (call) => `${call.so}@${call.luc}`
const brief = (call) => ({ so: call.so, quay: call.quay })

/**
 * The board's content. `seen` holds the calls already shown (null on the first load, when nothing is announced);
 * a number called again has a new time, so it is announced again.
 */
export function boardView(data, seen) {
  const calls = data.goi || []
  const fresh = seen ? calls.filter((call) => !seen.has(key(call))).map(brief) : []
  return {
    agency: data.co_quan,
    current: calls.length ? brief(calls[0]) : null,
    recent: calls.slice(1, 1 + RECENT).map(brief),
    next: data.tiep || [],
    waiting: data.dang_cho || 0,
    fresh,
    seen: new Set(calls.map(key)),
  }
}
