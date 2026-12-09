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
 * The "Người được phân công" block of an admin page: tick names in the directory and save; only those people may
 * do the job. Until someone saves here, the ids typed in Cấu hình (ô `field`) still apply and are shown.
 * `what` ends "chỉ những người này được …" (e.g. 'cấp số'); `action(person)` may add a button to each row.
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
  const names = (list) => h('ul', { class: 'pc-list' }, list.map((p) => h('li', {}, h('strong', {}, p.display_name), p.job_title ? ` · ${p.job_title}` : '')))
  if (data.note) {
    // No directory: nothing to pick from. Say who is assigned (if Desktiny named them) and how to unblock.
    element.replaceChildren(...[
      h('h2', {}, 'Người được phân công'),
      data.listed.length ? h('p', { class: 'gd-sub' }, `Đang phân công ${data.listed.length} người.`) : h('p', { class: 'gd-note tone-warn' }, `Chưa chọn ai: chưa ai ${what} được.`),
      h('p', { class: 'gd-note tone-warn' }, data.note),
    ])
    return
  }
  const chosen = new Set(data.listed.filter((id) => data.people.some((p) => p.id === id)))
  const search = h('input', { type: 'search', placeholder: 'Tìm theo tên hoặc chức danh…', 'aria-label': 'Tìm người trong danh bạ' })
  const list = h('ul', { class: 'pc-people pc-pick' })
  const count = h('strong', { class: 'pc-count' })
  const status = h('span', { class: 'gd-sub', role: 'status', 'aria-live': 'polite' })
  const save = h('button', { type: 'button', class: 'pc-save' }, 'Lưu phân công')
  let saved = [...chosen].sort().join()
  const dirty = () => [...chosen].sort().join() !== saved || (!data.picked && data.listed.length !== chosen.size)
  const refresh = () => {
    count.textContent = chosen.size ? `Đã chọn ${chosen.size} người` : 'Chưa chọn ai'
    save.disabled = !dirty() && data.picked
  }
  const draw = () => {
    const q = search.value.trim().toLocaleLowerCase('vi')
    const match = (p) => !q || `${p.display_name} ${p.job_title || ''}`.toLocaleLowerCase('vi').includes(q)
    // The chosen first, so a long directory never hides who is on duty.
    const shown = data.people.filter(match)
      .sort((a, b) => (chosen.has(b.id) - chosen.has(a.id)) || a.display_name.localeCompare(b.display_name, 'vi'))
      .slice(0, 80)
    list.replaceChildren(...shown.map((p) => {
      const box = h('input', { type: 'checkbox', checked: chosen.has(p.id), onchange: (event) => {
        if (event.currentTarget.checked) chosen.add(p.id)
        else chosen.delete(p.id)
        status.textContent = ''
        refresh()
      } })
      return h('li', {},
        h('label', { class: 'pc-person' }, box, h('span', {}, p.display_name, p.job_title ? h('small', {}, ` · ${p.job_title}`) : null)),
        action ? h('span', { class: 'pc-actions' }, action(p)) : null)
    }))
    if (!shown.length) list.replaceChildren(h('li', { class: 'gd-sub' }, 'Không có ai khớp.'))
  }
  save.addEventListener('click', async () => {
    save.disabled = true
    status.textContent = 'Đang lưu…'
    try {
      data = await server('/api/quan-tri/phan-cong', { method: 'POST', body: { ids: [...chosen] } })
      saved = [...chosen].sort().join()
      status.textContent = chosen.size ? `Đã lưu phân công cho ${chosen.size} người.` : `Đã lưu. Chưa ai ${what} được.`
      legacy.replaceChildren()
    } catch (error) {
      status.textContent = `Chưa lưu được: ${error.message}`
    }
    refresh()
  })
  search.addEventListener('input', draw)
  const legacy = h('div', {}, ...[
    !data.picked && data.listed.length
      ? h('p', { class: 'gd-note' }, `Đang dùng danh sách gõ ở Cấu hình, ô “${field}”. Lưu ở đây thì danh sách này thay cho ô đó.`)
      : null,
    data.unknown.length
      ? h('p', { class: 'gd-note tone-bad', role: 'alert' }, `Không khớp người nào trong danh bạ: ${data.unknown.join(', ')}. Lưu lại sẽ bỏ các mục này.`)
      : null,
  ].filter(Boolean))
  element.replaceChildren(
    h('h2', {}, 'Người được phân công'),
    h('p', { class: 'gd-sub' }, `Chỉ những người được chọn mới ${what} được. Đánh dấu tên rồi bấm “Lưu phân công”.`),
    legacy,
    h('div', { class: 'pc-bar' }, search, count),
    list,
    h('div', { class: 'pc-bar' }, save, status),
  )
  draw()
  refresh()
}
