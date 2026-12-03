# 「ひっかけ」の後ろに固まった kopt(選択肢○×)を、教科書の項目名との一致が最も高い本文の部品の直後へ置き直す。
# 回の番号・日付・クイズ・既読は変えない。使い方: python3 scripts/kokusai_regroup_kopt.py 60 61 ...
import json, os, re, sys
BR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "briefs", "kokusai")
pages = json.load(open(os.path.join(BR, "kanzen_pages.json"), encoding="utf-8"))["pages"]
strip = lambda s: re.sub(r"<[^>]*>", "", s)
def texts(x):
    if isinstance(x, str): return [strip(x)]
    if isinstance(x, list): return [t for y in x for t in texts(y)]
    if isinstance(x, dict): return [t for k, y in x.items() if k not in ("type", "id", "back") for t in texts(y)]
    return []
bg = lambda s: {s[i:i + 2] for i in range(len(s) - 1)}
def topics(no, k):
    P = pages.get(str(no), {}); e = P.get(str(k), {})
    ts = [x["t"] for x in e.get("pp", [])[:2] if x.get("t")] + [P.get("sec", {}).get("name", "")]
    return [t for t in ts if t]
def score(no, k, ptxt):
    best = 0
    for t in topics(no, k):
        b = set()
        for seg in re.split(r"[／/・、\s()（）]+", t): b |= bg(seg)
        if b: best = max(best, len(b & ptxt) / len(b))
    return best
def run(n):
    fn = os.path.join(BR, "%02d.html" % n)
    h = open(fn, encoding="utf-8").read()
    m = re.search(r'(<script id="kdata" type="application/json">)(.*?)(</script>)', h, re.S)
    d = json.loads(m.group(2).replace("<\\/", "</").replace("<\\!--", "<!--"))
    parts = d["parts"]
    move = [it for p in parts if p["type"] == "kopt" and p.get("back") == "traps" for it in p["items"]]
    if not move: return "変更なし"
    cand = [(i, p, bg("".join(texts(p)))) for i, p in enumerate(parts) if p["type"] in ("bullets", "compare", "pair", "map", "traps", "numbers") and p.get("id") and i > 1]
    place = {}
    for it in move:
        sc = [(score(it["no"], it["k"], t) * {"map": 0.85, "numbers": 0.7}.get(p["type"], 1), -i, p["id"]) for i, p, t in cand]
        s, _, pid = max(sc)
        place.setdefault(pid if s > 0.2 else "traps", []).append(it)
    new = []
    for p in parts:
        if p["type"] == "kopt" and p.get("back") == "traps": continue
        new.append(p)
        if p.get("id") in place:
            its = place.pop(p["id"]); ttl = strip(p.get("title", "本文"))
            for c in range(0, len(its), 4):
                new.append({"type": "kopt", "title": "ここまでの確認：" + ttl, "cap": "今の説明の内容で判断できる。文を読んで、正しいか誤りかを選ぶ。", "back": p["id"], "items": its[c:c + 4]})
    d["parts"] = new
    data = json.dumps(d, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    open(fn, "w", encoding="utf-8").write(h[:m.start(2)] + data + h[m.end(2):])
    return "OK " + " ".join(("K%d@%s" % (len(p["items"]), p["back"])) for p in new if p["type"] == "kopt")
if __name__ == "__main__":
    for a in sys.argv[1:]: print(a, run(int(a)))
