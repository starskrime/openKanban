import json, os, glob, re, collections
P="/Users/bakirtalibov/.claude/projects/-Users-bakirtalibov-Desktop-claude-kanban"; S="106d23df-dcad-48fd-847d-b84002bcb590"
cfg={"implement":"sonnet","tests":"haiku","review":"sonnet","final_review":"opus","research":"sonnet","optimizer":"sonnet"}
tab=collections.Counter(); bad=[]; nested=0; skills=collections.Counter(); tools=collections.Counter()
for f in glob.glob(os.path.join(P,S,"subagents","*.jsonl")):
    first=None; mod=None
    for line in open(f, errors="replace"):
        try: d=json.loads(line)
        except Exception: continue
        m=d.get("message") or {}
        if first is None and d.get("type")=="user":
            c=m.get("content"); first=c if isinstance(c,str) else " ".join(x.get("text","") for x in c if isinstance(x,dict))
        if d.get("type")=="assistant" and isinstance(m,dict):
            mod=mod or m.get("model")
            for x in m.get("content") or []:
                if isinstance(x,dict) and x.get("type")=="tool_use":
                    tools[x.get("name")]+=1
                    if x.get("name") in ("Agent","Task"): nested+=1
                    if x.get("name")=="Skill": skills[(x.get("input") or {}).get("skill")]+=1
    role=None
    if first:
        r=re.search(r"Role:\s*(\w+)",first); role=r.group(1) if r else ("optimizer" if "optimizer" in first[:200] else None)
    short=(mod or "?").replace("claude-","").split("-")[0]
    tab[(role,short)]+=1
    if role in cfg and short!=cfg[role]: bad.append((role,short,os.path.basename(f)))
for k,v in sorted(tab.items(), key=lambda x:str(x)): print(k,v)
print("MISMATCH vs config:",len(bad)); [print(" ",b) for b in bad[:12]]
print("nested Agent calls inside subagents:",nested)
print("Skill calls inside subagents:",skills.most_common(8))
print("top tools inside subagents:",tools.most_common(8))
