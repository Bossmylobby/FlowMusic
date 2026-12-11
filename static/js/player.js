(() => {
    const audio = document.getElementById('mf-audio');
    if (!audio) return;
    const $ = id => document.getElementById(id);
    const els = { title:$('mf-title'), artist:$('mf-artist'), toggle:$('mf-toggle'), seek:$('mf-seek'), elapsed:$('mf-elapsed'), duration:$('mf-duration'), volume:$('mf-volume'), queue:$('mf-queue-list'), panel:$('mf-queue-panel') };
    let songs = [], index = -1, activeSongId = null, shuffled = false, repeat = 'off';
    const favorites = new Set(window.MUSICFLOW_FAVORITES || []);
    const csrf = document.querySelector('meta[name="csrf-token"]')?.content || '';
    const fmt = value => { if (!Number.isFinite(value) || value < 0) return '0:00'; return Math.floor(value/60)+':'+String(Math.floor(value%60)).padStart(2,'0'); };
    try { const v=localStorage.getItem('musicflow-volume'); if(v!==null && Number.isFinite(Number(v))) els.volume.value=String(Math.max(0,Math.min(1,Number(v)))); } catch (_) {}
    audio.volume=Number(els.volume.value);
    function paintFavorite(){ const b=$('mf-favorite'); if(!b)return; const active=index>=0 && favorites.has(Number(songs[index].id)); b.classList.toggle('active',active); b.innerHTML='<i class="'+(active?'fas':'far')+' fa-heart"></i>'; b.title=active?'Убрать из избранного':'Добавить в избранное'; }
    function renderQueue(){ els.queue.replaceChildren(); if(!songs.length){const e=document.createElement('div');e.className='mf-queue-empty';e.textContent='В библиотеке пока нет треков';els.queue.append(e);return;} songs.forEach((song,i)=>{const b=document.createElement('button');b.type='button';b.className='mf-queue-item'+(i===index?' current':'');const n=document.createElement('span');n.textContent=i===index?'▶':String(i+1);const c=document.createElement('span');c.style.minWidth='0';const t=document.createElement('strong');t.textContent=song.title||'Без названия';const a=document.createElement('small');a.textContent=song.artist||'Неизвестный исполнитель';c.append(t,a);b.append(n,c);b.addEventListener('click',()=>play(i));els.queue.append(b);}); }
    function updatePlayButton(){const playing=!audio.paused;els.toggle.innerHTML='<i class="fas fa-'+(playing?'pause':'play')+'"></i>';els.toggle.title=playing?'Пауза':'Воспроизвести';}
    async function play(i){if(i<0||i>=songs.length)return;index=i;const song=songs[i];activeSongId=Number(song.id);els.title.textContent=song.title||'Без названия';els.artist.textContent=song.artist||'Неизвестный исполнитель';audio.src=song.stream_url||('/play/'+song.id);els.seek.value='0';els.elapsed.textContent='0:00';els.duration.textContent='0:00';renderQueue();paintFavorite();try{await audio.play();updatePlayButton();fetch('/api/songs/'+song.id+'/play',{method:'POST',headers:{'X-CSRFToken':csrf,'Accept':'application/json'}}).catch(()=>{});}catch(error){updatePlayButton();console.warn('MusicFlow playback failed:',error);}}
    function step(dir){if(!songs.length)return;if(shuffled&&songs.length>1){let next=index;while(next===index)next=Math.floor(Math.random()*songs.length);play(next);return;}let next=index+dir;if(next<0||next>=songs.length){if(repeat==='all')next=(next+songs.length)%songs.length;else return;}play(next);}
    window.MusicFlowPlay = (song, queue) => {
        if (!song || song.id === undefined) return;
        if (Array.isArray(queue) && queue.length) songs = queue;
        let nextIndex = songs.findIndex(item => Number(item.id) === Number(song.id));
        if (nextIndex < 0) { songs = [song]; nextIndex = 0; }
        if (activeSongId === Number(song.id) && audio.src && !audio.paused) { audio.pause(); return; }
        if (activeSongId === Number(song.id) && audio.src && audio.paused) { audio.play().catch(()=>{}); return; }
        play(nextIndex);
    };
    $('mf-toggle').addEventListener('click',()=>{if(index<0){if(songs.length)play(0);}else if(audio.paused)audio.play().catch(()=>{});else audio.pause();});
    $('mf-prev').addEventListener('click',()=>{if(audio.currentTime>3)audio.currentTime=0;else step(-1);});$('mf-next').addEventListener('click',()=>step(1));
    $('mf-shuffle').addEventListener('click',e=>{shuffled=!shuffled;e.currentTarget.classList.toggle('active',shuffled);});
    $('mf-repeat').addEventListener('click',e=>{repeat=repeat==='off'?'all':repeat==='all'?'one':'off';e.currentTarget.classList.toggle('active',repeat!=='off');e.currentTarget.title=repeat==='one'?'Повтор трека':repeat==='all'?'Повтор очереди':'Повтор выключен';});
    els.seek.addEventListener('input',()=>{if(Number.isFinite(audio.duration)&&audio.duration>0)audio.currentTime=Number(els.seek.value)/1000*audio.duration;});
    els.volume.addEventListener('input',()=>{audio.volume=Number(els.volume.value);try{localStorage.setItem('musicflow-volume',els.volume.value);}catch(_){}});
    audio.addEventListener('loadedmetadata',()=>els.duration.textContent=fmt(audio.duration));audio.addEventListener('timeupdate',()=>{els.elapsed.textContent=fmt(audio.currentTime);if(Number.isFinite(audio.duration)&&audio.duration>0&&!els.seek.matches(':active'))els.seek.value=String(Math.round(audio.currentTime/audio.duration*1000));});audio.addEventListener('play',updatePlayButton);audio.addEventListener('pause',updatePlayButton);audio.addEventListener('ended',()=>{if(repeat==='one'){audio.currentTime=0;audio.play().catch(()=>{});}else step(1);});
    $('mf-open-queue').addEventListener('click',()=>els.panel.classList.toggle('open'));$('mf-close-queue').addEventListener('click',()=>els.panel.classList.remove('open'));
    const fav=$('mf-favorite');if(fav)fav.addEventListener('click',async()=>{if(index<0)return;try{const r=await fetch('/favorites/toggle/'+songs[index].id,{method:'POST',headers:{'X-CSRFToken':csrf,'X-Requested-With':'XMLHttpRequest'}});const d=await r.json();if(!r.ok||!d.success)throw new Error();const id=Number(songs[index].id);if(d.is_favorite)favorites.add(id);else favorites.delete(id);paintFavorite();}catch(_){alert('Не удалось обновить избранное. Попробуй ещё раз.');}});
    fetch('/api/songs?limit=100&sort=date&order=desc').then(r=>{if(!r.ok)throw new Error();return r.json();}).then(data=>{songs=data.songs||[];renderQueue();}).catch(()=>{els.queue.innerHTML='<div class="mf-queue-empty">Не удалось загрузить каталог</div>';});
})();