import os, random, secrets, time, threading
from flask import Flask, request, session, jsonify, abort, render_template_string

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)
https = os.getenv("WEB_URL", "").startswith("https://")  # Telegram may show the page in a frame
app.config.update(SESSION_COOKIE_SAMESITE="None" if https else "Lax", SESSION_COOKIE_SECURE=https)
ROOMS, LOCK, GAP = {}, threading.Lock(), 6  # rooms live in memory; seconds per call

def make_card(number):
    rng = random.Random(number)  # the same cartela number always gives the same card
    cols = [rng.sample(range(i * 15 + 1, i * 15 + 16), 5) for i in range(5)]
    flat = [cols[c][r] for r in range(5) for c in range(5)]
    flat[12] = 0  # free square
    return flat

CARTELAS = {n: make_card(n) for n in range(1, 201)}

r5 = range(5)
LINES = ([[r * 5 + c for c in r5] for r in r5] + [[r * 5 + c for r in r5] for c in r5]
         + [[i * 6 for i in r5], [i * 4 + 4 for i in r5]])

def called(room):
    if room["start"] is None:
        return []
    end = room["end"] or time.time()
    return room["balls"][:min(75, int((end - room["start"]) // GAP) + 1)]

def state(code):
    room = ROOMS.get(code) or abort(404)
    pid = session.get("rooms", {}).get(code)
    if pid not in room["players"]:
        abort(403)
    p = room["players"][pid]
    return jsonify(code=code, card=CARTELAS.get(p["cartela"]), cartela=p["cartela"],
                   taken=[x["cartela"] for x in room["players"].values() if x["cartela"]], host=pid == room["host"], called=called(room),
                   started=room["start"] is not None, winner=room["winner"],
                   players=[x["name"] for x in room["players"].values()])

@app.get("/")
def home():
    return render_template_string(PAGE)

@app.post("/api/<action>")
def api(action):
    data = request.get_json()  # JSON only, which blocks cross-site form posts
    code = str(data.get("code", "")).upper().strip()
    with LOCK:
        if action in ("create", "join"):
            name = str(data.get("name", "")).strip()[:20]
            if not name:
                return jsonify(error="Enter your name."), 400
            pid = secrets.token_hex(8)
            if action == "create":
                for old in [k for k, v in ROOMS.items() if time.time() - v["made"] > 21600]:
                    del ROOMS[old]
                code = "".join(random.choices("ABCDEFGHJKMNPQRSTUVWXYZ", k=5))
                ROOMS[code] = dict(players={}, host=pid, start=None, end=None, winner=None,
                                   balls=random.sample(range(1, 76), 75), made=time.time())
            room = ROOMS.get(code)
            if not room or room["start"] is not None:
                return jsonify(error="Room not found, or the game has started."), 400
            room["players"][pid] = {"name": name, "cartela": None}
            session["rooms"] = {code: pid}
            return state(code)
        state(code)  # checks that the caller is in this room
        room, pid = ROOMS[code], session["rooms"][code]
        if action == "start" and pid == room["host"] and room["start"] is None:
            if not all(x["cartela"] for x in room["players"].values()):
                return jsonify(error="Wait until every player picks a cartela."), 400
            room["start"] = time.time()
        if action == "pick" and room["start"] is None:
            n = data.get("cartela")
            if n not in range(1, 201) or any(x["cartela"] == n for k, x in room["players"].items() if k != pid):
                return jsonify(error="That cartela is taken. Pick another."), 400
            room["players"][pid]["cartela"] = n
        if action == "claim" and not room["winner"]:
            p, seen = room["players"][pid], set(called(room)) | {0}
            if not any(all(CARTELAS[p["cartela"]][i] in seen for i in line) for line in LINES):
                return jsonify(error="Not a bingo yet. Keep playing."), 400
            room["winner"], room["end"] = p["name"], time.time()
        return state(code)

PAGE = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bingo Hall</title><script src="https://telegram.org/js/telegram-web-app.js"></script><link rel="manifest" href="/static/manifest.json">
<style>body{margin:0;background:#12355b;color:#fff;font:17px/1.5 system-ui,sans-serif}
main{max-width:420px;margin:auto;padding:16px;text-align:center}
input,button{font:inherit;padding:12px;margin:4px 0;width:100%;box-sizing:border-box;border:0;border-radius:8px}
button{background:#ffd23f;color:#101c2c;font-weight:700}
#picks{display:grid;grid-template-columns:repeat(8,1fr);gap:3px}#picks button{padding:8px 0;margin:0;font-size:14px}#picks .mine{background:#e0368c;color:#fff}#picks button:disabled{opacity:.25}
#card{display:grid;grid-template-columns:repeat(5,1fr);gap:4px;background:#fff;color:#101c2c;padding:8px;border-radius:12px}
#card button{aspect-ratio:1;padding:0;margin:0;border-radius:50%;background:#e8eef5}
#card button.on{background:#e0368c;color:#fff}#ball{font-size:3.5rem;font-weight:800;color:#ffd23f}
[hidden]{display:none!important}</style>
<main><h1>Bingo Hall</h1><p id="msg" role="alert"></p>
<section id="lobby"><input id="name" placeholder="Your name" maxlength="20"><button id="create">Create a room</button>
<input id="code" placeholder="Room code" maxlength="5"><button id="join">Join room</button></section>
<section id="game" hidden><p id="info"></p><button id="start">Start game</button><div id="ball" aria-live="polite"></div>
<p id="past"></p><div id="picks"></div><p id="mine"></p><div id="card" hidden></div><button id="claim">Bingo!</button></section></main>
<script>
const $=id=>document.getElementById(id);let room="",drawn=0;
const tg=window.Telegram&&Telegram.WebApp;
if(tg){tg.ready();tg.expand();$("name").value=tg.initDataUnsafe?.user?.first_name||""}
const tag=n=>"BINGO"[Math.floor((n-1)/15)]+" "+n;
let picked=0;
for(let n=1;n<=200;n++){const b=document.createElement("button");b.textContent=n;
  b.onclick=()=>{picked=n;api("pick")};$("picks").append(b)}
async function api(action,quiet){
  const res=await fetch("/api/"+action,{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({cartela:picked,name:$("name").value,code:room||$("code").value})});
  const s=await res.json().catch(()=>({error:"Room closed. Reload the page."}));
  if(!res.ok){$("msg").textContent=s.error;return}
  if(!quiet)$("msg").textContent="";
  show(s)}
function show(s){
  room=s.code;$("lobby").hidden=true;$("game").hidden=false;
  $("picks").hidden=s.started;$("card").hidden=!s.card;
  $("mine").textContent=s.cartela?"Your cartela: "+s.cartela:"Pick a cartela";
  [...$("picks").children].forEach((x,i)=>{const n=i+1;x.className=n===s.cartela?"mine":"";x.disabled=n!==s.cartela&&s.taken.includes(n)});
  if(s.card&&drawn!==s.cartela){drawn=s.cartela;$("card").textContent="";
    for(const h of "BINGO"){const x=document.createElement("b");x.textContent=h;$("card").append(x)}
    s.card.forEach(n=>{const x=document.createElement("button");x.textContent=n||"FREE";if(!n)x.className="on";
    else x.onclick=()=>x.classList.toggle("on");$("card").append(x)})}
  $("info").textContent="Room "+s.code+". Players: "+s.players.join(", ");
  $("start").hidden=!s.host||s.started;$("claim").hidden=!s.started||!!s.winner;
  const c=s.called;$("ball").textContent=s.winner?s.winner+" wins!":c.length?tag(c.at(-1)):"Waiting";
  $("past").textContent=c.length?"Called: "+c.map(tag).reverse().join(", "):""}
for(const a of ["create","join","start","claim"])$(a).onclick=()=>api(a);
setInterval(()=>{if(room)api("state",true)},2000);
</script>"""

if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), threaded=True)
