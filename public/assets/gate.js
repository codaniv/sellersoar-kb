// Access gate for the SellerSoar client knowledgebase.
//
// This is a deterrent, NOT security. The page content ships in the HTML; anyone
// who views source can read it. It keeps the KB off search engines and off
// casual eyes. Never put credentials, seller codes or client-specific numbers
// in this site. See README.md.

(function () {
  var KEY = 'ss-kb-unlocked';
  var body = document.body;
  var expected = body.getAttribute('data-gate-hash') || '';
  var salt = body.getAttribute('data-gate-salt') || '';
  var gate = document.getElementById('gate');
  var shell = document.getElementById('shell');
  var form = document.getElementById('gate-form');
  var input = document.getElementById('gate-input');
  var error = document.getElementById('gate-error');

  function show(unlocked) {
    gate.hidden = unlocked;
    shell.hidden = !unlocked;
    if (!unlocked && input) { input.focus(); }
  }

  async function sha256(text) {
    var bytes = new TextEncoder().encode(text);
    var buf = await crypto.subtle.digest('SHA-256', bytes);
    return Array.from(new Uint8Array(buf))
      .map(function (b) { return b.toString(16).padStart(2, '0'); })
      .join('');
  }

  // No hash configured (local preview) — open the site.
  if (!expected) { show(true); return; }

  show(localStorage.getItem(KEY) === expected);

  form.addEventListener('submit', async function (e) {
    e.preventDefault();
    error.hidden = true;
    var hash = await sha256(salt + input.value.trim());
    if (hash === expected) {
      localStorage.setItem(KEY, expected);
      show(true);
    } else {
      error.hidden = false;
      input.value = '';
      input.focus();
    }
  });

  var lockout = document.getElementById('lockout');
  if (lockout) {
    lockout.addEventListener('click', function () {
      localStorage.removeItem(KEY);
      show(false);
    });
  }
})();
