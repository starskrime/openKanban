import json, sys, os, glob, collections
P="/Users/bakirtalibov/.claude/projects/-Users-bakirtalibov-Desktop-claude-kanban"; S="106d23df-dcad-48fd-847d-b84002bcb590"
def scan(path):
    t=collections.Counter(); models=collections.Counter(); turns=0; first=last=None
    for line in open(path, errors="replace"):
        try: d=json.loads(line)
        except Exception: continue
        ts=d.get("timestamp"); 
        if ts: first=first or ts; last=ts
        m=d.get("message") or {}
        if d.get("type")=="assistant" and isinstance(m,dict):
            u=m.get("usage") or {}; mod=m.get("model","?")
            if u:
                turns+=1; models[mod]+=1
                for k in ("input_tokens","cache_creation_input_tokens","cache_read_input_tokens","output_tokens"): t[k]+=u.get(k,0) or 0
    return t, models, turns, first, last
lead=scan(os.path.join(P,S+".jsonl"))
print("LEAD turns",lead[2],"models",dict(lead[1]))
print("LEAD tokens",dict(lead[0]))
agg=collections.defaultdict(collections.Counter); cnt=collections.Counter(); per=[]
for f in glob.glob(os.path.join(P,S,"subagents","*.jsonl")):
    t,mods,turns,a,b=scan(f)
    mod=mods.most_common(1)[0][0] if mods else "?"
    cnt[mod]+=1; agg[mod].update(t); per.append((sum(t.values()),turns,mod,os.path.basename(f)))
for mod in agg: print("SUB",mod,"agents",cnt[mod],"tokens",dict(agg[mod]))
per.sort(reverse=True); print("TOP subagents by tokens:"); [print(" ",x) for x in per[:6]]
tot_sub=sum(sum(v.values()) for v in agg.values()); tot_lead=sum(lead[0].values())
print("TOTAL lead",tot_lead,"subagents",tot_sub)
