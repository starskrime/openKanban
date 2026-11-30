import json, os, glob, re, collections
P="/Users/bakirtalibov/.claude/projects/-Users-bakirtalibov-Desktop-claude-kanban"; S="106d23df-dcad-48fd-847d-b84002bcb590"
kinds=collections.Counter(); bash_tests=collections.Counter(); dur=[]
for f in glob.glob(os.path.join(P,S,"subagents","*.jsonl")):
    first=None; mod=None; nt=0; ts=[]
    for line in open(f, errors="replace"):
        try: d=json.loads(line)
        except Exception: continue
        if d.get("timestamp"): ts.append(d["timestamp"])
        m=d.get("message") or {}
        if first is None and d.get("type")=="user":
            c=m.get("content"); first=c if isinstance(c,str) else " ".join(x.get("text","") for x in c if isinstance(x,dict))
        if d.get("type")=="assistant":
            mod=mod or m.get("model")
            for x in m.get("content") or []:
                if isinstance(x,dict) and x.get("type")=="tool_use" and x.get("name") in ("Bash","bash"):
                    if "selftest" in json.dumps(x.get("input")): nt+=1
    short=(mod or "?").replace("claude-","").split("-")[0]
    if short=="opus" and first and not re.search(r"Role:",first): kinds[re.sub(r"\s+"," ",first[:70])]+=1
    if nt: bash_tests[short]+=nt
print("untagged opus agents, first words:"); [print(" ",k,v) for k,v in kinds.most_common(10)]
print("selftest runs inside subagents by model:",dict(bash_tests))
