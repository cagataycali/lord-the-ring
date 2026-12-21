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
    const n = payload.length
    const pl = n
      ? `<span class="frame__cell frame__cell--payload" title="payload — ${n} byte${n === 1 ? '' : 's'}${len !== n ? ` (header says ${len})` : ''}"><b>${payload.map(hex).join(' ')}</b><small>payload</small><i>${n} B</i></span>`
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


  // ── ring anatomy: the landing's ring render with hotspots that jump to the section that proves each fact.
  // Rendered from JS on purpose: the labels repeat facts already on the page, so they must not count against the scan budget.
  const ANATOMY = {
    protocol: {
      alt: 'The ring, three-quarter view: sensor window on the inner wall, band, radio in the shell',
      spots: [
        { x: 72.5, y: 28.5, n: 1, k: 'PPG window', v: 'HR · SpO₂ · temp — cmd 7 (0x07) opens live heart rate, proven on the metal', href: 'health/' },
        { x: 50, y: 6.5, n: 2, k: 'Radio', v: 'one GATT service 56FF — write 33F3, notify 33F4, MTU 512', href: '#gatt-apk-live' },
        { x: 9, y: 46, n: 3, k: 'Chip', v: 'Dialog / Renesas DA14xxx — SUOTA FEF5 is exposed: never write to it', href: '#radio-chip-advertising-live' },
        { x: 91, y: 46, n: 4, k: 'Advertising', v: 'manufacturer 0x594A "JY", MAC in clear, name = model-last4', href: '#radio-chip-advertising-live' },
        { x: 50, y: 92, n: 5, k: 'Trust', v: 'no checksum, no authentication — whoever connects first, owns it', href: 'framing/' },
      ],
    },
  }
  function anatomy(root) {
    for (const fig of root.querySelectorAll('[data-anatomy]')) {
      const spec = ANATOMY[fig.dataset.anatomy]
      if (!spec || fig.querySelector('.anatomy__stage')) continue
      const finish = sessionStorage.getItem('l-ring') === 'silver' ? 'silver' : 'black'
      const base = fig.dataset.base || '../'
      const spots = spec.spots.map((s) => `<a class="anatomy__spot" href="${s.href}" style="--x:${s.x}%;--y:${s.y}%" data-n="${s.n}" aria-label="${s.n} — ${s.k}: ${s.v}"><span class="anatomy__dot">${s.n}</span></a>`).join('')
      const legend = spec.spots.map((s) => `<li class="anatomy__row" data-n="${s.n}"><a href="${s.href}"><span class="anatomy__num">${s.n}</span><span class="anatomy__k">${s.k}</span><span class="anatomy__v">${s.v}</span></a></li>`).join('')
      fig.innerHTML = `<div class="anatomy__stage"><img src="${base}assets/landing/ring-${finish}.webp" width="1145" height="951" alt="${spec.alt}" fetchpriority="high" decoding="async">${spots}</div><ol class="anatomy__legend">${legend}</ol>`
      const rows = [...fig.querySelectorAll('.anatomy__row')], dots = [...fig.querySelectorAll('.anatomy__spot')]
      const hi = (n) => { for (const el of [...rows, ...dots]) el.classList.toggle('is-hot', n != null && el.dataset.n === String(n)) }
      for (const el of [...rows, ...dots]) {
        el.addEventListener('pointerenter', () => hi(el.dataset.n)); el.addEventListener('pointerleave', () => hi(null))
        el.addEventListener('focusin', () => hi(el.dataset.n)); el.addEventListener('focusout', () => hi(null))
      }
      // hash targets: open the row's <details> if the anchor lives inside one, then land on it
      fig.addEventListener('click', (e) => {
        const a = e.target.closest('a[href^="#"]'); if (!a) return
        const t = root.querySelector(a.getAttribute('href')); if (!t) return
        e.preventDefault(); let d = t.closest('details'); while (d) { d.open = true; d = d.parentElement?.closest('details') }
        history.pushState(null, '', a.getAttribute('href')); t.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
      })
    }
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


  // ── motion: blocks below the fold rise 10px into place once, on first sight. Opt-in (html.m-on) so no-JS / reduced-motion readers
  // get the static page; anything already in view at load is marked immediately so nothing flashes.
  function motion(root) {
    if (!('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const sel = '.card, .anatomy, .admonition, details.admonition, .md-typeset__table, .cards__grid, pre, .mermaid, .steps > li, h2'
    const els = [...root.querySelectorAll(sel)].filter((el) => !el.closest('.m-item') || el.matches('.card'))
    if (!els.length) return
    document.documentElement.classList.add('m-on')
    const io = new IntersectionObserver((entries) => {
      for (const e of entries) if (e.isIntersecting) land(e.target) // land() hands the element back to its own CSS after the rise
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.05 })
    const pending = new Set()
    const land = (el) => { el.classList.add('m-in'); pending.delete(el); io.unobserve(el); setTimeout(() => el.classList.remove('m-item', 'm-in'), 900) }
    // a jump (End key, hash link, fast fling) can skip an element past the viewport without it ever intersecting → sweep whatever is now above the fold
    const sweep = () => { for (const el of pending) if (el.getBoundingClientRect().bottom < 0) land(el); if (!pending.size) removeEventListener('scroll', sweep) }
    addEventListener('scroll', sweep, { passive: true })
    let i = 0
    for (const el of els) {
      el.classList.add('m-item')
      const r = el.getBoundingClientRect()
      if (r.top < innerHeight) { el.classList.add('m-in'); continue }
      el.style.setProperty('--m-d', `${Math.min(i++ % 4, 3) * 40}ms`)
      pending.add(el); io.observe(el)
    }
  }

  function run() {
    const root = document.querySelector('.md-content .md-typeset')
    if (!root || root.closest('.landing')) return
    root.querySelectorAll('code.frame').forEach(frame)
    cards(root)
    steps(root)
    commands(root)
    diagrams(root)
    anatomy(root)
    motion(root)
    // Material renders one unlabeled <nav class="md-code__nav"> per code block → axe landmark-unique; give each its own name
    document.querySelector('.md-search[role="dialog"]:not([aria-label])')?.setAttribute('aria-label', 'Search')
    root.querySelectorAll('.md-code__nav').forEach((n, i) => n.setAttribute('aria-label', `Code block ${i + 1} actions`))
    // a wide table scrolls sideways inside .md-typeset__scrollwrap → keyboard users need to reach it (axe scrollable-region-focusable)
    root.querySelectorAll('.md-typeset__scrollwrap').forEach((w) => { if (w.scrollWidth > w.clientWidth + 1) { w.tabIndex = 0; w.setAttribute('role', 'region'); w.setAttribute('aria-label', 'wide table, scrolls sideways') } })
  }
  if (window.document$?.subscribe) window.document$.subscribe(run)
  else if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run)
  else run()
  window.addEventListener('hashchange', () => { if (location.hash.startsWith('#cmd-')) reveal(document, location.hash.slice(1)) })
})()
