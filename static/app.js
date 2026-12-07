document.querySelectorAll('form[data-confirm]').forEach(form => {
  form.addEventListener('submit', event => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});
document.querySelectorAll('textarea').forEach(area => {
  area.addEventListener('input', () => {
    area.style.height = 'auto';
    area.style.height = area.scrollHeight + 'px';
  });
});
