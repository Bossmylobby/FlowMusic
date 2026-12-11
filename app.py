"""
MusicFlow — Flask-приложение для загрузки и прослушивания музыки.
Локальная библиотека + WTForms + Flask-Login.
"""
import sys  # Нужен для проверки запуска тестов
from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, send_from_directory, jsonify, abort
)
from flask_login import (
    LoginManager, login_user, logout_user,
    login_required, current_user
)
from flask_wtf.csrf import CSRFProtect, CSRFError
from werkzeug.utils import secure_filename
from sqlalchemy.exc import IntegrityError
from dotenv import load_dotenv
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import os
import uuid

from models import db, Users, Song, Playlist, PlaylistTrack, Favorite
from forms import LoginForm, RegistrationForm, UploadForm

# ──────────────────────────────────────────────────────────────
#  БАЗОВЫЙ ПУТЬ (локально + Render / PythonAnywhere)
# ──────────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, '.env'))

# ──────────────────────────────────────────────────────────────
#  КОНФИГУРАЦИЯ
# ──────────────────────────────────────────────────────────────

app = Flask(__name__)

_secret = os.environ.get('SECRET_KEY', '').strip()
if not _secret or _secret.startswith('replace-this') or len(_secret) < 32:
    if os.environ.get('FLASK_DEBUG', '0') != '1':
        raise RuntimeError(
            'Задай SECRET_KEY длиной не менее 32 символов в .env. '
            'Сгенерировать: python -c "import secrets; print(secrets.token_hex(32))"'
        )
    import secrets
    _secret = secrets.token_hex(32)
    print('[!] Используется временный SECRET_KEY для локальной разработки.')

app.config.update(
    SECRET_KEY=_secret,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=os.environ.get('FLASK_ENV') == 'production',
)

# Абсолютный путь к БД
os.makedirs(os.path.join(BASE_DIR, 'instance'), exist_ok=True)

# ГЛАВНАЯ ЗАЩИТА: Если запущены тесты (pytest), используем базу в памяти.
# Если обычный запуск — используем реальный файл music.db
if 'pytest' in sys.modules:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = (
        'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'music.db')
    )

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'static', 'music')
app.config['ALLOWED_EXTENSIONS'] = {'mp3', 'wav', 'ogg'}
app.config['MAX_CONTENT_LENGTH'] = 15 * 1024 * 1024  # 15 МБ
app.config['WTF_CSRF_TIME_LIMIT'] = 3600

db.init_app(app)
csrf = CSRFProtect(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Пожалуйста, войдите в систему.'
login_manager.login_message_category = 'info'

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(Users, int(user_id))
    except (TypeError, ValueError):
        return None


# ──────────────────────────────────────────────────────────────
#  RATE-LIMIT (in-memory)
# ──────────────────────────────────────────────────────────────

login_attempts: dict[str, list] = defaultdict(list)
MAX_ATTEMPTS = 5
BLOCK_MINUTES = 15


def get_client_ip() -> str:
    return request.remote_addr or 'unknown'


def is_ip_blocked(ip: str) -> bool:
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=BLOCK_MINUTES)
    login_attempts[ip] = [t for t in login_attempts[ip] if t > cutoff]
    return len(login_attempts[ip]) >= MAX_ATTEMPTS


def record_failed_attempt(ip: str) -> None:
    login_attempts[ip].append(datetime.now(timezone.utc))


def clear_attempts(ip: str) -> None:
    login_attempts.pop(ip, None)


# ──────────────────────────────────────────────────────────────
#  SECURITY HEADERS
# ──────────────────────────────────────────────────────────────

@app.after_request
def set_security_headers(response):
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
    return response


@app.errorhandler(CSRFError)
def handle_csrf_error(e):
    if request.accept_mimetypes.best == 'application/json':
        return jsonify({'success': False, 'error': 'CSRF-токен недействителен или устарел.'}), 400
    return 'CSRF token недействителен или устарел. Обнови страницу и попробуй снова.', 400


@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()  # Важно: откатываем транзакции при ошибке базы данных!
    return render_template('500.html'), 500

@app.errorhandler(413)
def request_entity_too_large(error):
    flash('Файл слишком большой. Максимальный размер: 15 МБ.', 'error')
    return redirect(url_for('upload'))
# ──────────────────────────────────────────────────────────────
#  ВСПОМОГАТЕЛЬНЫЕ
# ──────────────────────────────────────────────────────────────

def safe_redirect_url() -> str:
    next_url = request.args.get('next') or request.form.get('next', '')
    if next_url and next_url.startswith('/') and not next_url.startswith('//') and '\\' not in next_url:
        return next_url
    return url_for('home')


def sanitize_text(value: str, max_len: int = 100) -> str:
    return (value or '').strip()[:max_len]


