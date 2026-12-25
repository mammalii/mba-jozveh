/* پخش ویدیوی کلاس از روی کامپیوتر خود خواننده. هیچ فایلی آپلود نمی‌شود. */
(function () {
  var FA = '۰۱۲۳۴۵۶۷۸۹';
  function fa(n) { return String(n).replace(/\d/g, function (d) { return FA[d]; }); }
  function hms(t) { var h = Math.floor(t / 3600), m = Math.floor(t % 3600 / 60), s = t % 60;
    return fa((h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(s).padStart(2, '0')); }
  // الگوی پیدا کردن فایل هر جلسه در پوشه‌ی ویدیوها
  var COURSES = {
    decision: { name: 'تصمیم‌گیری برای مدیران', match: function (s, f) {
      f = f.toLowerCase();
      if (s === 1) return /dm\s*1-1\b/.test(f);
      return new RegExp('dm\\s*' + s + '(?![\\d-])').test(f);
    } },
    theory: { name: 'نظریه‌های سازمان و مدیریت', match: function (s, f) {
      // جلسه‌ی ۷ در سامانه نیست؛ از جلسه‌ی ۸ به بعد شماره‌ی فایل با شماره‌ی جلسه یکی است
      var n = s >= 8 ? s : s - 1;
      return new RegExp('_' + n + '\\.[a-z0-9]+$', 'i').test(f) || new RegExp('جلسه\\s*0?' + s + '(?!\\d)').test(f);
    } },
    marketing: { name: 'مدیریت بازاریابی', match: function (s, f) {
      var g = f.replace(/[۰-۹]/g, function (d) { return '۰۱۲۳۴۵۶۷۸۹'.indexOf(d); });
      return new RegExp('جلسه\\s*0?' + s + '(?!\\d)').test(g) || (s === 1 && /_0\.[a-z0-9]+$/i.test(f));
    } },
    strategic: { name: 'مدیریت استراتژیک', match: function (s, f) {
      var g = f.replace(/[۰-۹]/g, function (d) { return '۰۱۲۳۴۵۶۷۸۹'.indexOf(d); });
      return new RegExp('_' + (s - 1) + '\\.[a-z0-9]+$', 'i').test(f) || new RegExp('جلسه\\s*0?' + s + '(?!\\d)').test(g);
    } }
  };
  var files = {};          // course|session -> File (در همین بازدید)
  var DB = 'jozveh-video', ST = 'dirs';
  function idb() { return new Promise(function (ok, no) { var r = indexedDB.open(DB, 1);
    r.onupgradeneeded = function () { r.result.createObjectStore(ST); };
    r.onsuccess = function () { ok(r.result); }; r.onerror = no; }); }
  function getDir(c) { return idb().then(function (db) { return new Promise(function (ok) {
    var q = db.transaction(ST).objectStore(ST).get(c); q.onsuccess = function () { ok(q.result); }; q.onerror = function () { ok(null); }; }); }).catch(function () { return null; }); }
  function putDir(c, h) { return idb().then(function (db) { db.transaction(ST, 'readwrite').objectStore(ST).put(h, c); }).catch(function () {}); }
  var box, vid, cur;
  function panel() {
    if (box) { box.style.display = 'block'; return; }
    box = document.createElement('div'); box.id = 'vp';
    box.innerHTML = '<header><span id="vpt"></span><span><button class="x" id="vpx">✕</button></span></header><div id="vpb"></div>';
    document.body.appendChild(box);
    box.querySelector('#vpx').onclick = function () { if (vid) vid.pause(); box.style.display = 'none'; };
  }
  function body(html) { panel(); var b = box.querySelector('#vpb'); b.innerHTML = html; vid = null; return b; }
  function title(t) { panel(); box.querySelector('#vpt').textContent = t; }
  function play(file) {
    var b = body('<video controls playsinline></video>'); vid = b.querySelector('video');
    vid.src = URL.createObjectURL(file);
    vid.addEventListener('loadedmetadata', function () { vid.currentTime = cur.t; vid.play().catch(function () {}); }, { once: true });
    vid.addEventListener('error', function () { body('<div class="msg">مرورگر نتوانست این فایل را پخش کند. با Chrome یا Edge امتحان کن، یا فایل را با برنامه‌ی ویدیو باز کن و برو به دقیقه‌ی <b>' + hms(cur.t) + '</b>.</div>'); });
  }
  function key() { return cur.c + '|' + cur.s; }
  function pickFile() {
    var i = document.createElement('input'); i.type = 'file'; i.accept = 'video/*,.mp4,.mkv,.webm';
    i.onchange = function () { if (i.files[0]) { files[key()] = i.files[0]; play(i.files[0]); } }; i.click();
  }
  function listDir(h) {
    var out = []; var it = h.values();
    function step() { return it.next().then(function (r) { if (r.done) return out;
      if (r.value.kind === 'file' && /\.(mp4|mkv|webm|m4v)$/i.test(r.value.name)) out.push(r.value); return step(); }); }
    return step();
  }
  function fromDir(h) {
    return listDir(h).then(function (list) {
      var saved = localStorage.getItem('vmap:' + key());
      var hit = list.filter(function (e) { return saved ? e.name === saved : COURSES[cur.c].match(cur.s, e.name); })[0];
      if (hit) return hit.getFile().then(function (f) { files[key()] = f; play(f); });
      var b = body('<div class="msg">فایل جلسه‌ی ' + fa(cur.s) + ' را خودم پیدا نکردم. کدام است؟ (فقط یک بار می‌پرسم)</div><div class="files"></div>');
      var fl = b.querySelector('.files');
      list.forEach(function (e) { var bt = document.createElement('button'); bt.textContent = e.name;
        bt.onclick = function () { localStorage.setItem('vmap:' + key(), e.name); e.getFile().then(function (f) { files[key()] = f; play(f); }); }; fl.appendChild(bt); });
      if (!list.length) fl.innerHTML = '<div class="msg">در این پوشه ویدیویی نبود.</div>';
    });
  }
  function chooseDir() {
    window.showDirectoryPicker({ id: 'jz-' + cur.c, mode: 'read' }).then(function (h) { putDir(cur.c, h); return fromDir(h); }).catch(function () {});
  }
  function ask() {
    var hasDir = 'showDirectoryPicker' in window;
    var b = body('<div class="msg">ویدیوها روی گیت‌هاب نیستند (خیلی حجیم‌اند). ویدیو از <b>کامپیوتر خودت</b> پخش می‌شود و هیچ چیزی آپلود نمی‌شود.<br>' +
      (hasDir ? 'یک بار <b>پوشه‌ی ویدیوهای این درس</b> را انتخاب کن؛ از این به بعد هر ▶ خودش جلسه‌ی درست را از همان دقیقه پخش می‌کند.' : 'فایل ویدیوی <b>جلسه‌ی ' + fa(cur.s) + '</b> را انتخاب کن.') +
      '</div><div style="padding:0 10px 10px">' + (hasDir ? '<button id="vpd">📁 انتخاب پوشه‌ی ویدیوها</button>' : '') + '<button id="vpf">🎬 انتخاب فایل همین جلسه</button></div>');
    if (hasDir) b.querySelector('#vpd').onclick = chooseDir;
    b.querySelector('#vpf').onclick = pickFile;
  }
  function open(c, s, t) {
    cur = { c: c, s: s, t: t };
    title('جلسه‌ی ' + fa(s) + ' · از ' + hms(t));
    var f = files[key()]; if (f) return play(f);
    if (!('showDirectoryPicker' in window)) return ask();
    getDir(c).then(function (h) {
      if (!h) return ask();
      return h.queryPermission({ mode: 'read' }).then(function (p) {
        if (p === 'granted') return fromDir(h);
        return h.requestPermission({ mode: 'read' }).then(function (p2) { return p2 === 'granted' ? fromDir(h) : ask(); });
      });
    }).catch(ask);
  }
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a.ts'); if (!a) return;
    e.preventDefault(); open(a.dataset.c, +a.dataset.s, +a.dataset.t);
  });
})();
