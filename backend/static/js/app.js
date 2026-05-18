document.addEventListener('DOMContentLoaded', function() {
    const classifyForm = document.querySelector('.classify-form');
    if (classifyForm) {
        classifyForm.addEventListener('submit', function() {
            const btn = this.querySelector('button[type="submit"]');
            if (btn) btn.disabled = true;
        });
    }
});
