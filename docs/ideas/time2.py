import json, os, glob, collections, datetime as dt
P="/Users/bakirtalibov/.claude/projects/-Users-bakirtalibov-Desktop-claude-kanban"; S="106d23df-dcad-48fd-847d-b84002bcb590"
def t(s): return dt.datetime.fromisoformat(s.replace("Z","+00:00"))
kind=collections.Counter(); calls=collections.Counter(); gen=0; turns=0; outtok=0; readlines=0; prompt_len=[]
for f in glob.glob(os.path.join(P,S,"subagents","*.jsonl")):
    pend={}; last=None; first=True
    for line in open(f, errors="replace"):
        try: d=json.loads(line)
        except Exception: continue
        if not d.get("timestamp"): continue
        now=t(d["timestamp"]); m=d.get("message") or {}
        if first and d.get("type")=="user":
            c=m.get("content"); prompt_len.append(len(c) if isinstance(c,str) else 0); first=False
        if d.get("type")=="assistant":
            turns+=1; u=m.get("usage") or {}; outtok+=u.get("output_tokens",0) or 0
            if last is not None: gen+=min((now-last).total_seconds(),900)
        last=now if d.get("type")=="user" else last
        for x in (m.get("content") or []) if isinstance(m.get("content"),list) else []:
            if not isinstance(x,dict): continue
            if x.get("type")=="tool_use": pend[x.get("id")]=(now,x.get("name"),json.dumps(x.get("input")))
            if x.get("type")=="tool_result" and x.get("tool_use_id") in pend:
                a,name,inp=pend.pop(x["tool_use_id"]); sec=(now-a).total_seconds()
                k=name
                if name in ("Bash","bash"):
                    k="bash:selftest" if "selftest" in inp else "bash:plugin test" if "plugin test" in inp else "bash:sed/grep/read" if any(w in inp for w in ("sed -n","grep ","cat ","awk ")) else "bash:git" if "git " in inp else "bash:graphify" if "graphify" in inp else "bash:other"
                kind[k]+=sec; calls[k]+=1
print("subagent model generation hours (time from tool result to next reply):",round(gen/3600,1),"over",turns,"turns, output tokens",outtok)
for k,v in kind.most_common(10): print(" ",k,"hours",round(v/3600,2),"calls",calls[k],"avg s",round(v/max(calls[k],1),1))
print("median brief chars",sorted(prompt_len)[len(prompt_len)//2] if prompt_len else 0)
