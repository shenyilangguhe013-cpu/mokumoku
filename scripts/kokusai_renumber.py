# 国際関係ブリーフを「教科書の章の順」に組み直した18本へ番号付けし直す(1回限りの作業用)。
# 旧番号 → 新番号。作らない旧回のファイルは消す。index.json / questions.json / map.json / kopt_assigned.json も作り直す。
import json, os, re, sys
BR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "briefs", "kokusai")
ORDER = [72, 65, 73, 66, 67, 62, 70, 74, 64, 60, 68, 63, 76, 71, 61, 75, 54, 69]
M = {o: i + 1 for i, o in enumerate(ORDER)}
DATE = "2026-12-04"
THEME = {54: "安全保障の考え方と軍縮・兵器規制：予防展開・人間の安全保障からNPT・核兵器禁止条約・オタワ条約まで"}
J = lambda p: json.load(open(os.path.join(BR, p), encoding="utf-8"))
def dump(p, o): json.dump(o, open(os.path.join(BR, p), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
RX = re.compile(r'(<script id="kdata" type="application/json">)(.*?)(</script>)', re.S)
def rid(s):  # "54-inf" -> "17-inf"
    m = re.match(r"^(\d+)-(.+)$", s)
    return ("%d-%s" % (M[int(m.group(1))], m.group(2))) if m and int(m.group(1)) in M else None
docs = {}
for o in ORDER:
    h = open(os.path.join(BR, "%02d.html" % o), encoding="utf-8").read()
    m = RX.search(h)
    docs[o] = (h, m, json.loads(m.group(2).replace("<\\/", "</").replace("<\\!--", "<!--")))
# 知識マップ(map.json)：残す回の分だけ、idと参照先を付け替える
old_nodes = J("map.json")["nodes"]
nodes = []
for nd in old_nodes:
    if nd["n"] in M:
        x = dict(nd); x["n"] = M[nd["n"]]; x["id"] = rid(nd["id"])
        x["to"] = [rid(t) for t in nd.get("to", []) if rid(t)]
        x["refs"] = [rid(t) for t in nd.get("refs", []) if rid(t)]
        nodes.append(x)
qold = J("questions.json")["items"]
qnew = []
for q in qold:
    if q["n"] in M:
        x = dict(q); x["n"] = M[q["n"]]; x["id"] = "%d-%s" % (x["n"], q["id"].split("-", 1)[1]); x["date"] = DATE
        qnew.append(x)
out = {}
for o in ORDER:
    h, m, d = docs[o]; n = M[o]
    d["n"] = n; d["date"] = DATE; d["theme"] = THEME.get(o, d["theme"])
    parts = []
    for p in d["parts"]:
        if p["type"] == "retry": continue     # 旧い回の問題を指しているので外す
        if p["type"] == "quiz":
            for it in p["items"]:
                it["qid"] = "%d-%s" % (n, it["qid"].split("-", 1)[1])
        if p["type"] == "map":
            for nd in p["nodes"]:
                if nd.get("refs"): nd["refs"] = [rid(r) for r in nd["refs"] if rid(r)]
        parts.append(p)
    d["parts"] = parts
    d["cum"] = [x for x in nodes if x["n"] <= n]
    data = json.dumps(d, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    t = re.sub(r"<title>[^<]*</title>", "<title>国際関係 第%d回 %s</title>" % (n, d["theme"]), h[:m.start(2)]) + data + h[m.end(2):]
    out["%02d.html" % n] = t
# 書き出し：旧い回のファイルをすべて消してから、新しい回を書く
for f in os.listdir(BR):
    if re.match(r"^\d+\.html$", f): os.remove(os.path.join(BR, f))
for f, t in out.items(): open(os.path.join(BR, f), "w", encoding="utf-8").write(t)
dump("index.json", {"updated": DATE, "items": sorted([{"n": M[o], "date": DATE, "theme": docs[o][2]["theme"], "file": "%02d.html" % M[o]} for o in ORDER], key=lambda x: -x["n"])})
dump("questions.json", {"updated": DATE, "items": qnew})
dump("map.json", {"updated": DATE, "nodes": nodes})
ka = J("kopt_assigned.json"); new = {}
for o in ORDER:
    new[str(M[o])] = [[i["no"], i["k"]] for p in docs[o][2]["parts"] if p["type"] == "kopt" for i in p["items"]]
dump("kopt_assigned.json", {"assigned": new})
print("OK", len(out), "briefs; nodes", len(nodes), "questions", len(qnew))
