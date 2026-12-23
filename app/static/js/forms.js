document.querySelectorAll('[data-delete]').forEach(form => {
  form.addEventListener('submit', event => {
    if (!window.confirm('Delete permanently? This cannot be undone.')) {
      event.preventDefault();
    }
  });
});

document.addEventListener('keydown', event => {
  const search = document.querySelector('[data-search]');
  if (search && (event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault();
    search.focus();
  }
});

// Return only to known, readable pages within this workspace.
const backLink = document.querySelector('[data-back]');
if (backLink && document.referrer) {
  const previous = new URL(document.referrer);
  const localPage = /^\/(?:tasks|clients|analytics|projects(?:\/\d+)?)?$/;
  if (previous.origin === location.origin && localPage.test(previous.pathname)
      && previous.href !== location.href) {
    backLink.href = previous.href;
    backLink.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
      const nav = window.navigation;
      const entry = nav?.entries()[nav.currentEntry.index - 1];
      if (entry?.url === previous.href) {
        event.preventDefault();
        history.back();
      }
    });
  }
}
