#!/usr/bin/env python3
"""TeamDeadlines - run: python app.py  then open http://localhost:8000
Teammates on the same network use http://<your-ip>:8000. No installs needed."""
import json, os, random, string, threading, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
DB = os.path.join(os.environ.get("DATA_DIR","."), "data.json"); LOCK = threading.Lock()
def load():
    return json.load(open(DB)) if os.path.exists(DB) else {}
def save(d): json.dump(d, open(DB, "w"), indent=1)

HTML = """<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>TeamDeadlines</title><style>
*{box-sizing:border-box}body{font-family:system-ui,sans-serif;background:#f4f6fa;margin:0;color:#1d2433}
header{background:#2b5cff;color:#fff;padding:14px 20px;display:flex;justify-content:space-between;align-items:center}
main{max-width:860px;margin:20px auto;padding:0 14px}.card{background:#fff;border-radius:10px;padding:16px;margin-bottom:14px;box-shadow:0 1px 4px #0001}
input,button{padding:9px 12px;border-radius:7px;border:1px solid #cbd3e1;font-size:14px}button{background:#2b5cff;color:#fff;border:0;cursor:pointer}
button.g{background:#e8ecf5;color:#1d2433}button.r{background:#e5484d}.row{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}
.tag{display:inline-block;padding:2px 9px;border-radius:12px;font-size:12px;margin:2px;background:#e8ecf5}.tag.d{background:#d3f5de}
.over{color:#e5484d;font-weight:600}.code{font-size:22px;letter-spacing:3px;font-weight:700}
</style></head><body><header><b>TeamDeadlines</b><span id=who></span></header><main id=app></main>
<script>
let me=localStorage.me||"",room=localStorage.room||"",data=null;
const $=s=>document.querySelector(s),api=async(p,m="GET",b)=>{const r=await fetch("/api/"+p,{method:m,headers:{"Content-Type":"application/json"},body:b?JSON.stringify(b):undefined});const j=await r.json();if(!r.ok)throw j.error;return j};
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function home(){$("#who").textContent=me;$("#app").innerHTML=`<div class=card><h3>Your name</h3><div class=row><input id=nm value="${esc(me)}" placeholder="e.g. Ravi"><button onclick="setMe()">Save</button></div></div>
<div class=card><h3>Create a room</h3><div class=row><input id=rn placeholder="Room name (e.g. Marketing Team)"><button onclick="create()">Create</button></div></div>
<div class=card><h3>Join a room</h3><div class=row><input id=rc placeholder="Room code" style="text-transform:uppercase"><button onclick="join()">Join</button></div></div>`}
function setMe(){me=$("#nm").value.trim();localStorage.me=me;home()}
async function create(){setMe();if(!me)return alert("Enter your name");try{const r=await api("rooms","POST",{name:$("#rn").value||"Team",user:me});enter(r.code)}catch(e){alert(e)}}
async function join(){setMe();if(!me)return alert("Enter your name");try{const c=$("#rc").value.trim().toUpperCase();await api("join","POST",{code:c,user:me});enter(c)}catch(e){alert(e)}}
function enter(c){room=c;localStorage.room=c;refresh()}
function leave(){room="";localStorage.room="";data=null;home()}
async function refresh(){if(!room)return;try{data=await api("room/"+room);draw()}catch(e){leave()}}
function draw(){if(document.activeElement&&["INPUT"].includes(document.activeElement.tagName)&&document.activeElement.closest("#form"))return;
const now=new Date().toISOString().slice(0,16);
const tasks=[...data.tasks].sort((a,b)=>a.deadline.localeCompare(b.deadline));
$("#who").textContent=me;
$("#app").innerHTML=`<div class=card><div class=row style="justify-content:space-between"><div><h2 style=margin:0>${esc(data.name)}</h2>Share code: <span class=code>${data.code}</span></div><button class=g onclick=leave()>Leave view</button></div>
<div>Members: ${data.members.map(m=>`<span class=tag>${esc(m)}</span>`).join("")}</div></div>
<div class=card id=form><h3>New deadline</h3><div class=row><input id=tt placeholder="Task title" style="flex:2"><input id=td type=datetime-local></div>
<div class=row><label><input type=checkbox id=all checked onchange="document.querySelectorAll('.as').forEach(x=>x.checked=this.checked)"> Everyone</label>
${data.members.map(m=>`<label><input type=checkbox class=as value="${esc(m)}" checked> ${esc(m)}</label>`).join(" ")}</div>
<button onclick=addTask()>Assign task</button></div>
${tasks.map(t=>{const dn=t.assignees.filter(a=>t.done[a]).length,od=t.deadline<now&&dn<t.assignees.length;return `<div class=card><div class=row style="justify-content:space-between"><b>${esc(t.title)}</b>
<span class="${od?'over':''}">Due ${t.deadline.replace('T',' ')} ${od?'(overdue)':''}</span></div>
<div>${t.assignees.map(a=>`<span class="tag ${t.done[a]?'d':''}">${t.done[a]?'✔ ':''}${esc(a)}</span>`).join("")}</div>
<div class=row><small>${dn}/${t.assignees.length} done · by ${esc(t.by)}</small>
${t.assignees.includes(me)?`<button onclick="tog('${t.id}')">${t.done[me]?'Mark not done':'Mark my part done'}</button>`:""}
${t.by===me?`<button class=r onclick="del('${t.id}')">Delete</button>`:""}</div></div>`}).join("")||"<div class=card>No tasks yet.</div>"}`}
async function addTask(){const a=[...document.querySelectorAll(".as:checked")].map(x=>x.value);
try{await api("room/"+room+"/tasks","POST",{title:$("#tt").value,deadline:$("#td").value,assignees:a,user:me});refresh()}catch(e){alert(e)}}
async function tog(id){await api(`room/${room}/tasks/${id}/toggle`,"POST",{user:me});refresh()}
async function del(id){await api(`room/${room}/tasks/${id}`,"DELETE",{user:me});refresh()}
if(room&&me)refresh();else home();setInterval(refresh,5000);
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def out(self,obj,code=200,ctype="application/json"):
        b = obj.encode() if isinstance(obj,str) else json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type",ctype+"; charset=utf-8")
        self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def body(self):
        n=int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}") if n else {}
    def handle_any(self,method):
        path=self.path.split("?")[0]
        if method=="GET" and path=="/": return self.out(HTML,200,"text/html")
        p=[x for x in path.split("/") if x]
        if not p or p[0]!="api": return self.out({"error":"not found"},404)
        b=self.body() if method!="GET" else {}
        with LOCK:
            d=load(); res=self.route(method,p[1:],b,d); save(d)
        self.out(*res)
    def route(self,m,p,b,d):
        user=(b.get("user") or "").strip()[:40]
        if m=="POST" and p==["rooms"]:
            if not user: return ({"error":"name required"},400)
            code=''.join(random.choices(string.ascii_uppercase+string.digits,k=6))
            d[code]={"code":code,"name":(b.get("name") or "Team")[:60],"members":[user],"tasks":[]}
            return ({"code":code},)
        if m=="POST" and p==["join"]:
            r=d.get((b.get("code") or "").upper())
            if not r or not user: return ({"error":"Room not found"},404)
            if user not in r["members"]: r["members"].append(user)
            return ({"ok":True},)
        if len(p)>=2 and p[0]=="room":
            r=d.get(p[1])
            if not r: return ({"error":"Room not found"},404)
            if m=="GET" and len(p)==2: return (r,)
            if m=="POST" and p[2:]==["tasks"]:
                if user not in r["members"]: return ({"error":"join the room first"},403)
                a=[x for x in b.get("assignees",[]) if x in r["members"]]
                if not b.get("title") or not b.get("deadline") or not a: return ({"error":"title, deadline and at least one assignee required"},400)
                r["tasks"].append({"id":uuid.uuid4().hex[:8],"title":b["title"][:120],"deadline":b["deadline"],"assignees":a,"done":{},"by":user})
                return ({"ok":True},)
            if len(p)>=4 and p[2]=="tasks":
                t=next((x for x in r["tasks"] if x["id"]==p[3]),None)
                if not t: return ({"error":"no task"},404)
                if m=="POST" and p[4:]==["toggle"] and user in t["assignees"]:
                    t["done"][user]=not t["done"].get(user,False); return ({"ok":True},)
                if m=="DELETE" and t["by"]==user:
                    r["tasks"].remove(t); return ({"ok":True},)
                return ({"error":"not allowed"},403)
        return ({"error":"bad request"},400)
    def do_GET(self): self.handle_any("GET")
    def do_POST(self): self.handle_any("POST")
    def do_DELETE(self): self.handle_any("DELETE")

if __name__=="__main__":
    port=int(os.environ.get("PORT",8000))
    print("Running on port",port)
    ThreadingHTTPServer(("0.0.0.0",port),H).serve_forever()
