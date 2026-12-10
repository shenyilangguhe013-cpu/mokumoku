#!/usr/bin/env python3
"""文字化け(PDFの数式フォントなど)の検査。index.html の GARBLED と同じ範囲。
使い方: python3 scripts/garbled.py <JSONファイル>…  (引数なしは data/ 全部)。見つかれば終了コード1。"""
import re, sys, json, glob
BAD = re.compile('[^\t\n\r -~ -ɏͰ-ӿ -➿⤀-⯿⺀-⿟　-ヿ'
                 '㈀-鿿豈-﫿︀-﹏＀-￯\U0001D400-\U0001D7FF\U0001F000-\U0001FAFF\U00020000-\U0003FFFF]')
def find(o, path=''):
    if isinstance(o, str):
        m = BAD.search(o)
        if m: yield '%s: U+%04X 「%s」' % (path, ord(m.group()), o[:30])
    elif isinstance(o, (dict, list)):
        for k, v in (o.items() if isinstance(o, dict) else enumerate(o)): yield from find(v, '%s/%s' % (path, k))
if __name__ == '__main__':
    n = 0
    for f in sys.argv[1:] or sorted(glob.glob('data/**/*.json', recursive=True)):
        for e in find(json.load(open(f, encoding='utf-8'))): print(f, e); n += 1
    print('文字化け:', n, '件'); sys.exit(1 if n else 0)
