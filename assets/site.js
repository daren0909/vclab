const search = document.querySelector('[data-search]');
if (search) {
  search.hidden = false;
  const input = search.querySelector('input');
  const status = search.querySelector('output');
  const publications = [...document.querySelectorAll('[data-publication]')];
  const normalize = text => text.normalize('NFKC').toLocaleLowerCase();
  const entries = publications.map(element => [element, normalize(element.textContent)]);
  function filter() {
    const terms = normalize(input.value).trim().split(/\s+/).filter(Boolean);
    let count = 0;
    for (const [element, text] of entries) {
      const found = terms.every(term => text.includes(term));
      element.hidden = !found;
      if (found) count += 1;
    }
    status.value = `${count} / ${entries.length}`;
  }
  input.addEventListener('input', filter);
  filter();
}

function openLinkedProfile() {
  if (!location.hash.startsWith('#profile-')) return;
  const profile = document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if (profile?.matches('details.profile')) profile.open = true;
}

openLinkedProfile();
window.addEventListener('hashchange', openLinkedProfile);
