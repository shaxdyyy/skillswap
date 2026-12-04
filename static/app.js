document.querySelector('[data-menu]')?.addEventListener('click', function () {
  const open = document.body.classList.toggle('nav-open');
  this.setAttribute('aria-expanded', String(open));
});
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape') {
    document.body.classList.remove('nav-open');
    document.querySelector('[data-menu]')?.setAttribute('aria-expanded', 'false');
  }
});
document.querySelectorAll('form').forEach(form => form.addEventListener('submit', () => {
  if (!form.checkValidity()) return;
  const button = form.querySelector('button[type="submit"],button:not([type])');
  if (button) { button.disabled = true; button.setAttribute('aria-busy', 'true'); }
}));
