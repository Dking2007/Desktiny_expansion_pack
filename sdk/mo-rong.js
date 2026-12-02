// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
// Page side shared by the expansion plugins: connect to Desktiny, call the plugin's own server as the
// person looking at the page (session token in X-Desktiny-Session), and small DOM helpers.
import { connect } from './desktiny-plugin-sdk.js'

export const desktiny = connect()

// The plugin's root URL. Pages live under <root>/ui/ (or /cong/); behind a reverse proxy the root carries a path
// prefix (https://host/ky-so/), so '/api/x' must resolve against it, not against the host.
const page = new URL(document.baseURI)
const root = page.origin + (page.pathname.match(/^(.*?\/)(?:ui|cong)\//)?.[1] ?? '/')

/** Call this plugin's own server (same origin as the page) as the viewer. */
export async function server(path, { method = 'GET', body } = {}) {
  const session = await desktiny.token()
  const response = await fetch(new URL(path.replace(/^\/+/, ''), root).href, {
    method,
    headers: { 'X-Desktiny-Session': session.token, ...(body ? { 'Content-Type': 'application/json' } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.message || `Lỗi ${response.status}`)
  return data
}

export const $ = (selector, root = document) => root.querySelector(selector)

/** Build an element: h('td', { class: 'num' }, 'text', child). Text is set as text, never as HTML. */
export function h(tag, attributes = {}, ...children) {
  const element = document.createElement(tag)
  for (const [key, value] of Object.entries(attributes || {})) {
    if (value === false || value === null || value === undefined) continue
    if (key.startsWith('on')) element.addEventListener(key.slice(2), value)
    else element.setAttribute(key, value === true ? '' : String(value))
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue
    element.append(child instanceof Node ? child : document.createTextNode(String(child)))
  }
  return element
}

export function money(value) {
  return `${Math.round(Number(value) || 0).toLocaleString('vi-VN')} đ`
}

export function show(element, message, tone = '') {
  element.textContent = message
  element.className = tone
}

/** This month as 'YYYY-MM' on the viewer's clock (toISOString would give the UTC month around midnight). */
export function thisMonth() {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`
}

/**
 * The "Người được phân công" block of an admin page: whom the plugin's setting lists (by name), entries that match
 * nobody (a login name typed instead of an id), and the directory with a copy button for each id.
 * `what` ends "chỉ những người này được …" (e.g. 'cấp số'); `field` is the setting's title in Cấu hình;
 * `action(person)` may add a button to each directory row.
 */
export async function phanCong(element, { what, field, action } = {}) {
  element.replaceChildren(h('p', { class: 'gd-sub' }, 'Đang tải người được phân công…'))
  let data
  try {
    data = await server('/api/quan-tri/phan-cong')
  } catch (error) {
    element.replaceChildren(h('p', { class: 'gd-note tone-bad', role: 'alert' }, error.message))
    return
  }
  const copy = async (id, button) => {
    try {
      await navigator.clipboard.writeText(id)
      button.textContent = 'Đã chép mã'
    } catch {
      button.replaceWith(h('code', { class: 'pc-id' }, id)) // the frame may block the clipboard: show the id instead
    }
  }
  const search = h('input', { type: 'search', placeholder: 'Tìm theo tên…', 'aria-label': 'Tìm người trong danh bạ' })
  const list = h('ul', { class: 'pc-people' })
  const draw = () => {
    const q = search.value.trim().toLocaleLowerCase('vi')
    const shown = data.people.filter((p) => !q || p.display_name.toLocaleLowerCase('vi').includes(q)).slice(0, 60)
    list.replaceChildren(...shown.map((p) => h('li', {},
      h('span', {}, p.display_name, p.job_title ? h('small', {}, ` · ${p.job_title}`) : null),
      h('span', { class: 'pc-actions' },
        h('button', { type: 'button', class: 'gd-ghost', onclick: (event) => copy(p.id, event.currentTarget) }, 'Sao chép mã'),
        action ? action(p) : null))))
  }
  search.addEventListener('input', draw)
  // replaceChildren() would write a missing part out as the word "null".
  element.replaceChildren(...[
    h('h2', {}, 'Người được phân công'),
    h('p', { class: 'gd-sub' }, `Chỉ những người này được ${what}. Khai ở Quản trị › Plugin › Cấu hình, ô “${field}”: `,
      'mã người dùng (chép ở danh bạ bên dưới), cách nhau bằng dấu phẩy. Để trống thì chưa ai làm được.'),
    data.listed.length
      ? h('ul', { class: 'pc-list' }, data.assigned.map((p) => h('li', {}, h('strong', {}, p.display_name), p.job_title ? ` · ${p.job_title}` : '')))
      : h('p', { class: 'gd-note tone-warn' }, `Chưa khai ai: chưa ai ${what} được.`),
    data.unknown.length
      ? h('p', { class: 'gd-note tone-bad', role: 'alert' }, `Không khớp người nào: ${data.unknown.join(', ')}. `,
        'Ô này cần mã người dùng, không phải tên đăng nhập; chép mã ở danh bạ bên dưới.')
      : null,
    data.note
      ? h('p', { class: 'gd-note tone-warn' }, data.note)
      : h('details', { class: 'pc-directory' }, h('summary', {}, `Danh bạ (${data.people.length} người)`), search, list),
  ].filter(Boolean))
  draw()
}