# ──────────────────────────────────────────────────────────────
#  СТРАНИЦЫ
# ──────────────────────────────────────────────────────────────

@app.route('/')
def home():
    popular_songs = Song.query.order_by(Song.plays.desc()).limit(6).all()
    recent_songs = Song.query.order_by(Song.upload_date.desc()).limit(6).all()
    return render_template(
        'index.html',
        popular_songs=popular_songs,
        recent_songs=recent_songs,
        total_songs=Song.query.count(),
        total_users=Users.query.count(),
    )


@app.route('/music')
def show_music():
    songs = Song.query.all()
    return render_template('music.html', songs=songs)


@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    form = UploadForm()
    if form.validate_on_submit():
        file = form.file.data
        safe_name = secure_filename(file.filename or '')
        if '.' not in safe_name:
            flash('Не удалось определить формат аудиофайла.', 'error')
            return render_template('upload.html', form=form), 400
        original_ext = safe_name.rsplit('.', 1)[-1].lower()
        if original_ext not in app.config['ALLOWED_EXTENSIONS']:
            flash('Этот формат аудио не поддерживается.', 'error')
            return render_template('upload.html', form=form), 400
        filename = f'{uuid.uuid4().hex}.{original_ext}'
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        try:
            file.save(filepath)
            song = Song(
                title=sanitize_text(form.title.data),
                artist=sanitize_text(form.artist.data),
                genre=form.genre.data,
                duration=form.duration.data.strip(),
                filename=filename,
                user_id=current_user.id,
            )
            db.session.add(song)
            db.session.commit()
        except Exception:
            db.session.rollback()
            if os.path.exists(filepath):
                os.remove(filepath)
            app.logger.exception('Не удалось сохранить загруженный трек')
            flash('Не удалось сохранить трек. Попробуй ещё раз.', 'error')
            return render_template('upload.html', form=form), 500
        flash('Трек успешно загружен!', 'success')
        return redirect(url_for('show_music'))
     # Защита от спама: не больше 100 треков на пользователя
    if current_user.songs.count() >= 100:
        flash('Вы достигли лимита в 100 треков. Удалите старые, чтобы загрузить новые.', 'error')
        return redirect(url_for('profile'))

    return render_template('upload.html', form=form)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))

    form = RegistrationForm()
    if form.validate_on_submit():
        user = Users(
            username=form.username.data.strip(),
            email=form.email.data.strip().lower(),
        )
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash('Такое имя пользователя или email уже заняты.', 'error')
            return render_template('register.html', form=form), 409
        login_user(user)
        flash('Регистрация успешна! Добро пожаловать!', 'success')
        return redirect(url_for('home'))

    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))

    form = LoginForm()
    if form.validate_on_submit():
        ip = get_client_ip()

        if is_ip_blocked(ip):
            flash(
                f'Слишком много неудачных попыток. '
                f'Попробуйте через {BLOCK_MINUTES} минут.',
                'error',
            )
            return render_template('login.html', form=form)

        user = Users.query.filter_by(username=form.username.data.strip()).first()
        if user and user.check_password(form.password.data):
            clear_attempts(ip)
            login_user(user, remember=form.remember.data)
            flash('Вход выполнен успешно!', 'success')
            return redirect(safe_redirect_url())

        record_failed_attempt(ip)
        left = MAX_ATTEMPTS - len(login_attempts[ip])
        if left <= 2:
            flash(
                f'Неверное имя пользователя или пароль. '
                f'Осталось попыток: {max(0, left)}',
                'error',
            )
        else:
            flash('Неверное имя пользователя или пароль', 'error')

    return render_template('login.html', form=form)


@app.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('home'))


@app.route('/play/<int:song_id>')
def play_song(song_id):
    song = db.session.get(Song, song_id)
    if song is None:
        abort(404)

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], song.filename or '')
    if not song.filename or not os.path.isfile(filepath):
        abort(404)

    return send_from_directory(app.config['UPLOAD_FOLDER'], song.filename)


@app.route('/api/songs/<int:song_id>/play', methods=['POST'])
def api_count_play(song_id):
    song = db.session.get(Song, song_id)
    if not song:
        return jsonify({'success': False, 'error': 'Трек не найден'}), 404
    path = os.path.join(app.config['UPLOAD_FOLDER'], song.filename or '')
    if not song.filename or not os.path.isfile(path):
        return jsonify({'success': False, 'error': 'Файл отсутствует'}), 404
    db.session.query(Song).filter_by(id=song.id).update({Song.plays: db.func.coalesce(Song.plays, 0) + 1})
    db.session.commit()
    db.session.refresh(song)
    return jsonify({'success': True, 'plays': song.plays})


@app.route('/profile')
@login_required
def profile():
    user_songs = current_user.songs.order_by(Song.upload_date.desc()).all()
    return render_template('profile.html', user_songs=user_songs)


