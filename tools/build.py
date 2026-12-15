"""Build docs/ from src/<course>/ (session notes) for MkDocs.
Run:  python3 tools/build.py && mkdocs build
"""
import os, re, shutil, sys, html
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import importlib

COURSE = sys.argv[1] if len(sys.argv) > 1 else 'decision'
CFG = {
  'decision': dict(mod='concepts_dm', book='کتاب پترسون', book_note='صفحه‌ی **کتاب پترسون** (چاپ دوم)',
    review_note='استاد گفته امتحان **سخت** است و **مسئله‌ی جدید** می‌دهد: روش حل را تمرین کن، نه جواب‌ها را. تمرین‌های آخر هر فصل کتاب پترسون (با جواب در انتهای کتاب) بهترین منبع تمرین است.'),
  'theory': dict(mod='concepts_theory', book='منبع', book_note='اسلاید یا منبع مرتبط',
    review_note='امتحان **تشریحی و مفهومی** است و از «چیزهایی که استاد سر کلاس می‌گوید» می‌آید: مفهوم‌ها را با مثال‌های خود استاد توضیح بده.'),
  'marketing': dict(mod='concepts_marketing', book='کتاب کاتلر', book_note='فصل و صفحه‌ی **کتاب کاتلر** (اصول بازاریابی، ویرایش ۱۴)',
    review_note='امتحان **تستی** و از **ده فصل اول کتاب کاتلر** است: جدول «📖 ارتباط با کتاب کاتلر» هر جلسه می‌گوید کدام بخش کتاب را بخوانی.'),
  'strategic': dict(mod='concepts_strategic', book='کتاب استاد (PDF)', book_note='صفحه‌ی **کتاب استاد** («نگرش جامع بر مدیریت استراتژیک»، صفحه‌ی فایل PDF)',
    review_note='امتحان از کتاب استاد و حرف‌های سر کلاس است؛ پروژه هم بخش بزرگی از نمره است.'),
}[COURSE]
_m = importlib.import_module(CFG['mod']); CONCEPTS, SESS = _m.C, _m.SESS
SRC = os.path.join(ROOT, 'src', COURSE)
DOCS = os.path.join(ROOT, 'docs')
OUT = os.path.join(DOCS, COURSE)
FA = '۰۱۲۳۴۵۶۷۸۹'
def fa(n): return ''.join(FA[int(c)] if c.isdigit() else c for c in str(n))
def en(s): return int(''.join(str(FA.index(c)) if c in FA else c for c in s))
P = '[۰-۹0-9]'
TIME = re.compile(rf'(?<![۰-۹0-9:/]){P}{{1,2}}:{P}{{2}}(?::{P}{{2}})?(?![۰-۹0-9:])')

# classmates' names are already removed from src/ (replaced by «دانشجوی الف/ب…»)
def anonymize(t): return t

def secs(s):
    p = [en(x) for x in s.split(':')]
    return p[0]*3600+p[1]*60+p[2] if len(p) == 3 else p[0]*60+p[1]

def ts_link(s, sess):
    return f'<a class="ts" data-c="{COURSE}" data-s="{sess}" data-t="{secs(s)}" title="پخش ویدیوی کلاس از همین لحظه">{s}</a>'

def link_times(text, sess):
    return TIME.sub(lambda m: ts_link(m.group(0), sess), text)

# split a line into protected (links/html/code) and plain parts
PROT = re.compile(r'(!?\[[^\]]*\]\([^)]*\)|<[^>]+>|`[^`]*`|https?://\S+)')
def map_plain(line, fn):
    parts = PROT.split(line)
    return ''.join(p if i % 2 else fn(p) for i, p in enumerate(parts))

def heading_id(sess, n): return f's{sess}-h{n}'

def load(sess):
    return open(os.path.join(SRC, f's{sess:02d}.md'), encoding='utf-8').read()

# ---------- pass 1: headings and concept targets ----------
HEAD = re.compile(r'^(#{2,3}) (.*)$', re.M)
heads = {}  # sess -> list of (n, level, text)
for s in SESS:
    t = load(s); lst = []
    for i, m in enumerate(HEAD.finditer(t)):
        lst.append((i, len(m.group(1)), m.group(2)))
    heads[s] = lst
