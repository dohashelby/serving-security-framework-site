"""Check a translated batch: python3 i18n/check_batch.py IN.json OUT.json

IN  = [{"i": 0, "kind": "html|text|attr|code", "context": "...", "ko": "..."}, ...]
OUT = [{"i": 0, "en": "..."}, ...]
Prints one line per problem and a summary; exit status 1 when anything is wrong.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import i18n  # noqa: E402

src = json.load(open(sys.argv[1], encoding='utf-8'))
out = {row['i']: row['en'] for row in json.load(open(sys.argv[2], encoding='utf-8'))}
problems = 0
for row in src:
    en = out.get(row['i'])
    if en is None or not en.strip():
        print(f"{row['i']}: missing")
        problems += 1
        continue
    for p in i18n.check_unit(row['ko'], en, row['kind']):
        print(f"{row['i']}: {p}")
        problems += 1
extra = set(out) - {row['i'] for row in src}
if extra:
    print('unknown ids in output:', sorted(extra)[:10])
    problems += 1
print(f'{len(src)} units, {problems} problems')
sys.exit(1 if problems else 0)