# ──────────────────────────────────────────────────────────────
#  ПОЛНОЭКРАННЫЙ ПЛЕЕР, ПЛЕЙЛИСТЫ И ИЗБРАННОЕ
# ──────────────────────────────────────────────────────────────

def owned_playlist_or_404(playlist_id: int) -> Playlist:
    playlist = db.session.get(Playlist, playlist_id)
    if playlist is None or playlist.user_id != current_user.id:
        abort(404)
    return playlist


@app.route('/playlists', methods=['GET', 'POST'])
@login_required
def playlists():
    if request.method == 'POST':
        name = sanitize_text(request.form.get('name'), 60)
        description = sanitize_text(request.form.get('description'), 240)
        if not name:
            flash('Укажи название плейлиста.', 'error')
        else:
            playlist = Playlist(name=name, description=description, user_id=current_user.id)
            db.session.add(playlist)
            db.session.commit()
            flash('Плейлист создан!', 'success')
            return redirect(url_for('playlist_detail', playlist_id=playlist.id))
    user_playlists = Playlist.query.filter_by(user_id=current_user.id).order_by(Playlist.created_at.desc()).all()
    return render_template('playlists.html', playlists=user_playlists)


@app.route('/playlists/<int:playlist_id>')
@login_required
def playlist_detail(playlist_id):
    playlist = owned_playlist_or_404(playlist_id)
    tracks = [link.song for link in playlist.tracks if link.song is not None]
    songs = Song.query.order_by(Song.title.asc()).all()
    existing_ids = {song.id for song in tracks}
    available_songs = [song for song in songs if song.id not in existing_ids]
    return render_template('playlist_detail.html', playlist=playlist, tracks=tracks, available_songs=available_songs)


@app.route('/playlists/<int:playlist_id>/add', methods=['POST'])
@login_required
def playlist_add_track(playlist_id):
    playlist = owned_playlist_or_404(playlist_id)
    song_id = request.form.get('song_id', type=int)
    song = db.session.get(Song, song_id) if song_id else None
    if song is None:
        flash('Выбери существующий трек.', 'error')
    elif PlaylistTrack.query.filter_by(playlist_id=playlist.id, song_id=song.id).first():
        flash('Этот трек уже есть в плейлисте.', 'info')
    else:
        position = db.session.query(db.func.max(PlaylistTrack.position)).filter_by(playlist_id=playlist.id).scalar()
        db.session.add(PlaylistTrack(playlist_id=playlist.id, song_id=song.id, position=(position or 0) + 1))
        db.session.commit()
        flash('Трек добавлен в плейлист.', 'success')
    return redirect(url_for('playlist_detail', playlist_id=playlist.id))


@app.route('/playlists/<int:playlist_id>/remove/<int:song_id>', methods=['POST'])
@login_required
def playlist_remove_track(playlist_id, song_id):
    playlist = owned_playlist_or_404(playlist_id)
    link = PlaylistTrack.query.filter_by(playlist_id=playlist.id, song_id=song_id).first()
    if link:
        db.session.delete(link)
        db.session.commit()
        flash('Трек удалён из плейлиста.', 'success')
    return redirect(url_for('playlist_detail', playlist_id=playlist.id))


@app.route('/playlists/<int:playlist_id>/delete', methods=['POST'])
@login_required
def playlist_delete(playlist_id):
    playlist = owned_playlist_or_404(playlist_id)
    db.session.delete(playlist)
    db.session.commit()
    flash('Плейлист удалён.', 'success')
    return redirect(url_for('playlists'))


@app.route('/favorites')
@login_required
def favorites_page():
    favorites = Favorite.query.filter_by(user_id=current_user.id).order_by(Favorite.created_at.desc()).all()
    songs = [item.song for item in favorites if item.song is not None]
    return render_template('favorites.html', songs=songs)


@app.route('/favorites/toggle/<int:song_id>', methods=['POST'])
@login_required
def favorite_toggle(song_id):
    song = db.session.get(Song, song_id)
    if song is None:
        abort(404)
    favorite = Favorite.query.filter_by(user_id=current_user.id, song_id=song.id).first()
    if favorite:
        db.session.delete(favorite)
        message = 'Трек удалён из избранного.'
    else:
        db.session.add(Favorite(user_id=current_user.id, song_id=song.id))
        message = 'Трек добавлен в избранное.'
    db.session.commit()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': True, 'is_favorite': favorite is None})
    flash(message, 'success')
    return redirect(request.referrer if request.referrer and request.referrer.startswith('/') and not request.referrer.startswith('//') else url_for('favorites_page'))


# ──────────────────────────────────────────────────────────────
#  ИНИЦИАЛИЗАЦИЯ БД
# ──────────────────────────────────────────────────────────────