target = {}
for cid, title, eng, aliases, s, hsub, page, d in CONCEPTS:
    hit = [h for h in heads[s] if hsub in h[2]]
    if not hit: raise SystemExit(f'heading not found for {cid}: {hsub}')
    n, lvl, txt = hit[0]
    tm = TIME.search(txt)
    target[cid] = (s, heading_id(s, n), secs(tm.group(0)) if tm else None, re.sub(r'\s*\([^()]*\)|⭐|\s+$', '', txt).strip())

alias_list = sorted([(a, c[0]) for c in CONCEPTS for a in c[3]], key=lambda x: -len(x[0]))
CDEF = {c[0]: c for c in CONCEPTS}
mentions = {c[0]: set() for c in CONCEPTS}

def concept_links(line, sess, used):
    def fn(txt):
        for a, cid in alias_list:
            if cid in used: continue
            pat = re.compile(r'(?<![\w‌])' + re.escape(a) + r'(?![\w‌])')
            m = pat.search(txt)
            if not m: continue
            ts_, hid, _, _ = target[cid]
            href = (f's{ts_:02d}.md' if ts_ != sess else '') + '#' + hid
            tip = html.escape(CDEF[cid][7], quote=True)
            txt = txt[:m.start()] + f'<a class="cn" href="{href}" title="{tip}">{m.group(0)}</a>' + txt[m.end():]
            used.add(cid); mentions[cid].add(sess)
        return txt
    return map_plain(line, fn)

# ---------- pass 2: write session pages ----------
if '--clean' in sys.argv or not os.path.exists(DOCS):
    if os.path.exists(DOCS): shutil.rmtree(DOCS)
    shutil.copytree(os.path.join(ROOT, 'docs_static'), DOCS)
if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(OUT)
shutil.copytree(os.path.join(SRC, 'img'), os.path.join(OUT, 'img'))

review = []
for s in SESS:
    t = anonymize(load(s))
    t = re.sub(r'^</?div dir="rtl">\s*$', '', t, flags=re.M)
    lines = t.split('\n'); out = []; used = set(); hn = -1; in_html = 0; section = ''
    for ln in lines:
        m = HEAD.match(ln)
        if m:
            hn += 1; lvl, txt = m.group(1), m.group(2)
            section = txt
            tparts = re.findall(r'\(([^()]*' + P + r'{1,2}:' + P + r'{2}[^()]*)\)', txt)
            clean = re.sub(r'\s*\([^()]*' + P + r'{1,2}:' + P + r'{2}[^()]*\)', '', txt).strip()
            out.append(f'{lvl} {clean} {{#{heading_id(s, hn)}}}')
            if tparts:
                out.append(''); out.append('<div class="hts">⏱ ' + ' · '.join(link_times(p, s) for p in tparts) + '</div>')
            continue
        if ln.startswith('# '):
            out.append(ln); continue
        if ln.lstrip().startswith(('<style', '<script')) : in_html += 1
        if '<!--' in ln and re.search(r'<!--[A-Z0-9]+-->', ln):
            ph = re.search(r'<!--([A-Z0-9]+)-->', ln).group(1)
            f = os.path.join(SRC, ph.lower() + '.html')
            out.append(anonymize(open(f, encoding='utf-8').read()) if os.path.exists(f) else ln); continue
        if ln.startswith('!['): out.append(ln); continue
        x = map_plain(ln, lambda p: link_times(p, s))
        if not section.startswith(('📖', '🔗', 'خلاصه')):
            x = concept_links(x, s, used)
        out.append(x)
    body = '\n'.join(out)
    # concepts taught in this session box, after the first heading block
    taught = [c for c in CONCEPTS if c[4] == s]
    if taught:
        box = '<div class="cbox">📚 <b>مفاهیمی که اولین بار در این جلسه درس داده شد:</b> ' + '، '.join(
            f'<a href="#{target[c[0]][1]}">{c[1]}</a>' for c in taught) + ' · <a href="concepts.md">واژه‌نامه‌ی کامل</a></div>'
        body = body.replace('\n## ', '\n' + box + '\n\n## ', 1)
    # collect exam checklist
    mm = re.search(r'\n## ✅[^\n]*\n(.*?)(?=\n## |\Z)', body, re.S)
    if mm: review.append((s, mm.group(1).strip()))
    open(os.path.join(OUT, f's{s:02d}.md'), 'w', encoding='utf-8').write(body + '\n')

