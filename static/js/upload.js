const fileInput   = document.getElementById('file-input');
const filePreview = document.getElementById('file-preview');
const fileNameEl  = document.getElementById('file-name');
const fileSizeEl  = document.getElementById('file-size');
const dropZone    = document.getElementById('drop-zone');
const uploadForm  = document.getElementById('upload-form');

if (fileInput && dropZone) {
    // ── Выбор файла ──
    fileInput.addEventListener('change', function () {
        handleFile(this.files[0]);
    });

    function handleFile(file) {
        if (!file) return;

        if (file.size > 15 * 1024 * 1024) {
            alert('Файл слишком большой. Максимальный размер: 15 МБ');
            fileInput.value = '';
            return;
        }

        fileNameEl.textContent = file.name;
        fileSizeEl.textContent = formatSize(file.size);
        filePreview.classList.add('visible');

        // Автозаполнение названия
        const titleInput = document.querySelector('input[name="title"]');
        if (titleInput && !titleInput.value) {
            titleInput.value = file.name
                .replace(/\.[^/.]+$/, '')
                .replace(/[_\-]+/g, ' ')
                .trim();
        }
    }

    window.removeFile = function() { // Делаем глобальной, так как она вызывается через onclick в HTML
        fileInput.value = '';
        filePreview.classList.remove('visible');
    };

    function formatSize(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const s = ['B', 'KB', 'MB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + s[i];
    }

    // ── Drag & Drop ──
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('drag-over');
    });

    ['dragleave', 'dragend'].forEach(evt =>
        dropZone.addEventListener(evt, () => dropZone.classList.remove('drag-over'))
    );

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('drag-over');
        const file = e.dataTransfer.files[0];
        if (file) {
            const dt = new DataTransfer();
            dt.items.add(file);
            fileInput.files = dt.files;
            handleFile(file);
        }
    });
}

// ── Валидация при отправке ──
if (uploadForm) {
    uploadForm.addEventListener('submit', function (e) {
        const durationInput = document.querySelector('input[name="duration"]');
        const duration = durationInput.value.trim();

        if (!fileInput.files.length) {
            e.preventDefault();
            alert('Пожалуйста, выберите аудиофайл');
            return;
        }

        if (!/^\d+:\d{2}$/.test(duration)) {
            e.preventDefault();
            alert('Введите длительность в формате мм:сс (например: 3:45)');
            durationInput.focus();
            return;
        }

        const [, secs] = duration.split(':');
        if (parseInt(secs) > 59) {
            e.preventDefault();
            alert('Секунды должны быть от 00 до 59');
            return;
        }
    });
}