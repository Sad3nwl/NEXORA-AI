"""Ops Risk Agent: ONE agent, FOUR tools. An LLM decides which tools to call and writes the manager report.
Without ANTHROPIC_API_KEY it falls back to a scripted mode (fixed tool order, template text) so you can still test the tools.
Usage: python agent.py "What should I worry about today?" --as-of 2014-02-20"""
import os, json, sqlite3, argparse, datetime as dt
import tools

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
DB = os.path.join(os.path.dirname(__file__), "agent_runs.db")
SCHEMAS = [
 {"name": "predict_delay_risk", "description": "Score currently open incidents for the risk of running longer than 4 days. Use for questions about delays, backlog risk, which tickets to prioritise.",
  "input_schema": {"type": "object", "properties": {"top_n": {"type": "integer"}}}},
 {"name": "detect_volume_spike", "description": "Check whether the number of newly opened incidents was unusually high in the last days. Use for 'is something breaking?' questions.",
  "input_schema": {"type": "object", "properties": {"lookback_days": {"type": "integer"}}}},
 {"name": "find_ping_pong", "description": "Find open incidents bounced between many support groups or reopened. Use for process problems and routing issues.",
  "input_schema": {"type": "object", "properties": {"min_groups": {"type": "integer"}, "top_n": {"type": "integer"}}}},
 {"name": "team_pressure", "description": "Find support groups whose open backlog is far above their usual level. Use for workload and staffing questions.",
  "input_schema": {"type": "object", "properties": {"top_n": {"type": "integer"}}}},
]
SYSTEM = """You are an IT operations risk analyst for a large bank's service desk. You monitor incident data and brief a manager.
Rules:
- Decide which tools to call from the request; call only what is needed. Never invent numbers: every figure must come from a tool result.
- If a tool returns an error or finds nothing, say so plainly. Do not fill the gap.
- 'Long' means more than 4 days, which is OUR assumption (the data has no SLA field). Never claim an SLA breach.
- Predictions are probabilities from a moderate model (AUC about 0.77). Say 'likely' or 'at risk', never 'will'.
- Recommendations are suggestions for the manager, not orders. Keep the report short: Risk level, Findings, Suggested actions, Caveats."""

def call_tool(name, args):
    try: return tools.TOOL_FUNCS[name](**args)
    except Exception as e: return {"error": str(e)}

def run_llm(question, as_of):
    import anthropic
    client, calls = anthropic.Anthropic(), []
    messages = [{"role": "user", "content": f"Monitoring date: {as_of}\nRequest: {question}"}]
    for _ in range(8):
        r = client.messages.create(model=MODEL, max_tokens=1500, system=SYSTEM, tools=SCHEMAS, messages=messages)
        messages.append({"role": "assistant", "content": r.content})
        if r.stop_reason != "tool_use":
            return "".join(b.text for b in r.content if b.type == "text"), calls, "llm"
        results = []
        for b in r.content:
            if b.type == "tool_use":
                args = {**dict(b.input), "as_of": as_of}          # the date is set by the system, never chosen by the model
                calls.append({"tool": b.name, "args": args})
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": json.dumps(call_tool(b.name, args), default=str)})
        messages.append({"role": "user", "content": results})
    return "Stopped: too many steps.", calls, "llm"

def run_scripted(question, as_of):
    calls, res = [], {}
    for n in tools.TOOL_FUNCS:
        calls.append({"tool": n, "args": {"as_of": as_of}}); res[n] = call_tool(n, {"as_of": as_of})
    L = [f"OPERATIONS RISK REPORT as of {as_of} (scripted mode: no LLM, fixed tool order)"]
    d = res["predict_delay_risk"]
    L.append("Delay risk: " + (d["error"] if "error" in d else f"{d['high_risk_count_p>=0.5']} of {d['open_scored']} open incidents have risk >= 0.5; top: " + ", ".join(f"{x['incident']} ({x['risk']})" for x in d["top_risk"][:3])))
    s = res["detect_volume_spike"]
    L.append("Volume: " + ("; ".join(f"{x['date']}: {x['incidents']} vs typical {x['typical']}" for x in s["spikes"]) if s["spikes"] else "no unusual spike in the last days"))
    p = res["find_ping_pong"]
    L.append(f"Routing: {p['bounced_count']} open incidents passed through 4+ groups; worst: " + ", ".join(f"{x['incident']} ({x['groups']} groups)" for x in p["worst"][:3]))
    t = res["team_pressure"]
    L.append("Team pressure: " + ", ".join(f"{x['group']} ({x['open_now']} open vs {x['typical']} typical)" for x in t["most_loaded"][:3]))
    L.append("Caveat: 'long' = >4 days is an assumption; model AUC about 0.77; holidays can cause false spike alarms.")
    return "\n".join(L), calls, "scripted"

def run(question, as_of):
    report, calls, mode = (run_llm if os.getenv("ANTHROPIC_API_KEY") else run_scripted)(question, as_of)
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, ts TEXT, as_of TEXT, mode TEXT, question TEXT, tools TEXT, report TEXT)")
    con.execute("INSERT INTO runs(ts,as_of,mode,question,tools,report) VALUES (?,?,?,?,?,?)",
                (dt.datetime.now().isoformat(timespec="seconds"), as_of, mode, question, json.dumps([c["tool"] for c in calls]), report))
    con.commit(); con.close()
    return report, calls, mode

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("question", nargs="?", default="Give me today's operational risk briefing.")
    ap.add_argument("--as-of", default="2014-02-20"); a = ap.parse_args()
    rep, calls, mode = run(a.question, a.as_of)
    print(f"[mode: {mode}] tools called: {[c['tool'] for c in calls]}\n\n{rep}")
