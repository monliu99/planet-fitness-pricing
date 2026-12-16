"""Minimal stdlib client for Dewey's MCP API (key from ~/.dewey_key; never printed).

Usage: python3 src/dewey_mcp.py list
       python3 src/dewey_mcp.py <tool> '<json args>' [max_chars]
"""
import json, sys, urllib.request, os
KEY=open(os.path.expanduser('~/.dewey_key')).read().strip()
URL='https://api.deweydata.io/mcp'
sid=None
def call(method, params=None, id_=1, notify=False):
    global sid
    body={"jsonrpc":"2.0","method":method}
    if params is not None: body["params"]=params
    if not notify: body["id"]=id_
    h={"X-API-Key":KEY,"Content-Type":"application/json","Accept":"application/json, text/event-stream","User-Agent":"yale-esai-pf-gym/0.1"}
    if sid: h["Mcp-Session-Id"]=sid
    req=urllib.request.Request(URL,data=json.dumps(body).encode(),headers=h)
    with urllib.request.urlopen(req,timeout=120) as r:
        sid=r.headers.get("Mcp-Session-Id") or sid
        t=r.read().decode()
    if notify: return None
    for line in t.splitlines():
        if line.startswith("data:"): t=line[5:]
    return json.loads(t)
call("initialize",{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"pfgym","version":"0.1"}})
call("notifications/initialized",notify=True)
if sys.argv[1]=="list":
    for t in call("tools/list",{},2)["result"]["tools"]: print(t["name"], json.dumps(t.get("inputSchema"))[:600], "\n   ", t.get("description","")[:800])
else:
    r=call("tools/call",{"name":sys.argv[1],"arguments":json.loads(sys.argv[2])},3)
    for c in r.get("result",{}).get("content",[]): print(c.get("text","")[:int(sys.argv[3]) if len(sys.argv)>3 else 6000])
    if "error" in r: print(r["error"])