def init_db():
    with app.app_context():
        db.create_all()


# ──────────────────────────────────────────────────────────────
#  API — helpers
# ──────────────────────────────────────────────────────────────

def song_to_dict(song: Song) -> dict:
    return {
        'id': song.id,
        'title': song.title,
        'artist': song.artist,
        'genre': song.genre,
        'duration': song.duration,
        'filename': song.filename,
        'plays': song.plays,
        'upload_date': song.upload_date.isoformat() if song.upload_date else None,
        'user_id': song.user_id,
        'stream_url': f'/play/{song.id}',
    }


def api_error(message: str, status: int = 400):
    return jsonify({'success': False, 'error': message}), status


# ──────────────────────────────────────────────────────────────
#  API — треки
# ──────────────────────────────────────────────────────────────

@app.route('/api/songs', methods=['GET'])
def api_get_songs():
    limit = request.args.get('limit', default=50, type=int)
    offset = request.args.get('offset', default=0, type=int)
    limit = min(max(limit or 50, 1), 100)
    offset = max(offset or 0, 0)

    sort = request.args.get('sort', default='date')
    order = request.args.get('order', default='desc').lower()
    genre = (request.args.get('genre') or '').strip()[:50]
    search = (request.args.get('search') or '').strip()[:100]

    query = Song.query

    if genre:
        query = query.filter(Song.genre.ilike(f'%{genre}%'))
    if search:
        query = query.filter(
            db.or_(
                Song.title.ilike(f'%{search}%'),
                Song.artist.ilike(f'%{search}%'),
            )
        )

    sort_map = {
        'plays': Song.plays,
        'date': Song.upload_date,
        'title': Song.title,
        'artist': Song.artist,
    }
    sort_col = sort_map.get(sort, Song.upload_date)
    query = query.order_by(sort_col.desc() if order == 'desc' else sort_col.asc(), Song.id.asc())

    total = query.count()
    songs = query.offset(offset).limit(limit).all()

    return jsonify({
        'success': True,
        'total': total,
        'count': len(songs),
        'offset': offset,
        'songs': [song_to_dict(s) for s in songs],
    })


@app.route('/api/songs/<int:song_id>', methods=['GET'])
def api_get_song(song_id):
    song = db.session.get(Song, song_id)
    if not song:
        return api_error('Трек не найден', 404)
    return jsonify({'success': True, 'song': song_to_dict(song)})


@app.route('/api/songs/top', methods=['GET'])
def api_top_songs():
    limit = min(max(request.args.get('limit', default=10, type=int) or 10, 1), 100)
    songs = Song.query.order_by(Song.plays.desc()).limit(limit).all()
    return jsonify({
        'success': True,
        'count': len(songs),
        'songs': [song_to_dict(s) for s in songs],
    })


@app.route('/api/songs/new', methods=['GET'])
def api_new_songs():
    limit = min(max(request.args.get('limit', default=10, type=int) or 10, 1), 100)
    songs = Song.query.order_by(Song.upload_date.desc()).limit(limit).all()
    return jsonify({
        'success': True,
        'count': len(songs),
        'songs': [song_to_dict(s) for s in songs],
    })


@app.route('/api/genres', methods=['GET'])
def api_genres():
    results = (
        db.session.query(Song.genre, db.func.count(Song.id).label('count'))
        .group_by(Song.genre)
        .all()
    )
    genres = [{'genre': r.genre, 'count': r.count} for r in results]
    return jsonify({'success': True, 'genres': genres})


@app.route('/api/stats', methods=['GET'])
def api_stats():
    total_songs = Song.query.count()
    total_users = Users.query.count()
    total_plays = db.session.query(db.func.sum(Song.plays)).scalar() or 0
    top_song = Song.query.order_by(Song.plays.desc()).first()
    top_genre = (
        db.session.query(Song.genre, db.func.count(Song.id).label('c'))
        .group_by(Song.genre)
        .order_by(db.desc('c'))
        .first()
    )
    return jsonify({
        'success': True,
        'total_songs': total_songs,
        'total_users': total_users,
        'total_plays': total_plays,
        'top_song': song_to_dict(top_song) if top_song else None,
        'top_genre': top_genre[0] if top_genre else None,
    })


# ──────────────────────────────────────────────────────────────
#  ЗАПУСК
# ──────────────────────────────────────────────────────────────

if __name__ == '__main__':
    init_db()
    debug_mode = os.environ.get('FLASK_DEBUG', '0') == '1'
    print('[*] MusicFlow → http://localhost:5000')
    print('[*] API: /api/songs, /api/songs/top, /api/songs/new, /api/stats')
    if debug_mode:
        print('[!] Режим отладки ВКЛЮЧЕН')
    app.run(debug=debug_mode, host='0.0.0.0', port=5000)