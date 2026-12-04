// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
// One lot as the people inside see it, for the page "Lô hàng" and the block beside a dossier.
import { h } from './mo-rong.js'
import { chip, icon, spark } from './bieu-do.js'

export const TONE = { draft: 'info', published: 'ok', recalled: 'bad' }
const UNIT = { nhiet_do: '°C', do_am: '%' }
const number = (value) => Number(value).toLocaleString('vi-VN', { maximumFractionDigits: 1 })

/** 09:12, 26/11/2026 from the server's time stamp (already Vietnam time). */
export const at = (value) => `${String(value).slice(11, 16)}, ${String(value).slice(0, 10).split('-').reverse().join('/')}`

function entry(e) {
  const s = e.sensor
  return h('li', { class: 'tx-entry' },
    h('strong', {}, e.stage),
    h('p', { class: 'gd-sub' }, `${at(e.at)}, ${e.place || 'chưa ghi địa điểm'}. ${e.by_name} ghi lúc ${at(e.created_at)}.`),
    e.note ? h('p', {}, e.note) : null,
    s ? h('p', { class: 'gd-sub' }, `Thiết bị ${s.thiet_bi}, ${number(s.so_mau)} lần đo: cao nhất ${number(s.cao)}${UNIT[s.chi_so] || ''}, thấp nhất ${number(s.thap)}${UNIT[s.chi_so] || ''}.`) : null,
    s ? spark(s.duong, { width: 220, height: 46, label: `Đường ${s.chi_so} của công đoạn ${e.stage}` }) : null,
    s?.giong_lo.length
      ? h('p', { class: 'gd-note tone-bad', role: 'alert' }, icon('alert', 15),
          `Đường đo gần như trùng với lô ${s.giong_lo.join(', ')} ở một khoảng giờ khác. Hai mẻ thật không bao giờ trùng như vậy: kiểm tra xem số đo có bị dùng lại không.`)
      : null)
}

export function lotView(lot) {
  return h('article', { 'aria-label': `Lô ${lot.code}` },
    h('div', { class: 'tx-head' }, h('span', { class: 'tx-code' }, lot.code), chip(lot.state_label, TONE[lot.state])),
    h('strong', {}, lot.product.name),
    h('dl', { class: 'tx-facts' },
      [['Số lượng', lot.quantity], ['Hạn dùng', lot.expires.split('-').reverse().join('/')], ['Số sê-ri', lot.serial], ['Người tạo', lot.created_by],
        ['Công bố', lot.published_at && at(lot.published_at)], ['Dấu niêm', lot.seal], ['Lý do thu hồi', lot.reason]]
        .filter(([, value]) => value).flatMap(([label, value]) => [h('dt', {}, label), h('dd', {}, value)])),
    lot.broken_at
      ? h('p', { class: 'gd-note tone-bad', role: 'alert' }, icon('alert', 15), `Chuỗi nhật ký không khớp từ dòng ${lot.broken_at}: dữ liệu đã bị sửa ngoài phần mềm.`)
      : null,
    lot.state === 'draft'
      ? lot.missing.length
        ? h('div', { class: 'gd-note tone-warn' }, icon('alert', 15), h('div', {}, 'Chưa đủ để công bố:', h('ul', { class: 'tx-missing' }, lot.missing.map((m) => h('li', {}, m)))))
        : h('p', { class: 'gd-note tone-ok' }, icon('check', 15), 'Đã đủ thông tin. Lô được công bố khi quy trình “Công bố lô hàng” duyệt xong.')
      : null,
    lot.entries.length ? h('ol', { class: 'gd-timeline' }, lot.entries.map(entry)) : h('p', { class: 'gd-sub' }, 'Nhật ký chưa có dòng nào.'))
}
