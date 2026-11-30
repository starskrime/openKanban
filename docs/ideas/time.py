import json, os, glob, collections, datetime as dt
P="/Users/bakirtalibov/.claude/projects/-Users-bakirtalibov-Desktop-claude-kanban"; S="106d23df-dcad-48fd-847d-b84002bcb590"
def t(s): return dt.datetime.fromisoformat(s.replace("Z","+00:00"))
# subagent wall time and what it spent it on (tool round trips)
tot=0; bash_time=0; n=0; slow=collections.Counter()
for f in glob.glob(os.path.join(P,S,"subagents","*.jsonl")):
    ts=[]; pend={}
    for line in open(f, errors="replace"):
        try: d=json.loads(line)
        except Exception: continue
        if not d.get("timestamp"): continue
        now=t(d["timestamp"]); ts.append(now); m=d.get("message") or {}
        for x in (m.get("content") or []) if isinstance(m.get("content"),list) else []:
            if not isinstance(x,dict): continue
            if x.get("type")=="tool_use": pend[x.get("id")]=(now,x.get("name"),json.dumps(x.get("input"))[:120])
            if x.get("type")=="tool_result" and x.get("tool_use_id") in pend:
                a,name,inp=pend.pop(x["tool_use_id"]); sec=(now-a).total_seconds()
                if name in ("Bash","bash"):
                    bash_time+=sec
                    key="selftest" if "selftest" in inp else ("plugin test" if "plugin test" in inp else ("git" if '"git ' in inp or "git -C" in inp else "other"))
                    slow[key]+=sec
    if len(ts)>1: tot+=(ts[-1]-ts[0]).total_seconds(); n+=1
print("subagents",n,"wall hours",round(tot/3600,1),"of which Bash hours",round(bash_time/3600,1))
print("Bash hours by kind:",{k:round(v/3600,1) for k,v in slow.items()})
# lead: time between a tool_use and its result (waiting on tools incl. hooks), and model think time
pend={}; tool_wait=collections.Counter(); think=0; prev=None
for line in open(os.path.join(P,S+".jsonl"), errors="replace"):
    try: d=json.loads(line)
    except Exception: continue
    if not d.get("timestamp"): continue
    now=t(d["timestamp"]); m=d.get("message") or {}
    if d.get("type")=="assistant" and prev and prev[0]=="user": think+=min((now-prev[1]).total_seconds(),600)
    for x in (m.get("content") or []) if isinstance(m.get("content"),list) else []:
        if not isinstance(x,dict): continue
        if x.get("type")=="tool_use": pend[x.get("id")]=(now,x.get("name"))
        if x.get("type")=="tool_result" and x.get("tool_use_id") in pend:
            a,name=pend.pop(x["tool_use_id"]); tool_wait[name]+=min((now-a).total_seconds(),3600)
    prev=(d.get("type"),now)
print("lead model time (capped) hours",round(think/3600,1))
print("lead tool wait hours by tool:",{k:round(v/3600,2) for k,v in tool_wait.most_common(6)})
