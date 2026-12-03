# 旧形式の回(最後に「これで完成」の問題まるごと=kanzen部品)を、新形式(選択肢1つずつの○×=kopt部品を本文の途中に置く)へ作り直す。
# 回の番号・ファイル名・日付・クイズ(qid)・目標・地図は変えない(既読は回の番号で保存されているので、そのまま残る)。
# 使い方: python3 scripts/kokusai_convert_kanzen.py 60 61 ... (回の番号)。選択肢の候補は kanzen_pages.json(選択肢→教科書ページ)から選ぶ。問題文は扱わない。
import json, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BR = os.path.join(ROOT, "data", "briefs", "kokusai")
KIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kokusai_kit")
J = lambda f: json.load(open(os.path.join(BR, f), encoding="utf-8"))
pages = J("kanzen_pages.json")["pages"]
js = open(os.path.join(KIT, "kit.js"), encoding="utf-8").read()
css = open(os.path.join(KIT, "kit.css"), encoding="utf-8").read()
newcss = css[css.index(".kzst{"):]
used = set()


def options_for(no, want=2):
    P = pages.get(str(no), {})
    hits = [(k, P[k]) for k in "12345" if k in P and P[k].get("k") == "hit"]
    near = [(k, P[k]) for k in "12345" if k in P and P[k].get("k") != "hit"]
    return [int(k) for k, _ in (hits + near)[:want]]


def conv(n):
    fn = "%02d.html" % n if n < 100 else "%d.html" % n
    path = os.path.join(BR, fn)
    h = open(path, encoding="utf-8").read()
    m = re.search(r'(<script id="kdata" type="application/json">)(.*?)(</script>)', h, re.S)
    d = json.loads(m.group(2).replace("<\\/", "</").replace("<\\!--", "<!--"))
    parts = d["parts"]
    kz = [p for p in parts if p["type"] == "kanzen"]
    if not kz:
        return "skip(kanzen なし)"
    nums = kz[0]["items"]
    opts = {no: options_for(no, 2) for no in nums}
    total = sum(len(v) for v in opts.values())
    for no in nums:                      # 少なければ3つめも足す(合計6以上)
        if total >= 6: break
        more = options_for(no, 3)
        if len(more) > len(opts[no]): opts[no] = more; total += 1
    # 部品にidを付ける
    cnt = {}
    for p in parts:
        if p["type"] in ("map", "compare", "traps", "bullets", "pair", "numbers") and not p.get("id"):
            base = {"map": "map", "compare": "cmp", "traps": "traps", "bullets": "b", "pair": "pair", "numbers": "num"}[p["type"]]
            cnt[base] = cnt.get(base, 0) + 1
            p["id"] = base if cnt[base] == 1 and base in ("map", "traps", "num") else "%s%d" % (base, cnt[base])
    # 各問題の選択肢を、その問題を扱う部品(タイトルに「問題N」)の直後に置く。見つからなければ、ひっかけ(traps)の直後。
    def owner(no):
        for i, p in enumerate(parts):
            t = re.sub(r"<[^>]*>", "", p.get("title") or "")
            if p["type"] in ("compare", "bullets", "pair") and re.search(r"問題[0-9・]*\b%d\b" % no, t):
                return i
        return None
    after = {}
    for no in nums:
        i = owner(no)
        if i is None:
            i = next((j for j, p in enumerate(parts) if p["type"] == "traps"), None)
        if i is None:
            i = next(j for j, p in enumerate(parts) if p["type"] == "map")
        after.setdefault(i, []).append(no)
    new = []
    for i, p in enumerate(parts):
        if p["type"] == "kanzen":
            continue
        new.append(p)
        if i in after:
            items = []
            for no in after[i]:
                for k in opts[no]:
                    if (no, k) in used: continue
                    used.add((no, k)); items.append({"no": no, "k": k})
            for c0 in range(0, len(items), 4):
                new.append({"type": "kopt", "title": "ここまでの確認：" + re.sub(r"<[^>]*>", "", p.get("title") or "本文"), "cap": "今の説明の内容で判断できる。文を読んで、正しいか誤りかを選ぶ。",
                            "back": p["id"], "items": items[c0:c0 + 4]})
    d["parts"] = new
    ni = sum(len(p["items"]) for p in new if p["type"] == "kopt")
    # 冒頭の目的の文を、新しい出し方に合わせる
    for p in new[:1]:
        if p["type"] == "bullets":
            p["items"] = [re.sub(r"<b>解く問題</b>：これで完成 問題 (<b>.*?</b>)（番号だけ。問題文は端末の中にあります）", r"<b>選択肢の確認</b>：これで完成 問題 \1 から、選択肢を1つずつ「正しい／誤り」で判断する（合計%d個。本文の途中に置いてある）" % ni, x).replace("最後の問題で試す", "途中の○×で試す") for x in p["items"]]
    data = json.dumps(d, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    h2 = h[:m.start(2)] + data + h[m.end(2):]
    # kit.js を新しいものへ(kdata の後ろの <script>…</script> を置き換え)
    mj = re.search(r"(</script>\n<script>\n)(.*)(\n</script></body></html>)", h2, re.S)
    h2 = h2[:mj.start(2)] + js + h2[mj.end(2):]
    if ".kzgrid{" not in h2:
        h2 = h2.replace("</style>", newcss + "</style>", 1)
    open(path, "w", encoding="utf-8").write(h2)
    return "OK 選択肢%d個 kopt%d か所" % (ni, sum(1 for p in new if p["type"] == "kopt"))


if __name__ == "__main__":
    ka = J("kopt_assigned.json") if os.path.exists(os.path.join(BR, "kopt_assigned.json")) else {"assigned": {}}
    for v in ka["assigned"].values():
        for x in v: used.add(tuple(x))
    for a in sys.argv[1:]:
        r = conv(int(a)); print(a, r)
        if r.startswith("OK"):
            ka["assigned"][str(int(a))] = [[it["no"], it["k"]] for p in json.loads(re.search(r'<script id="kdata" type="application/json">(.*?)</script>', open(os.path.join(BR, "%02d.html" % int(a) if int(a) < 100 else "%d.html" % int(a)), encoding="utf-8").read(), re.S).group(1).replace("<\\/", "</").replace("<\\!--", "<!--"))["parts"] if p["type"] == "kopt" for it in p["items"]]
    json.dump(ka, open(os.path.join(BR, "kopt_assigned.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
