/* docs.js — progressive enhancers for the docs chapter (not the landing). No dependencies, ~4 KB.
   1. <code class="frame">FE FC 07 00 01 00 01 00 00 00</code>  →  labelled byte diagram (magic · cmd · total · idx · len · payload)
      Source stays a one-liner: `FE FC 07 00 …`{.frame}   optional {.frame data-dir="tx|rx" data-note="open heart rate"}
   2. <div class="cards" markdown> table </div> → a grid of cards (col 1 = title, col 2 = where, col 3 = body; the row's last link = the card's link)
   3. h2 "3. Talk to it" → numbered step with a connecting rule (any page)
   4. tables whose first header is `cmd` → row anchors (#cmd-37), mono id column, status pills, a filter box when the page has > 12 rows
   Everything degrades to the plain markup without JS. Re-runs on Material's instant navigation (document$). */
(() => {
  const FIELDS = [
    ['magic', 2, 'magic — always FE FC (0xFCFE little-endian)'],
    ['cmd', 2, 'command id, u16 LE — decimal in the tables'],
    ['total', 2, 'packets in this logical message — requests: 1'],
    ['idx', 2, '1-based packet index — requests: 1'],
    ['len', 2, 'payload length N, u16 LE'],
  ]
  const u16 = (b, i) => (b[i] ?? 0) | ((b[i + 1] ?? 0) << 8)
  const hex = (n) => n.toString(16).toUpperCase().padStart(2, '0')

  function frame(code) {
    const bytes = (code.textContent.match(/[0-9a-fA-F]{2}/g) || []).map((h) => parseInt(h, 16))
    if (bytes.length < 10 || bytes[0] !== 0xfe || bytes[1] !== 0xfc) return
    const cmd = u16(bytes, 2), total = u16(bytes, 4), idx = u16(bytes, 6), len = u16(bytes, 8)
    const payload = bytes.slice(10)
    const dir = code.dataset.dir
    const el = document.createElement('div')
    el.className = 'frame' + (dir ? ` frame--${dir}` : '')
    el.setAttribute('role', 'img')
    el.setAttribute('aria-label', `${dir === 'rx' ? 'reply' : dir === 'tx' ? 'request' : 'frame'}: cmd ${cmd}, total ${total}, index ${idx}, len ${len}, payload ${payload.map(hex).join(' ') || 'empty'}`)
    let off = 0
    const cells = FIELDS.map(([name, size, tip]) => {
      const raw = bytes.slice(off, off + size), val = name === 'magic' ? 'FE FC' : u16(bytes, off)
      const sub = name === 'cmd' ? `${val} (0x${hex(val)})` : String(val)
      off += size
      return `<span class="frame__cell frame__cell--${name}" title="${tip}"><b>${raw.map(hex).join(' ')}</b><small>${name}</small><i>${sub}</i></span>`
    })
    const pl = payload.length
      ? `<span class="frame__cell frame__cell--payload" title="payload — ${pl} byte${pl === 1 ? '' : 's'}${len !== pl ? ` (header says ${len})` : ''}"><b>${payload.map(hex).join(' ')}</b><small>payload</small><i>${pl} B</i></span>`
      : `<span class="frame__cell frame__cell--payload frame__cell--empty" title="no payload"><b>∅</b><small>payload</small><i>0 B</i></span>`
    el.innerHTML = (dir ? `<span class="frame__dir" aria-hidden="true">${dir === 'rx' ? '⇠' : '⇢'}</span>` : '') + cells.join('') + pl
    if (code.dataset.note) el.insertAdjacentHTML('beforeend', `<span class="frame__note">${code.dataset.note}</span>`)
    const host = code.parentElement
    if (host && host.tagName === 'P' && host.childNodes.length === 1) host.replaceWith(el)
    else code.replaceWith(el)
  }

  const PILLS = [
    [/✅/, 'live', 'proven live'], [/📡/, 'air', 'seen on the air'], [/📖/, 'apk', 'APK-only'], [/⛔/, 'dead', 'never send'],
  ]
  function pills(td) {
    for (const [re, cls, label] of PILLS) {
      if (!re.test(td.textContent)) continue
      const rest = td.innerHTML.replace(re, '').replace(/^\s*(<strong>)?\s*\[(LIVE|CAPTURE|APK)\]\s*(<\/strong>)?/, '').trim()
      td.innerHTML = `<span class="pill pill--${cls}">${label}</span>${rest ? ` <span class="pill__rest">${rest}</span>` : ''}`
      td.classList.add('cell--status')
      return
    }
  }
  function commands(root) {
    const tables = [...root.querySelectorAll('table')].filter((t) => /^cmd\b/i.test(t.tHead?.rows[0]?.cells[0]?.textContent.trim() || ''))
    if (!tables.length) return
    let rows = 0
    for (const t of tables) {
      t.dataset.cmd = ''
      const head = [...t.tHead.rows[0].cells].map((c) => c.textContent.trim().toLowerCase())
      const statusCol = head.findIndex((h) => h.startsWith('status'))
      for (const tr of t.tBodies[0].rows) {
        rows++
        const id = tr.cells[0]
        id.classList.add('cell--id')
        const n = id.textContent.match(/\d+/)
        if (n && !tr.id) { tr.id = `cmd-${n[0]}`; id.innerHTML = `<a class="cmd-anchor" href="#cmd-${n[0]}" aria-label="link to command ${n[0]}">${id.innerHTML}</a>` }
        if (statusCol >= 0 && tr.cells[statusCol]) pills(tr.cells[statusCol])
        for (const c of tr.cells) c.innerHTML = c.innerHTML.replace(/ → /g, ' <span class="arrow" aria-label="then">⇢</span> ')
      }
    }
    if (rows > 12 && !root.querySelector('.cmd-filter')) filter(root, tables)
    if (location.hash.startsWith('#cmd-')) reveal(root, location.hash.slice(1))
  }
  function filter(root, tables) {
    const box = document.createElement('div')
    box.className = 'cmd-filter'
    box.innerHTML = `<label><span class="cmd-filter__label">filter</span><input type="search" placeholder="id, name, payload field… (e.g. 37, sleep, ts6)" autocomplete="off" spellcheck="false" /></label><output aria-live="polite"></output>`
    tables[0].closest('.md-typeset__table, table').before(box)
    const input = box.querySelector('input'), out = box.querySelector('output')
    const all = tables.flatMap((t) => [...t.tBodies[0].rows])
    const apply = () => {
      const q = input.value.trim().toLowerCase()
      let hits = 0
      for (const tr of all) { const hit = !q || tr.textContent.toLowerCase().includes(q); tr.hidden = !hit; if (hit) hits++ }
      for (const t of tables) {
        const any = [...t.tBodies[0].rows].some((r) => !r.hidden)
        const wrap = t.closest('.md-typeset__table') || t
        wrap.classList.toggle('is-empty', !any)
        const det = t.closest('details')
        if (det && q) det.open = any
      }
      out.textContent = q ? `${hits} of ${all.length} rows` : ''
    }
    input.addEventListener('input', apply)
    input.addEventListener('keydown', (e) => { if (e.key === 'Escape') { input.value = ''; apply() } })
  }
  function reveal(root, id) {
    const tr = root.querySelector('#' + CSS.escape(id))
    if (!tr) return
    let d = tr.closest('details'); while (d) { d.open = true; d = d.parentElement?.closest('details') }
    tr.classList.add('is-target')
    requestAnimationFrame(() => tr.scrollIntoView({ block: 'center' }))
  }

  function cards(root) {
    for (const wrap of root.querySelectorAll('.cards')) {
      const table = wrap.querySelector('table')
      if (!table || wrap.querySelector('.card')) continue
      const grid = document.createElement('div')
      grid.className = 'cards__grid'
      for (const tr of table.tBodies[0].rows) {
        const [c0, c1, ...rest] = [...tr.cells]
        const links = [...tr.querySelectorAll('a[href]')]
        const link = links.at(-1)
        const card = document.createElement(link ? 'a' : 'div')
        card.className = 'card'
        if (link) card.href = link.getAttribute('href')
        const body = rest.length ? rest.at(-1) : null
        if (body && link && body.contains(link)) { link.remove(); body.innerHTML = body.innerHTML.replace(/\s*(→|⇢)\s*$/, '') }
        card.innerHTML = `<p class="card__title">${c0.innerHTML}</p>` + (c1 ? `<p class="card__where">${c1.innerHTML}</p>` : '') + (body ? `<p class="card__body">${body.innerHTML}</p>` : '')
          + (link ? `<span class="card__go" aria-hidden="true">${link.textContent.trim()} ⇢</span>` : '')
        grid.append(card)
      }
      wrap.append(grid)
      ;(table.closest('.md-typeset__scrollwrap') || table.closest('.md-typeset__table') || table).style.display = 'none'
    }
  }
  function steps(root) {
    const hs = [...root.querySelectorAll('h2')].filter((h) => /^\d+\.\s/.test(h.textContent.trim()))
    if (hs.length < 3) return
    hs.forEach((h, i) => {
      const m = h.textContent.trim().match(/^(\d+)\.\s*/)
      h.classList.add('step')
      h.dataset.step = m[1]
      const t = h.firstChild
      if (t && t.nodeType === 3) t.textContent = t.textContent.replace(/^\s*\d+\.\s*/, '')
      if (i === hs.length - 1) h.classList.add('step--last')
    })
  }

  function diagrams(root) {
    const hosts = [...root.querySelectorAll('.mermaid')]
    if (!hosts.length) return
    let tries = 0
    const tick = () => {
      let pending = false
      for (const h of hosts) {
        if (!h.isConnected) { pending = true; continue }               // Material swaps the element after render
        const wide = h.scrollWidth > h.clientWidth + 8
        h.classList.toggle('is-scrollable', wide)
        if (wide && !h.parentElement.classList.contains('diagram')) {   // the host owns a closed shadow root → children never render; hint goes on a wrapper
          const wrap = document.createElement('div'); wrap.className = 'diagram'
          h.replaceWith(wrap); wrap.append(h)
          wrap.insertAdjacentHTML('beforeend', '<span class="mermaid__hint" aria-hidden="true">scroll ⇢</span>')
          h.addEventListener('scroll', () => wrap.classList.toggle('is-scrolled', h.scrollLeft > 24), { passive: true })
        }
      }
      if (pending) { hosts.splice(0, hosts.length, ...root.querySelectorAll('.mermaid')) }
      if (++tries < 30) setTimeout(tick, 250)
    }
    tick()
  }

  function run() {
    const root = document.querySelector('.md-content .md-typeset')
    if (!root || root.closest('.landing')) return
    root.querySelectorAll('code.frame').forEach(frame)
    cards(root)
    steps(root)
    commands(root)
    diagrams(root)
  }
  if (window.document$?.subscribe) window.document$.subscribe(run)
  else if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run)
  else run()
  window.addEventListener('hashchange', () => { if (location.hash.startsWith('#cmd-')) reveal(document, location.hash.slice(1)) })
})()
