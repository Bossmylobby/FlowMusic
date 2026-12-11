(() => {
  const $ = id => document.getElementById(id);
  const esc = value => String(value ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  function render(items, target) {
    if (!items || !items.length) { target.innerHTML = '<div class="home-empty">Пока нет треков. Загрузи первый!</div>'; return; }
    target.replaceChildren();
    items.forEach(song => {
      const card = document.createElement('article'); card.className = 'home-track';
      card.innerHTML = `<div class="art"><i class="fas fa-music"></i></div><h3>${esc(song.title || 'Без названия')}</h3><p>${esc(song.artist || 'Неизвестный исполнитель')} · ${esc(song.genre || '')}</p><button type="button">Слушать</button>`;
      card.querySelector('button').addEventListener('click', () => {
        if (window.MusicFlowPlay) window.MusicFlowPlay(song, items);
      });
      target.append(card);
    });
  }
  async function getJSON(url) { const response = await fetch(url, {headers:{'Accept':'application/json'}}); if (!response.ok) throw new Error('HTTP '+response.status); return response.json(); }
  async function init() {
    try {
      const [stats, top, recent] = await Promise.all([getJSON('/api/stats'),getJSON('/api/songs/top?limit=6'),getJSON('/api/songs/new?limit=6')]);
      if (stats.success) { $('stat-songs').textContent=stats.total_songs; $('stat-users').textContent=stats.total_users; $('stat-plays').textContent=stats.total_plays >= 1000 ? (stats.total_plays/1000).toFixed(1)+'k' : stats.total_plays; }
      render(top.songs, $('popular-grid')); render(recent.songs, $('recent-grid'));
    } catch (_) { $('popular-grid').innerHTML='<div class="home-empty">Не удалось загрузить популярные треки.</div>'; $('recent-grid').innerHTML='<div class="home-empty">Не удалось загрузить новые треки.</div>'; }
  }
  init();
})();