# 教科書の節(または教科書ページの範囲)に対応する「これで完成」の選択肢を、問題番号 no と選択肢番号 k だけで一覧する。
# 問題文・選択肢の文章はクラウドからは読めない(読まない)。kanzen_pages.json の「選択肢→教科書ページ」の対応だけを使う。
# 使い方: python3 scripts/kokusai_pick_opts.py --section 5          # textbook_scope.json の sections の何番目か(0始まり)
#         python3 scripts/kokusai_pick_opts.py --pages 31-36        # 教科書ページの範囲
#         python3 scripts/kokusai_pick_opts.py --list               # 節の一覧(番号・ページ・見出し)
import argparse, json, os
BR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "briefs", "kokusai")
J = lambda f, d=None: json.load(open(os.path.join(BR, f), encoding="utf-8")) if os.path.exists(os.path.join(BR, f)) else d
ap = argparse.ArgumentParser()
ap.add_argument("--section", type=int); ap.add_argument("--pages"); ap.add_argument("--list", action="store_true")
ap.add_argument("--all", action="store_true", help="hit以外(近い・推定)も出す")
a = ap.parse_args()
secs = sorted(J("textbook_scope.json")["sections"], key=lambda s: s["page"])
if a.list:
    for i, s in enumerate(secs):
        print(i, "p.%s" % s["page"], s["chapter_name"], "／", s["section"], "A:", "・".join(s.get("A", [])[:4])); 
    raise SystemExit
if a.section is not None:
    lo = secs[a.section]["page"]; hi = secs[a.section + 1]["page"] - 1 if a.section + 1 < len(secs) else 10 ** 6
elif a.pages:
    lo, hi = [int(x) for x in a.pages.split("-")]
else:
    raise SystemExit("--section か --pages を指定")
pages = J("kanzen_pages.json")["pages"]
done = {tuple(x) for v in J("kopt_assigned.json", {"assigned": {}})["assigned"].values() for x in v}
whole = {int(x) for v in J("kanzen_assigned.json", {"assigned": {}})["assigned"].values() for x in v}
rows = []
for no, P in pages.items():
    for k in "12345":
        r = P.get(k)
        if not r or (r.get("k") != "hit" and not a.all):
            continue
        for pp in r.get("pp", []):
            if lo <= pp["p"] <= hi:
                rows.append((int(no), int(k), pp["p"], pp.get("t", ""), r.get("k"), (int(no), int(k)) in done, int(no) in whole)); break
rows.sort(key=lambda x: (x[5], x[6], x[2], x[0], x[1]))
print("教科書 p.%d〜%d の選択肢（未出題を先に。出題済み＝済、問題ごと出題済み＝問済）" % (lo, hi if hi < 10 ** 6 else 0))
for no, k, p, t, q, d, w in rows:
    print("問題%d の選択肢%d\tp.%d\t%s\t%s%s%s" % (no, k, p, t, q, "\t[済]" if d else "", "\t[問済]" if w else ""))
print("件数", len(rows))
