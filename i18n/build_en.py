#!/usr/bin/env python3
"""Build en/ from ko/ with the hand-written translations in this folder.

    python3 i18n/build_en.py

Inputs:
- ko/index.html and ko/위협지도_탐색.html, the Korean site
- i18n/tm.en.json, which maps Korean units in documents and data to English
- i18n/code.en.json, which maps Korean string literals in the reader code to English literals

Units with no translation stay Korean; the page then shows a notice. The build fails if markup, ids
or links differ from the Korean source anywhere, except in translated text.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
sys.path.insert(0, str(HERE))
import i18n  # noqa: E402

SITE_URL = 'https://mg-princess.github.io/serving-security-framework-site/'
TITLE_KO, TITLE_EN = 'LLM 서빙엔진 보안 프레임워크', 'LLM Serving Engine Security Framework'
DESC_KO = ('이 프레임워크는 실제로 어떤 모델과 코드가 사용되는지, 요청 간 데이터가 분리되는지, 부하가 커져도 정상 요청을 '
           '처리할 수 있는지를 계획 및 설계부터 폐기까지 확인하도록 돕는다.')
DESC_EN = ('This framework helps you verify, from planning and design through decommissioning, which models and code '
           'actually run, whether data stays separated between requests, and whether legitimate requests are still '
           'served under load.')

# Static markup and styles outside the reader code: (Korean, English, expected count).
STATIC = [
    ('<html lang="ko">', '<html lang="en">', 1),
    (f'<title>{TITLE_KO}</title>', f'<title>{TITLE_EN}</title>', 1),
    (f'content="{DESC_KO}"', f'content="{DESC_EN}"', 3),
    (f'content="{TITLE_KO}"', f'content="{TITLE_EN}"', 3),
    ('<meta property="og:locale" content="ko_KR">', '<meta property="og:locale" content="en_US">', 1),
    ('<meta property="og:locale:alternate" content="en_US">', '<meta property="og:locale:alternate" content="ko_KR">', 1),
    (f'<meta property="og:url" content="{SITE_URL}ko/">', f'<meta property="og:url" content="{SITE_URL}en/">', 1),
    (f'<link rel="canonical" href="{SITE_URL}ko/">', f'<link rel="canonical" href="{SITE_URL}en/">', 1),
    (f'{SITE_URL}assets/og-card.png', f'{SITE_URL}assets/og-card-en.png', 2),
    ('aria-label="목차"', 'aria-label="Contents"', 1),
    ('aria-label="프레임워크 홈"', 'aria-label="Framework home"', 1),
    ('<span class="ui-brand-text">' + TITLE_KO + '</span>', '<span class="ui-brand-text">' + TITLE_EN + '</span>', 1),
    ('<button id="expand">상세 펼치기</button><button id="collapse">상세 접기</button>',
     '<button id="expand">Expand all</button><button id="collapse">Collapse all</button>', 1),
    ('<div class="ui-lang" role="group" aria-label="언어 선택"><a href="../ko/" hreflang="ko" lang="ko" aria-current="true">KOR</a><a href="../en/" hreflang="en" lang="en">ENG</a></div>',
     '<div class="ui-lang" role="group" aria-label="Language"><a href="../ko/" hreflang="ko" lang="ko">KOR</a><a href="../en/" hreflang="en" lang="en" aria-current="true">ENG</a></div>', 1),
    ('<div id="reader-mode-bar" aria-label="문서 선택"><a href="#view=framework">프레임워크</a><a href="#view=lifecycle">생애주기 점검</a><a href="#view=map">위협지도</a></div>',
     '<div id="reader-mode-bar" aria-label="Sections"><a href="#view=framework">Framework</a><a href="#view=lifecycle">Lifecycle checks</a><a href="#view=map">Threat map</a></div>', 1),
    ('aria-label="문서 목차"', 'aria-label="Contents"', 1),
    ('placeholder="문서 전체에서 검색" aria-label="문서 전체 검색"', 'placeholder="Search the framework and checks" aria-label="Search all documents"', 1),
    ('<strong>JavaScript를 켜야 내용을 볼 수 있습니다.</strong>', '<strong>Turn on JavaScript to see the content.</strong>', 1),
    ('<p>이 사이트는 브라우저에서 JavaScript로 프레임워크 본문과 점검 항목을 표시합니다. 브라우저 설정에서 JavaScript를 허용한 뒤 새로고침해 주세요.</p>',
     '<p>This site uses JavaScript to display the framework and its checks. Allow JavaScript in your browser settings, then reload the page.</p>', 1),
    ('© 2026 BBLS(번뜩번뜩작은별).<br>외부 인용 자료·이미지·오픈소스의 권리와 라이선스는 각 권리자에게 있습니다.',
     '© 2026 BBLS.<br>Rights and licenses for cited material, images and open-source software belong to their respective owners.', 1),
    ('최종 업데이트 <time></time>', 'Last updated <time></time>', 1),
    ('>GitHub 저장소</a>', '>GitHub repository</a>', 1),
    ('>의견 보내기</a>', '>Send feedback</a>', 1),
    ('content:"확대"', 'content:"Zoom"', 1),
    ('content:"위협지도를 불러오는 중…"', 'content:"Loading the threat map…"', 1),
]

# Documents and data translated so far (phase 1). Later phases add to these sets.
SCOPE_PAGES = {'README.md', '01_프레임워크_소개.md', '02_서빙구조와_보안위협.md', '03_보안목표와_보호기준.md',
               '04_정책과_운영책임.md', '05_환경확인과_점검준비.md', '07_시험수행과_결과판정.md',
               '부록_D_평가양식과_사례.md', '부록_G_판본과_확인범위.md'}
SCOPE_DATA = {'readerLifecycle', 'readerLifecycleVerification', 'readerCheckOverview'}

# Reader code that reads document text: accept the English wording too (documents may still be Korean
# while their translation is pending). (old, new, expected count)
CODE_PATCHES = [
    (".replace(/^7장/,'Chapter 6')", ".replace(/^(?:7장|Chapter 7\\b)/,'Chapter 6')", 1),
    # '위협지도' is both a visible label and a legacy route key (doc=위협지도); translate the labels only.
    ("readerLink('map',{},'위협지도')", "readerLink('map',{},'Threat map')", 1),
    ("m==='map'?'위협지도':readerModes[m]", "m==='map'?'Threat map':readerModes[m]", 1),
    ("link('map',{},'위협지도',mode==='map')", "link('map',{},'Threat map',mode==='map')", 1),
    ("link('map',{},'위협지도',true)", "link('map',{},'Threat map',true)", 1),
    ("title='위협지도';", "title='Threat map';", 1),
    # The lifecycle data's topic.section is translated; keep the anchor id for both languages.
    # readerDecorateBody marks key paragraphs, decision headings and important phrases by their text.
    ("'진행 순서:'];", "'진행 순서:','Sequence:'];", 1),
    ("'수집 장애와 증거 부족의 판정']);", "'수집 장애와 증거 부족의 판정','When the policy is not yet defined','When an exception expires']);", 1),
    # English fragments of exactly the paragraphs the Korean phrases mark (each occurs once).
    ("'미확인으로 남긴다'];", "'미확인으로 남긴다','with approved models and code','leave the result as Unverified',"
     "'collection failed, record Unverified','could not be prepared as Not run and Unverified','Leave that scope as Unverified'];", 1),
    ("topic.section==='운영 전 시험'", "['운영 전 시험','Pre-operation tests'].includes(topic.section)", 1),
]


def apply_static(text, table):
    for ko, en, n in table:
        found = text.count(ko)
        if found != n:
            sys.exit(f'static string expected {n} times, found {found}: {ko[:70]}')
        text = text.replace(ko, en)
    return text


def script_spans(text):
    return [(m.start(1), m.end(1)) for m in re.finditer(r'<script[^>]*>(.*?)</script>', text, flags=re.S)]


def apply_code(suffix, table):
    """Replace Korean literals inside <script> blocks only."""
    spans = script_spans(suffix)
    out, last, stats = [], 0, {'applied': 0, 'absent': []}
    for start, end in spans:
        out.append(suffix[last:start])
        code = suffix[start:end]
        for row in table:
            if row.get('action') != 'translate' or row['en'] == row['lit']:
                continue
            n = code.count(row['lit'])
            if n:
                code = code.replace(row['lit'], row['en'])
                stats['applied'] += n
        out.append(code)
        last = end
    out.append(suffix[last:])
    return ''.join(out), stats


def skeleton(fragment):
    """Markup without text and without translatable attribute values, for whole-page comparison."""
    tags = re.findall(r'<(/?[a-zA-Z][\w-]*)([^>]*)>', fragment)
    out = []
    for name, attrs in tags:
        attrs = re.sub(r'\s(' + '|'.join(i18n.TRANSLATABLE_ATTRS) + r')\s*=\s*("[^"]*"|\'[^\']*\')', ' ', attrs)
        out.append(name.lower() + ' ' + ' '.join(attrs.split()))
    return out


def main():
    tm = json.loads((HERE / 'tm.en.json').read_text(encoding='utf-8')) if (HERE / 'tm.en.json').exists() else {}
    code_table = json.loads((HERE / 'code.en.json').read_text(encoding='utf-8')) if (HERE / 'code.en.json').exists() else []
    ko_page = (SITE / 'ko' / 'index.html').read_text(encoding='utf-8')
    prefix, data, suffix = i18n.split_page(ko_page)

    report = {'pages': {}, 'missing_units': 0}
    for doc, page in data['pages'].items():
        # Every title is translated so the sidebar reads in one language; bodies only once their
        # document is in scope (short units shared with other documents must not leak into them).
        page['title'] = tm.get(page['title'], page['title'])
        if doc not in SCOPE_PAGES:
            continue
        html_en, missing = i18n.apply(page['html'], tm)
        if skeleton(html_en) != skeleton(page['html']):
            sys.exit(f'markup changed in {doc}')
        page['html'] = html_en
        page['text'] = i18n.strip_text(html_en)
        report['pages'][doc] = len(missing)
        report['missing_units'] += len(missing)
    for key, value in data.items():
        if key not in SCOPE_DATA:
            continue
        for path, text in list(i18n.walk_strings(value)):
            new, missing = i18n.translate_string(text, tm)
            if new != text:
                if re.search(r'<[a-zA-Z]', text) and skeleton(new) != skeleton(text):
                    sys.exit(f'markup changed in data {key} {path}')
                i18n.set_path(value, path, new)
    blob = i18n.enc(data)

    # Head, header, sidebar, noscript notice and footer come before the data; the UI styles after it.
    prefix = apply_static(prefix, [row for row in STATIC if not row[0].startswith('content:"')])
    suffix, stats = apply_code(suffix, code_table)
    suffix = apply_static(suffix, [row for row in STATIC if row[0].startswith('content:"')])
    for old, new, n in CODE_PATCHES:
        if suffix.count(old) != n:
            print(f'note: code patch not applied (found {suffix.count(old)}): {old}')
        else:
            suffix = suffix.replace(old, new)
    page_en = prefix + blob + suffix

    # Every script block must still parse.
    for i, (s, e) in enumerate(script_spans(page_en)):
        code = page_en[s:e]
        r = subprocess.run(['node', '-e', 'new Function(require("fs").readFileSync(0,"utf8"))'], input=code,
                           text=True, capture_output=True)
        if r.returncode:
            sys.exit(f'script block {i} does not parse after translation: {r.stderr[:300]}')

    out_dir = SITE / 'en'
    out_dir.mkdir(exist_ok=True)
    (out_dir / 'index.html').write_text(page_en, encoding='utf-8')
    # The threat map is not translated yet: same file as ko/ (it already points at ../assets).
    (out_dir / '위협지도_탐색.html').write_text((SITE / 'ko' / '위협지도_탐색.html').read_text(encoding='utf-8'),
                                            encoding='utf-8')
    left = len(i18n.HANGUL.findall(page_en))
    print(f"en/index.html written: {len(page_en.encode())/1e6:.1f} MB, code literals replaced {stats['applied']}, "
          f"document units still Korean {report['missing_units']}, Hangul left in file {left:,}")
    for doc, n in report['pages'].items():
        if n:
            print(f'  {doc}: {n} units not translated')


if __name__ == '__main__':
    main()
