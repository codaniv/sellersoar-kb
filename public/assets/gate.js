// Access gate for the SellerSoar client knowledgebase.
//
// Page content is AES-256-GCM encrypted at build time. The key is derived from
// the access code with PBKDF2-SHA256. A URL is useless without the code — the
// ciphertext is all that ships. Same approach as sellersoar-policy.

(function () {
  var KEY = 'ss-kb-code';
  var payload = document.getElementById('payload');
  var gate = document.getElementById('gate');
  var shell = document.getElementById('shell');
  var content = document.getElementById('content');
  var form = document.getElementById('gate-form');
  var input = document.getElementById('gate-input');
  var error = document.getElementById('gate-error');
  var button = form.querySelector('button');

  function b64(s) {
    return Uint8Array.from(atob(s), function (c) { return c.charCodeAt(0); });
  }

  async function decrypt(code) {
    var salt = b64(payload.dataset.salt);
    var iv = b64(payload.dataset.iv);
    var ct = b64(payload.textContent.trim());

    var base = await crypto.subtle.importKey(
      'raw', new TextEncoder().encode(code), 'PBKDF2', false, ['deriveKey']
    );
    var key = await crypto.subtle.deriveKey(
      { name: 'PBKDF2', salt: salt, iterations: 200000, hash: 'SHA-256' },
      base, { name: 'AES-GCM', length: 256 }, false, ['decrypt']
    );
    var plain = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: iv }, key, ct);
    return new TextDecoder().decode(plain);
  }

  async function unlock(code, remember) {
    var html = await decrypt(code); // throws if the code is wrong
    content.innerHTML = html;
    if (remember) { localStorage.setItem(KEY, code); }
    gate.hidden = true;
    shell.hidden = false;
  }

  function lock() {
    localStorage.removeItem(KEY);
    content.innerHTML = '';
    shell.hidden = true;
    gate.hidden = false;
    if (input) { input.value = ''; input.focus(); }
  }

  // Unencrypted local preview.
  if (!payload || !payload.dataset.salt) {
    gate.hidden = true;
    shell.hidden = false;
    return;
  }

  var saved = localStorage.getItem(KEY);
  if (saved) {
    unlock(saved, false).catch(lock); // stale code after a rotation
  } else {
    gate.hidden = false;
    if (input) { input.focus(); }
  }

  form.addEventListener('submit', async function (e) {
    e.preventDefault();
    error.hidden = true;
    button.disabled = true;
    button.textContent = 'Checking…';
    try {
      await unlock(input.value.trim(), true);
    } catch (err) {
      error.hidden = false;
      input.value = '';
      input.focus();
    } finally {
      button.disabled = false;
      button.textContent = 'Enter';
    }
  });

  var lockout = document.getElementById('lockout');
  if (lockout) { lockout.addEventListener('click', lock); }
})();
