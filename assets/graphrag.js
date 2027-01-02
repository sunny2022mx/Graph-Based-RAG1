(() => {
  const readKey = 'graphrag:read:v1';
  const likeKey = 'graphrag:like:v1';
  const dismissKey = 'graphrag:dismiss:v1';
  const datesStorageKey = 'graphrag:dates:v1';
  const get = (key) => { try { return JSON.parse(localStorage.getItem(key) || '[]'); } catch (_) { return []; } };
  const put = (key, value) => { try { localStorage.setItem(key, JSON.stringify([...new Set(value)])); } catch (_) {} };
  const dateKey = (value) => `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, '0')}-${String(value.getDate()).padStart(2, '0')}`;
  const today = dateKey(new Date());
  function updateProgress() {
    const reads = get(readKey), dates = get(datesStorageKey), likes = get(likeKey), dismissed = get(dismissKey);
    document.querySelectorAll('[data-readcount]').forEach((el) => { el.textContent = reads.length; });
    document.querySelectorAll('[data-streak]').forEach((el) => {
      let streak = 0;
      const cursor = new Date(); cursor.setHours(0, 0, 0, 0);
      while (dates.includes(dateKey(cursor))) { streak += 1; cursor.setDate(cursor.getDate() - 1); }
      el.textContent = streak;
    });
    document.querySelectorAll('[data-ring]').forEach((ring) => {
      const ids = (ring.dataset.ids || '').split(',').filter(Boolean);
      const done = ids.filter((id) => reads.includes(id)).length;
      const total = Number(ring.dataset.total || ids.length || 1);
      ring.style.background = `conic-gradient(var(--accent) ${Math.round(done / total * 360)}deg, var(--hair) 0deg)`;
      ring.innerHTML = `<span>${done}/${total}</span>`;
    });
    document.querySelectorAll('[data-pid]').forEach((card) => {
      const id = card.dataset.pid;
      card.classList.toggle('is-read', reads.includes(id));
      card.classList.toggle('is-liked', likes.includes(id));
      card.classList.toggle('is-dismissed', dismissed.includes(id));
      const readButton = card.querySelector('[data-read-toggle]');
      if (readButton) {
        readButton.classList.toggle('on', reads.includes(id));
        readButton.setAttribute('aria-pressed', String(reads.includes(id)));
        readButton.title = reads.includes(id) ? '取消已读' : '标记已读';
      }
      card.querySelectorAll('[data-pref-toggle]').forEach((button) => {
        const set = button.dataset.prefToggle === 'like' ? likes : dismissed;
        button.classList.toggle('on', set.includes(id));
        button.setAttribute('aria-pressed', set.includes(id) ? 'true' : 'false');
      });
    });
    document.querySelectorAll('[data-heat]').forEach((heat) => {
      heat.innerHTML = '';
      const days = new Set(dates);
      for (let i = 111; i >= 0; i -= 1) {
        const d = new Date(); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() - i);
        const key = dateKey(d);
        const cell = document.createElement('i');
        cell.title = key;
        if (days.has(key)) cell.className = 'on2';
        heat.appendChild(cell);
      }
    });
  }
  function countdown() {
    document.querySelectorAll('[data-deadline]').forEach((item) => {
      const value = item.dataset.deadline, output = item.querySelector('[data-countdown]');
      if (!value || !output) return;
      const isAoE = ['AoE', 'UTC-12'].includes(item.dataset.timezone);
      const localDate = isAoE ? new Date(Date.now() - 12 * 3600000).toISOString().slice(0, 10) : today;
      const days = (Date.parse(value) - Date.parse(localDate)) / 86400000;
      item.classList.toggle('past', days < 0);
      output.textContent = days < 0 ? '已截止' : days === 0 ? '今天截止' : `${days} 天内`;
    });
  }
  document.addEventListener('click', (event) => {
    const read = event.target.closest('[data-read-toggle]');
    if (read) {
      const id = read.dataset.readToggle, values = get(readKey);
      const next = values.includes(id) ? values.filter((x) => x !== id) : [...values, id];
      put(readKey, next);
      const dates = get(datesStorageKey); if (!dates.includes(today)) dates.push(today); put(datesStorageKey, dates);
      updateProgress(); filter(); return;
    }
    const pref = event.target.closest('[data-pref-toggle]');
    if (pref) {
      const id = pref.dataset.prefId, key = pref.dataset.prefToggle === 'like' ? likeKey : dismissKey;
      const otherKey = key === likeKey ? dismissKey : likeKey;
      const values = get(key), other = get(otherKey);
      put(key, values.includes(id) ? values.filter((x) => x !== id) : [...values, id]);
      put(otherKey, other.filter((x) => x !== id)); updateProgress(); filter();
    }
  });
  const search = document.querySelector('[data-catalog-search]');
  const category = document.querySelector('[data-catalog-category]');
  const priority = document.querySelector('[data-catalog-priority]');
  const status = document.querySelector('[data-status]');
  const cards = [...document.querySelectorAll('[data-catalog-card]')];
  function filter() {
    const q = (search?.value || '').toLowerCase().trim(), c = category?.value || 'all', p = priority?.value || 'all';
    let visible = 0;
    cards.forEach((card) => {
      const state = status?.value;
      const match = !state ? !card.classList.contains('is-dismissed')
        : state === 'all' || (state === 'unread' ? !card.classList.contains('is-read') : card.classList.contains('is-' + state));
      const ok = match && (!q || card.dataset.keywords.includes(q))
        && (c === 'all' || card.dataset.category === c) && (p === 'all' || card.dataset.priority === p);
      card.hidden = !ok;
      if (ok) visible += 1;
    });
    const count = document.querySelector('[data-catalog-count]'); if (count) count.textContent = `${visible} 篇论文`;
    const empty = document.querySelector('[data-empty]'); if (empty) empty.hidden = visible > 0;
  }
  [search, category, priority, status].forEach((el) => el && el.addEventListener('input', filter));
  window.addEventListener('pageshow', () => { updateProgress(); filter(); });
  window.addEventListener('storage', () => { updateProgress(); filter(); });
  updateProgress(); countdown(); filter();
})();
