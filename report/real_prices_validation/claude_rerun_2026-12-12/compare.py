import csv, json, os, hashlib, sys
ROOT="<repo>"
RES=f"{ROOT}/vpp/results/R"; S="<scratch>"
before=set(open(f"{S}/before.txt").read().split()); after=set(open(f"{S}/after.txt").read().split())
new=sorted(d for d in after-before if not d.startswith("claude_rerun_risk") and "_20" in d)
ref={}
for r in csv.DictReader(open(f"{ROOT}/report/real_prices_validation/export_credit_sensitivity.csv")):
    ref[(r["market"],r["month"],float(r["alpha"]))]=r
def h(p): return hashlib.sha256(open(p,"rb").read()).hexdigest()
rows=[]; ok=True
for d in new:
    j=json.load(open(f"{RES}/{d}/run.json"))
    def find(o,k):
        if isinstance(o,dict):
            if k in o: return o[k]
            for v in o.values():
                r=find(v,k)
                if r is not None: return r
    alpha=float(find(j,"alpha")); parts=d.split("_"); market,month=parts[-2],parts[-1]
    r=ref[(market,month,alpha)]; cd=r["run_id"]
    res={}
    for f in ["summary.csv","value.csv","dispatch.csv","tests.csv"]:
        res[f]= h(f"{RES}/{d}/{f}")==h(f"{RES}/{cd}/{f}")
    # check counts in my run
    t=list(csv.DictReader(open(f"{RES}/{d}/tests.csv")))
    passed=sum(1 for x in t if x["passed"] in ("TRUE","True","true"))
    v=list(csv.DictReader(open(f"{RES}/{d}/value.csv")))[0]
    tv=float(v.get("total_value") or 0)
    same=all(res.values()); ok&=same
    rows.append([market,month,alpha,d,cd,passed,len(t),f"{tv:.2f}",f"{float(r['fleet_value_usd']):.2f}","identical" if same else "DIFFERS: "+",".join(k for k,x in res.items() if not x)])
rows.sort(key=lambda x:(x[0]!="sf",x[1],x[2]))
w=csv.writer(sys.stdout); w.writerow(["market","month","alpha","claude_run_id","codex_run_id","checks_passed","checks","claude_total_value_usd","codex_fleet_value_usd","summary_value_dispatch_tests_csv"]); w.writerows(rows)
print("RUNS",len(rows),"ALL_IDENTICAL",ok,"CHECKS_PASSED",sum(x[5] for x in rows),"OF",sum(x[6] for x in rows), file=sys.stderr)
for m,mo in [("sf","2026-04"),("nyc","2026-07")]:
    a=f"{RES}/claude_rerun_risk_{m}_{mo}"; b=f"{RES}/risk_{m}_{mo}"
    for f in ["hourly.csv","daily.csv","summary.csv"]:
        print("RISK",m,mo,f,"identical" if h(f"{a}/{f}")==h(f"{b}/{f}") else "DIFFERS", file=sys.stderr)
    ja=json.load(open(f"{a}/run.json")); jb=json.load(open(f"{b}/run.json"))
    print("RISK",m,mo,"run.json identical" if ja==jb else "run.json differs: "+",".join(k for k in ja if ja.get(k)!=jb.get(k)), file=sys.stderr)
