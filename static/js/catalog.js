let searchTimer = null;
const PAGE_SIZE = 50;
let currentOffset = 0, totalTracks = 0, requestVersion = 0, queue = [];
const tracksEl = document.getElementById('tracks');
const infoEl = document.getElementById('info');
const moreButton = document.getElementById('load-more');
const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || '';

async function loadTracks(reset = true) {
  const requestId = ++requestVersion;
  if (reset) { currentOffset = 0; tracksEl.innerHTML = '<div class="state"><div class="spinner"></div><p>Загрузка…</p></div>'; queue = []; }
  moreButton.disabled = true; moreButton.textContent = 'Загрузка…';
  const params = new URLSearchParams({limit:String(PAGE_SIZE),offset:String(currentOffset)});
  const search = document.getElementById('search').value.trim();
  const genre = document.getElementById('genre').value;
  const sortValue = document.getElementById('sort').value.split('_');
  if (search) params.set('search', search);
  if (genre) params.set('genre', genre);
  params.set('sort', sortValue[0]); params.set('order', sortValue[1] || 'desc');
  try {
    const response = await fetch('/api/songs?' + params.toString(), {headers:{'Accept':'application/json'}});
    if (!response.ok) throw new Error('Не удалось загрузить каталог (' + response.status + ')');
    const data = await response.json();
    if (requestId !== requestVersion) return;
    if (!data.success) throw new Error(data.error || 'Ошибка каталога');
    totalTracks = Number(data.total || 0);
    if (reset) tracksEl.replaceChildren();
    queue = reset ? (data.songs || []) : queue.concat(data.songs || []);
    renderTracks(data.songs || [], !reset);
    currentOffset += (data.songs || []).length;
    infoEl.textContent = `Найдено: ${totalTracks} · Показано: ${currentOffset}`;
    moreButton.style.display = currentOffset < totalTracks ? 'block' : 'none';
    moreButton.disabled = false; moreButton.textContent = 'Загрузить ещё';
    if (!totalTracks) tracksEl.innerHTML = '<div class="state"><i class="fas fa-music"></i><p>По твоему запросу ничего не найдено.</p></div>';
  } catch (error) {
    if (requestId !== requestVersion) return;
    if (reset) tracksEl.replaceChildren();
    const state = document.createElement('div'); state.className = 'state';
    const message = document.createElement('p'); message.textContent = error.message || 'Ошибка загрузки'; state.append(message); tracksEl.append(state);
    moreButton.disabled = false; moreButton.textContent = 'Повторить'; moreButton.style.display = 'block';
  }
}

function renderTracks(items, append = false) {
  if (!append) tracksEl.replaceChildren();
  items.forEach((song, i) => {
    const row = document.createElement('div'); row.className = 'track-item'; row.id = 'row-' + song.id;
    const cells = [String(currentOffset + i + 1), song.title || 'Без названия', song.artist || 'Неизвестный исполнитель', song.genre || '—', String(song.plays || 0)];
    row.innerHTML = `<div class="t-num">${cells[0]}</div><div><div class="t-title"></div><div class="t-artist-sub"></div></div><div class="t-artist"></div><div class="t-genre"><span></span></div><div class="t-plays"></div><div class="t-actions"><button class="act-btn play" type="button"><i class="fas fa-play"></i><span>Слушать</span></button></div>`;
    row.querySelector('.t-title').textContent = cells[1]; row.querySelector('.t-artist-sub').textContent = cells[2];
    row.querySelector('.t-artist').textContent = cells[2]; row.querySelector('.t-genre span').textContent = cells[3]; row.querySelector('.t-plays').textContent = cells[4];
    row.querySelector('button').addEventListener('click', () => { if (window.MusicFlowPlay) window.MusicFlowPlay(song, queue); });
    tracksEl.append(row);
  });
}

async function loadGenres() {
  try {
    const response = await fetch('/api/genres'); if (!response.ok) return;
    const data = await response.json(); if (!data.success) return;
    const select = document.getElementById('genre');
    (data.genres || []).forEach(item => { const option = document.createElement('option'); option.value=item.genre; option.textContent=`${item.genre} (${item.count})`; select.append(option); });
  } catch (_) {}
}

document.getElementById('search').addEventListener('input', () => { clearTimeout(searchTimer); searchTimer=setTimeout(()=>loadTracks(true),300); });
document.getElementById('genre').addEventListener('change',()=>loadTracks(true));
document.getElementById('sort').addEventListener('change',()=>loadTracks(true));
moreButton.addEventListener('click',()=>loadTracks(false));
loadGenres(); loadTracks(true);