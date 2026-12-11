const pwdInput = document.getElementById('password');
const pwdBar   = document.getElementById('pwd-bar');
const pwdHint  = document.getElementById('pwd-hint');

if (pwdInput) {
    pwdInput.addEventListener('input', function () {
        const v = this.value;
        let score = 0;
        if (v.length >= 8)      score++;
        if (/[A-Za-z]/.test(v)) score++;
        if (/\d/.test(v))       score++;
        if (/[\W_]/.test(v))    score++;

        pwdBar.className = 'pwd-bar';
        if (!v) {
            pwdBar.style.width = '0';
            pwdHint.textContent = 'Минимум 8 символов + цифра или спецсимвол';
            pwdHint.style.color = '';
        } else if (score <= 2) {
            pwdBar.classList.add('weak');
            pwdHint.textContent = 'Слабый пароль';
            pwdHint.style.color = 'rgba(255,80,80,0.7)';
        } else if (score === 3) {
            pwdBar.classList.add('medium');
            pwdHint.textContent = 'Средний — можно лучше';
            pwdHint.style.color = 'rgba(255,165,60,0.8)';
        } else {
            pwdBar.classList.add('strong');
            pwdHint.textContent = 'Надёжный пароль ✓';
            pwdHint.style.color = 'rgba(102,126,234,0.9)';
        }
    });
}