# ---------- concepts page ----------
cp = ['# واژه‌نامه‌ی مفاهیم', '',
      'هر مفهوم: تعریف کوتاه، **جایی که استاد اولین بار درسش داد** (با لینک و ▶ پخش ویدیو از همان دقیقه)، ' + CFG['book_note'] + '، و جلسه‌های دیگری که دوباره به آن اشاره شده.', '',
      '> در متن جزوه‌ها هم هر جا اسم این مفهوم‌ها آمده (با خط‌چین بنفش)، روی آن بزنی به همان بخش تدریس می‌روی؛ اگر موس را نگه داری، تعریف کوتاهش را می‌بینی.', '']
for sess in SESS:
    cs = [c for c in CONCEPTS if c[4] == sess]
    cp.append(f'## جلسه‌ی {fa(sess)}: {SESS[sess]} {{#c-s{sess}}}'); cp.append('')
    for cid, title, eng, aliases, s, hsub, page, d in cs:
        ts_, hid, tsec, htxt = target[cid]
        others = sorted(x for x in mentions[cid] if x != s)
        cp.append(f'<div class="concept" id="{cid}" markdown="1">')
        cp.append(f'### {title} <span class="en">{eng}</span>'); cp.append('')
        cp.append(d); cp.append('')
        vid = (' · ' + f'<a class="ts" data-c="{COURSE}" data-s="{s}" data-t="{tsec}">{fa(re.sub(r"^0", "", "%d:%02d" % divmod(tsec, 60)))}</a>') if tsec is not None else ''
        meta = f'📍 درس داده شده در: [جلسه‌ی {fa(s)} › {htxt}](s{s:02d}.md#{hid}){vid}  ' + (f'  \n📖 {CFG["book"]}: {page}' if page != '—' else '')
        if others: meta += '  \n🔁 دوباره در: ' + '، '.join(f'[جلسه‌ی {fa(o)}](s{o:02d}.md)' for o in others)
        cp.append(f'<div class="meta" markdown="1">{meta}</div>'); cp.append('</div>'); cp.append('')
open(os.path.join(OUT, 'concepts.md'), 'w', encoding='utf-8').write('\n'.join(cp))

# ---------- exam review page ----------
rv = ['# مرور برای امتحان', '',
      'همه‌ی چک‌لیست‌های «✅ برای امتحان» جلسه‌ها، یک‌جا. ' + CFG['review_note'] + '', '']
for s, block in review:
    rv.append(f'## جلسه‌ی {fa(s)}: {SESS[s]}'); rv.append(''); rv.append(f'[برو به جزوه‌ی جلسه‌ی {fa(s)}](s{s:02d}.md)'); rv.append(''); rv.append(block); rv.append('')
open(os.path.join(OUT, 'review.md'), 'w', encoding='utf-8').write('\n'.join(rv))

# ---------- course info ----------
info = anonymize(open(os.path.join(SRC, 'info.md'), encoding='utf-8').read())
info = re.sub(r'^</?div dir="rtl">\s*$', '', info, flags=re.M)
open(os.path.join(OUT, 'info.md'), 'w', encoding='utf-8').write(info)
rows = []
for s_, t_ in SESS.items():
    cs = '، '.join(f'[{c[1]}](concepts.md#{c[0]})' for c in CONCEPTS if c[4] == s_)
    rows.append(f'| [جلسه‌ی {fa(s_)}](s{s_:02d}.md) | {t_} | {cs} |')
idx = open(os.path.join(ROOT, 'tools', f'course_index_{COURSE}.md'), encoding='utf-8').read()
open(os.path.join(OUT, 'index.md'), 'w', encoding='utf-8').write(idx + '\n'.join(rows) + '\n')
print('built', len(SESS), 'sessions,', len(CONCEPTS), 'concepts')
