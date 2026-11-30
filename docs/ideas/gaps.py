import json, os, glob, datetime as dt
P="/Users/bakirtalibov/.claude/projects/-Users-bakirtalibov-Desktop-claude-kanban"; S="106d23df-dcad-48fd-847d-b84002bcb590"
def t(s): return dt.datetime.fromisoformat(s.replace("Z","+00:00"))
idle=0; n=0; longest=[]
for f in glob.glob(os.path.join(P,S,"subagents","*.jsonl")):
    ts=[]
    for line in open(f, errors="replace"):
        try: d=json.loads(line)
        except Exception: continue
        if d.get("timestamp"): ts.append(t(d["timestamp"]))
    ts.sort()
    for a,b in zip(ts,ts[1:]):
        g=(b-a).total_seconds()
        if g>600: idle+=g; n+=1; longest.append(g)
print("gaps >10 min inside subagent transcripts:",n,"total hours",round(idle/3600,1),"longest min",round(max(longest)/60) if longest else 0)
