# =====================================================================
#  เมืองจำลอง วัดและชุมชน  (Flask)   -> บันทึกไฟล์นี้เป็น app.py
#  ติดตั้ง:  pip install flask      รัน:  python app.py     เปิด: http://localhost:5000
#  แอดมิน:   กดปุ่ม ADMIN มุมขวาบนหน้าแรก  user = admin   password = 1234
#  ผู้จัดการ: แอดมินเพิ่มได้ที่ แถบแดงด้านบน > 👔 ผู้จัดการ  |  เมืองจำลอง GTA: /city (ข้อมูลเก็บที่ citydata.json, managers.json)
# =====================================================================
import json, os, threading, time
from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, request, jsonify, session, redirect, Response

app = Flask(__name__)
app.secret_key = 'wat-city-sim-change-me'
ADMIN_USER, ADMIN_PASS = 'ice1482et', '1842111482'
LOCK = threading.Lock()
MGR_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'managers.json')
try:
    MGRS = json.load(open(MGR_FILE, encoding='utf-8'))      # ผู้จัดการ {ชื่อ: hash รหัสผ่าน}
except Exception:
    MGRS = {}

def save_mgrs():
    json.dump(MGRS, open(MGR_FILE, 'w', encoding='utf-8'), ensure_ascii=False)

def is_ctl():            # แอดมินหรือผู้จัดการ ควบคุมเมืองได้
    return bool(session.get('adm') or session.get('mgr'))

# ธีมสี: (พื้นหลังเข้ม, พื้นหลังสว่าง, สีเน้น, สีตัวอักษร)
THEMES = {
    'gold': ('#2a1608', '#7a4a12', '#ffd36b', '#ffffff'),
    'red': ('#2b0505', '#8a1010', '#ff8a7a', '#ffffff'),
    'black': ('#050505', '#2a2a2a', '#ffffff', '#ffffff'),
    'blue': ('#06142b', '#124a8a', '#7ad0ff', '#ffffff'),
    'green': ('#06210f', '#13703a', '#8affb0', '#ffffff'),
    'purple': ('#1a0530', '#5a1a9a', '#e2a8ff', '#ffffff'),
    'pink': ('#2b0518', '#b0306e', '#ffb3d9', '#ffffff'),
    'white': ('#dcdce6', '#ffffff', '#7a1f1f', '#222222'),
    'orange': ('#2b1200', '#c45a00', '#ffc46b', '#ffffff'),
    'teal': ('#052224', '#0f7a80', '#7af5ee', '#ffffff'),
}

# คำสั่งของแต่ละฉาก  t=ชื่อคำสั่ง  ask=text(ใส่ชื่อใหม่)/pick(เลือกชื่อ)  st=สถานะที่ทำได้  to=สถานะใหม่(None=ลบ)
SCENES = {
    'temple': {'n': 'จำลองพระอุโบสถ', 'e': '🛕', 'cap': 100, 'cmds': [
        {'t': 'enter', 'l': '🙏 คนเข้าโบสถ์', 'ask': 'text', 'to': 'seated'},
        {'t': 'light', 'l': '🕯️ จุดธูปจุดเทียน', 'ask': 'pick', 'st': ['seated'], 'to': 'seated'},
        {'t': 'leave', 'l': '🚪 ออกโบสถ์', 'ask': 'pick', 'st': ['seated'], 'to': None}]},
    'sala': {'n': 'ถวายสังฆทานในศาลา', 'e': '🧺', 'cap': 12, 'cmds': [
        {'t': 'enter', 'l': '🚶 คนเข้าศาลา', 'ask': 'text', 'to': 'seated'},
        {'t': 'offer', 'l': '🧺 ถวายสังฆทาน', 'ask': 'pick', 'st': ['seated'], 'to': 'seated'},
        {'t': 'leave', 'l': '🚪 ออกศาลา', 'ask': 'pick', 'st': ['seated'], 'to': None}]},
    'crem': {'n': 'เผาศพ (เมรุ)', 'e': '🔥', 'cap': 0, 'cmds': [
        {'t': 'enter', 'l': '🪑 คนเข้าเก้าอี้', 'ask': 'text', 'to': 'wait'},
        {'t': 'flower', 'l': '🌼 วางดอกไม้จันทน์', 'ask': 'pick', 'st': ['wait'], 'to': 'wait'},
        {'t': 'home', 'l': '🏠 คนกลับบ้าน', 'ask': 'pick', 'st': ['wait'], 'to': None}]},
    'loy': {'n': 'ลอยกระทง', 'e': '🪷', 'cap': 0, 'cmds': [
        {'t': 'buy', 'l': '🪙 ซื้อกระทงและไปลอย', 'ask': 'text', 'to': 'away'}]},
    'mor': {'n': 'เวทีหมอลำ', 'e': '🎤', 'cap': 24, 'cmds': [
        {'t': 'enter', 'l': '🪑 คนเข้ามานั่งโต๊ะ', 'ask': 'text', 'to': 'seated'},
        {'t': 'stage', 'l': '💃 ขึ้นเวที', 'ask': 'pick', 'st': ['seated'], 'to': 'stage'},
        {'t': 'down', 'l': '⬇️ ลงจากเวที', 'ask': 'pick', 'st': ['stage'], 'to': 'seated'},
        {'t': 'home', 'l': '🏠 กลับบ้าน', 'ask': 'pick', 'st': ['seated', 'stage'], 'to': None}]},
    'market': {'n': 'ตลาดขายกระเทียม', 'e': '🧄', 'cap': 0, 'cmds': [
        {'t': 'enter', 'l': '🛒 ลูกค้าเข้าตลาด', 'ask': 'text', 'to': 'browse'},
        {'t': 'buy', 'l': '🧄 ซื้อกระเทียม', 'ask': 'pick', 'st': ['browse'], 'to': 'browse'},
        {'t': 'leave', 'l': '🚪 ออกจากตลาด', 'ask': 'pick', 'st': ['browse'], 'to': None}]},
    'alms': {'n': 'ตักบาตรยามเช้า', 'e': '🍚', 'cap': 10, 'cmds': [
        {'t': 'enter', 'l': '🙏 คนมารอใส่บาตร', 'ask': 'text', 'to': 'wait'},
        {'t': 'alms', 'l': '🍚 ใส่บาตร', 'ask': 'pick', 'st': ['wait'], 'to': 'wait'},
        {'t': 'leave', 'l': '🚪 กลับบ้าน', 'ask': 'pick', 'st': ['wait'], 'to': None}]},
    'songkran': {'n': 'สงกรานต์ สรงน้ำพระ', 'e': '💦', 'cap': 0, 'cmds': [
        {'t': 'enter', 'l': '🎉 คนเข้าร่วมงาน', 'ask': 'text', 'to': 'play'},
        {'t': 'splash', 'l': '💦 สาดน้ำ', 'ask': 'pick', 'st': ['play'], 'to': 'play'},
        {'t': 'bathe', 'l': '🙏 สรงน้ำพระ', 'ask': 'pick', 'st': ['play'], 'to': 'play'},
        {'t': 'leave', 'l': '🚪 กลับบ้าน', 'ask': 'pick', 'st': ['play'], 'to': None}]},
    'fortune': {'n': 'เสี่ยงเซียมซี', 'e': '🎋', 'cap': 0, 'cmds': [
        {'t': 'enter', 'l': '🙏 คนมาขอพร', 'ask': 'text', 'to': 'wait'},
        {'t': 'shake', 'l': '🎋 เขย่าเซียมซี', 'ask': 'pick', 'st': ['wait'], 'to': 'wait'},
        {'t': 'leave', 'l': '🚪 กลับบ้าน', 'ask': 'pick', 'st': ['wait'], 'to': None}]},
    'meditate': {'n': 'นั่งสมาธิ เดินจงกรม', 'e': '🧘', 'cap': 30, 'cmds': [
        {'t': 'enter', 'l': '🧘 คนเข้านั่งสมาธิ', 'ask': 'text', 'to': 'seated'},
        {'t': 'walk', 'l': '🚶 เดินจงกรม', 'ask': 'pick', 'st': ['seated'], 'to': 'seated'},
        {'t': 'leave', 'l': '🚪 กลับบ้าน', 'ask': 'pick', 'st': ['seated'], 'to': None}]},
}
DB = {'title': 'เมืองจำลอง วัดและชุมชน', 'theme': 'gold',
      'sc': {k: {'people': {}, 'ev': [], 'n': 0} for k in SCENES}}

# ---------------------------------------------------------------- API
@app.post('/api/login')
def login():
    d = request.get_json(force=True)
    u, p, role = str(d.get('u', '')), str(d.get('p', '')), d.get('role', 'admin')
    session.clear()
    if role == 'admin' and u == ADMIN_USER and p == ADMIN_PASS:
        session['adm'] = True
        return jsonify(ok=True)
    if role == 'manager' and u in MGRS and check_password_hash(MGRS[u], p):
        session['mgr'] = u
        return jsonify(ok=True)
    return jsonify(ok=False, msg='ชื่อหรือรหัสผ่านไม่ถูกต้อง')

@app.get('/api/mgr/list')
def mgr_list():
    if not session.get('adm'):
        return jsonify(ok=False), 403
    return jsonify(ok=True, names=sorted(MGRS))

@app.post('/api/mgr/add')            # เพิ่มผู้จัดการ: เฉพาะแอดมินเท่านั้น
def mgr_add():
    if not session.get('adm'):
        return jsonify(ok=False, msg='เฉพาะแอดมินเท่านั้น'), 403
    d = request.get_json(force=True)
    n, p = (d.get('name') or '').strip()[:20], str(d.get('pw') or '')
    if not n or len(p) < 4:
        return jsonify(ok=False, msg='ต้องมีชื่อ และรหัสผ่านอย่างน้อย 4 ตัว')
    MGRS[n] = generate_password_hash(p)
    save_mgrs()
    return jsonify(ok=True)

@app.post('/api/mgr/del')
def mgr_del():
    if not session.get('adm'):
        return jsonify(ok=False), 403
    MGRS.pop((request.get_json(force=True).get('name') or ''), None)
    save_mgrs()
    return jsonify(ok=True)

@app.get('/logout')
def logout():
    session.clear()
    return redirect('/')

@app.post('/api/settings')
def settings():
    if not is_ctl():
        return jsonify(ok=False), 403
    d = request.get_json(force=True)
    if d.get('title'):
        DB['title'] = d['title'][:60]
    if d.get('theme') in THEMES:
        DB['theme'] = d['theme']
    return jsonify(ok=True)

@app.post('/api/cmd')
def cmd():
    if not is_ctl():
        return jsonify(ok=False, msg='ไม่มีสิทธิ์'), 403
    d = request.get_json(force=True)
    k, t, nm = d.get('scene'), d.get('type'), (d.get('name') or '').strip()[:20]
    S = SCENES.get(k)
    if not S or not nm:
        return jsonify(ok=False, msg='ข้อมูลไม่ครบ')
    c = next((c for c in S['cmds'] if c['t'] == t), None)
    if not c:
        return jsonify(ok=False, msg='ไม่มีคำสั่งนี้')
    with LOCK:
        D = DB['sc'][k]
        ppl = D['people']
        seat = -1
        if c['ask'] == 'text':
            if nm in ppl and ppl[nm]['st'] != 'away':
                return jsonify(ok=False, msg='ชื่อนี้มีอยู่แล้ว')
            if S['cap']:
                used = {p['seat'] for p in ppl.values()}
                free = [i for i in range(S['cap']) if i not in used]
                if not free:
                    return jsonify(ok=False, msg='ที่นั่งเต็มแล้ว')
                seat = free[0]
            ppl[nm] = {'seat': seat, 'st': c['to']}
        else:
            p = ppl.get(nm)
            if not p or p['st'] not in c['st']:
                return jsonify(ok=False, msg='ตัวละครนี้ทำคำสั่งนี้ไม่ได้ในตอนนี้')
            seat = p['seat']
            if c['to'] is None:
                del ppl[nm]
            else:
                p['st'] = c['to']
        D['n'] += 1
        D['ev'].append({'id': D['n'], 'type': t, 'name': nm, 'seat': seat})
        D['ev'] = D['ev'][-300:]
    return jsonify(ok=True)

@app.get('/api/poll/<k>')
def poll(k):
    if k not in DB['sc']:
        return jsonify(ok=False), 404
    since = int(request.args.get('since', -1))
    with LOCK:
        D = DB['sc'][k]
        evs = [e for e in D['ev'] if e['id'] > since] if since >= 0 else []
        return jsonify(title=DB['title'], theme=DB['theme'], last=D['n'], events=evs,
                       people=[{'name': n, **p} for n, p in D['people'].items()])

# ---------------------------------------------------------------- HTML
CSS = """
:root{--a:#2a1608;--b:#7a4a12;--c:#ffd36b;--t:#fff}
*{box-sizing:border-box}
body{margin:0;font-family:'Sarabun','Noto Sans Thai',Tahoma,sans-serif;color:var(--t);
background:radial-gradient(circle at 50% 0,var(--b),var(--a));min-height:100vh;transition:background .6s}
.btn{border:0;cursor:pointer;font:inherit;font-weight:700;padding:12px 22px;border-radius:14px;color:#222;
background:linear-gradient(var(--c),#fff8);box-shadow:0 4px 14px #0006;transition:.15s}
.btn:hover{transform:translateY(-2px) scale(1.04)}.btn:active{transform:scale(.96)}
.center{min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:18px}
h1.hi{font-size:clamp(60px,12vw,130px);margin:0;color:var(--c);text-shadow:0 0 30px var(--c)}
h2.tt{font-size:clamp(22px,4vw,40px);margin:0}
.admtop{position:fixed;top:14px;right:14px}
.modal{position:fixed;inset:0;background:#000a;display:none;align-items:center;justify-content:center;z-index:50}
.modal.on{display:flex}
.box{background:var(--a);border:2px solid var(--c);border-radius:18px;padding:24px;min-width:280px;display:flex;flex-direction:column;gap:12px;color:var(--t)}
input,select{font:inherit;padding:10px;border-radius:10px;border:0;width:100%}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:20px;padding:30px;max-width:1100px;margin:auto}
.card{background:#0004;border:2px solid var(--c);border-radius:22px;padding:30px 16px;text-align:center;text-decoration:none;color:var(--t);
font-size:22px;font-weight:700;transition:.2s;backdrop-filter:blur(4px)}
.card:hover{transform:translateY(-6px) rotate(-1deg);background:#0007;box-shadow:0 0 28px var(--c)}
.card b{display:block;font-size:64px}
#line{position:fixed;top:0;left:0;right:0;height:4px;background:#e11;z-index:60}
#tab{position:fixed;top:0;left:50%;transform:translateX(-50%);width:70px;height:14px;background:#e11;border-radius:0 0 12px 12px;z-index:61;cursor:pointer}
#adm{position:fixed;top:0;left:0;right:0;z-index:59;background:var(--a);border-bottom:3px solid var(--c);padding:22px 14px 10px;
display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:center;transform:translateY(-110%);transition:.3s}
#adm.on{transform:none}#adm input,#adm select{width:auto}
.wrap{display:flex;gap:10px;padding:10px;height:calc(100vh - 20px)}
.stage{flex:1;display:flex;flex-direction:column;gap:8px;min-width:0}
.top{display:flex;align-items:center;gap:12px}.top h3{margin:0;font-size:22px;color:var(--c)}
canvas{width:100%;flex:1;min-height:0;object-fit:contain;border:3px solid var(--c);border-radius:16px;background:#000;box-shadow:0 0 30px #0008}
.side{width:190px;background:#0005;border:2px solid var(--c);border-radius:16px;padding:10px;overflow:auto}
.side h4{margin:0 0 8px;color:var(--c)}.side div{padding:5px 8px;margin:3px 0;border-radius:8px;background:#fff2;font-size:14px}
.side small{display:block;opacity:.7}
.ctl{display:flex;gap:8px;flex-wrap:wrap;justify-content:center}
@media(max-width:700px){.wrap{flex-direction:column;height:auto}.side{width:auto;max-height:150px}}
"""

def head(extra=''):
    return ('<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>' + DB['title'] + '</title><link href="https://fonts.googleapis.com/css2?family=Sarabun:wght@400;700&display=swap" rel="stylesheet">'
            '<style>' + CSS + extra + '</style></head><body>')

THEME_JS = ("const TH=" + json.dumps(THEMES) + ";function ap(n){const t=TH[n]||TH.gold,r=document.documentElement.style;"
            "r.setProperty('--a',t[0]);r.setProperty('--b',t[1]);r.setProperty('--c',t[2]);r.setProperty('--t',t[3])}ap('__THEME__');")

def admin_bar():
    opts = ''.join('<option %s>%s</option>' % ('selected' if k == DB['theme'] else '', k) for k in THEMES)
    return ('<div id="line"></div><div id="tab" onclick="document.getElementById(\'adm\').classList.toggle(\'on\')"></div>'
            '<div id="adm"><a class="btn" href="/admin">🏠 เมนูแอดมิน</a><a class="btn" href="/home">👁️ หน้าผู้ใช้</a>'
            '<input id="stt" value="' + DB['title'] + '" placeholder="ชื่อเว็บไซต์"><select id="sth">' + opts + '</select>'
            '<button class="btn" onclick="saveSet()">💾 บันทึกชื่อ/ธีม</button><a class="btn" href="/game">🏙️ เข้าเมือง</a>' + ('<button class="btn" onclick="mgrOpen()">👔 ผู้จัดการ</button>' if session.get('adm') else '') + '<a class="btn" href="/logout">ออกจากระบบ</a></div>'
            '<script>function saveSet(){fetch("/api/settings",{method:"POST",headers:{"Content-Type":"application/json"},'
            'body:JSON.stringify({title:stt.value,theme:sth.value})}).then(()=>{ap(sth.value);document.title=stt.value})}</script>' + (('<script>' + MGR_JS + '</script>') if session.get('adm') else ''))

@app.get('/')
def index():
    html = head() + """
<div class="admtop"><button class="btn" onclick="R='admin';m.classList.add('on')">ADMIN</button> <button class="btn" onclick="R='manager';m.classList.add('on')">👔 ผู้จัดการ</button></div>
<div class="center"><h1 class="hi">สวัสดี</h1><h2 class="tt">__TITLE__</h2>
<a class="btn" style="font-size:22px;text-decoration:none" href="/home">เข้าสู่ระบบ</a></div>
<div class="modal" id="m"><div class="box"><b>เข้าสู่ระบบหลังบ้าน</b><input id="u" placeholder="ชื่อผู้ใช้"><input id="p" type="password" placeholder="รหัสผ่าน">
<button class="btn" onclick="go()">เข้าสู่ระบบ</button><button class="btn" onclick="m.classList.remove('on')">ยกเลิก</button><span id="er"></span></div></div>
<script>""" + THEME_JS + """
var R='admin';function go(){fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({u:u.value,p:p.value,role:R})})
.then(r=>r.json()).then(d=>d.ok?location='/admin':er.textContent=d.msg)}</script></body></html>"""
    return html.replace('__TITLE__', DB['title']).replace('__THEME__', DB['theme'])

def menu(admin):
    base = '/admin/scene/' if admin else '/scene/'
    cards = ''.join('<a class="card" href="%s%s"><b>%s</b>%s</a>' % (base, k, s['e'], s['n']) for k, s in SCENES.items())
    html = head() + (admin_bar() if admin else '') + '<div class="center" style="min-height:auto;padding:60px 0 0"><h2 class="tt">' + DB['title'] + \
        '</h2><div>' + ('โหมดแอดมิน' if admin else 'เลือกการจำลอง') + '</div></div><div style="text-align:center"><a class="btn" style="font-size:22px;text-decoration:none" href="/city">🏙️ เมืองจำลอง GTA (บัญชี เงิน ร้านทอง)</a> <a class="btn" style="font-size:22px;text-decoration:none" href="/game">🎮 เมืองรวมฉากวัด (แนวนอน)</a></div><div class="grid">' + cards + '</div><script>' + THEME_JS + '</script></body></html>'
    return html.replace('__THEME__', DB['theme'])

@app.get('/home')
def home():
    return menu(False)

@app.get('/admin')
def admin():
    return menu(True) if is_ctl() else redirect('/')

@app.get('/scene/<k>')
def scene_user(k):
    return scene_page(k, False)

@app.get('/admin/scene/<k>')
def scene_admin(k):
    return scene_page(k, True) if is_ctl() else redirect('/')

def scene_page(k, adm):
    if k not in SCENES:
        return redirect('/home')
    html = head() + (admin_bar() if adm else '') + """
<div class="wrap"><div class="stage"><div class="top"><a class="btn" href="__BACK__">⬅</a><h3>__NAME__</h3></div>
<canvas id="cv" width="960" height="560"></canvas><div class="ctl" id="ctl"></div></div>
<div class="side"><h4>👥 รายชื่อ</h4><span id="pl"></span></div></div>
<div class="modal" id="m"><div class="box"><b id="mt"></b><div id="mi"></div><button class="btn" id="ok">ตกลง</button><button class="btn" onclick="m.classList.remove('on')">ยกเลิก</button><span id="er" style="color:#f88"></span></div></div>
<script>""" + THEME_JS + "const K='__K__',A=__A__,SCENES=" + json.dumps(SCENES) + ";" + SCENE_JS + "</script></body></html>"
    return (html.replace('__BACK__', '/admin' if adm else '/home').replace('__NAME__', SCENES[k]['e'] + ' ' + SCENES[k]['n'])
            .replace('__K__', k).replace('__A__', 'true' if adm else 'false').replace('__THEME__', DB['theme']))

# ---------------------------------------------------------------- JS ของฉากจำลอง
SCENE_JS = r"""
const $=id=>document.getElementById(id),cv=$('cv'),g=cv.getContext('2d'),S=SCENES[K];
const P={},NP=[];let last=-1,T=0,lit=0,flw=0,pb=0,kr=[],old='',recent=[],wp=[];
const H=s=>[...s].reduce((a,c)=>(a*31+c.charCodeAt(0))>>>0,7);
const R=(x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(x,y,w,h)},C=(x,y,r,c)=>{g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,7);g.fill()};
const L=(y0,y1,a,b)=>{const q=g.createLinearGradient(0,y0,0,y1);q.addColorStop(0,a);q.addColorStop(1,b);return q};
const TX=(t,x,y,sz,c)=>{g.fillStyle=c||'#fff';g.font='bold '+sz+'px Sarabun,Tahoma';g.textAlign='center';g.fillText(t,x,y)};
const rad=a=>a*Math.PI/180,lim=(x,y,a,l)=>[x+Math.sin(rad(a))*l,y+Math.cos(rad(a))*l];
function ln(a,b,w,c){g.strokeStyle=c;g.lineWidth=w;g.lineCap='round';g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.stroke()}
const sc=y=>.5+y/560*.55;

/* ---------- ตำแหน่งที่นั่ง / ทางเข้า ---------- */
function SP(i){
 if(K=='temple')return[480+((i%10)-4.5)*58,335+Math.floor(i/10)*20];
 if(K=='sala')return[270+(i%6)*84,340+Math.floor(i/6)*75];
 if(K=='mor'){const k=i>>2,s=i&3,o=[[-48,-22],[48,-22],[-48,30],[48,30]][s];return[170+(k%3)*240+o[0],300+Math.floor(k/3)*150+o[1]]}
 if(K=='alms')return[120+i*80,430];
 if(K=='meditate')return[150+(i%6)*130,300+Math.floor(i/6)*55];
 return[480,300]}
const SPAWN={temple:[480,590],sala:[480,590],crem:[60,540],loy:[990,305],mor:[480,590],market:[-30,520],alms:[480,590],songkran:[-30,540],fortune:[990,520],meditate:[480,590]}[K];
const BPS=['market','songkran','fortune'],BP=n=>[150+H(n)%650,400+((H(n)>>4)%5)*18],
 FT=['โชคดีมาก การเงินคล่องตัว','งานราบรื่น มีผู้ใหญ่ช่วย','รักสมหวัง รอยยิ้มมาเยือน','สุขภาพดี ใจเป็นสุข','ระวังคำพูด จะพบทางออก','ค้าขายดี กำไรงาม','สอบผ่าน ได้ข่าวดี','เดินทางปลอดภัย','เจอเพื่อนเก่า ได้โชคเล็ก ๆ','อดทนอีกนิด สำเร็จแน่'];
const stx=i=>250+(i%6)*85;

/* ---------- ท่าทางตัวละคร (มุมแขนขาเป็นองศา วัดจากแนวดิ่งลงล่าง) ---------- */
const BASE={tor:0,lt:-3,ls:-3,rt:3,rs:3,la:-8,lf:-12,ra:8,rf:12,drop:0,hd:0};
const FL={drop:22,lt:75,ls:100,rt:82,rs:96};
function pose(p){const o=p.pose,s=Math.sin(p.ph),t=T*6,w=Math.sin(t+p.ds),c=Math.cos(t+p.ds);let q={};
 if(o=='walk')q={lt:s*30,ls:s*30-8,rt:-s*30,rs:-s*30+8,la:-s*28,lf:-s*28-20,ra:s*28,rf:s*28+20,drop:-Math.abs(s)*2.5,tor:s*2+3,hd:Math.sin(p.ph*2)*2};
 else if(o=='floor')q={...FL,la:-15,lf:40,ra:12,rf:-45};
 else if(o=='chair')q={drop:12,lt:-60,ls:-8,rt:60,rs:8,la:-14,lf:45,ra:14,rf:-45};
 else if(o=='bow')q={...FL,tor:75,la:110,lf:100,ra:120,rf:105,hd:25};
 else if(o=='pray')q={la:-10,lf:100,ra:10,rf:-100,hd:8};
 else if(o=='prayf')q={...FL,la:-10,lf:100,ra:10,rf:-100,hd:8};
 else if(o=='offer')q={...FL,la:-165,lf:165,ra:165,rf:-165,hd:-8};
 else if(o=='carry')q={la:-12,lf:30,ra:28,rf:85};
 else if(o=='squat')q={drop:14,lt:-50,ls:-10,rt:50,rs:10,tor:25,la:-30,lf:30,ra:50,rf:95};
 else if(o=='throw')q={ra:140,rf:100,la:-30,lf:-50,tor:-8,lt:-14,ls:-14,rt:14,rs:14};
 else if(o=='shake')q={drop:14,lt:-50,ls:-10,rt:50,rs:10,tor:4,ra:140+Math.sin(T*18)*28,rf:140-Math.sin(T*18)*28,la:-35,lf:-45};
 else if(o=='zen')q={...FL,la:-20,lf:60,ra:20,rf:-60,hd:4,drop:22+Math.sin(T*1.5)*.8};
 else if(o=='sing')q={ra:120+w*20,rf:150,la:-20,lf:-30,tor:w*5,hd:w*8,drop:Math.abs(c)*2};
 else if(o=='dance')q=[
  {la:-150+w*25,lf:-160+w*25,ra:150-w*25,rf:160-w*25,lt:w*18,ls:w*18,rt:-w*18,rs:-w*18,tor:w*6,drop:Math.abs(c)*5},
  {la:-100+c*60,lf:-100+c*80,ra:100-c*60,rf:100-c*80,lt:-25,ls:-25+w*20,rt:25,rs:25+w*20,drop:6+c*6,tor:w*10},
  {la:-40,lf:-50+w*40,ra:40,rf:50+w*40,tor:w*14,hd:w*12,lt:-12,ls:-12,rt:12,rs:12,drop:Math.abs(c)*4},
  {la:-170+w*10,lf:-170,ra:60,rf:90+w*50,lt:w*30,ls:w*30+20,rt:-5,rs:-5,tor:c*8,drop:Math.abs(w)*6},
  {la:-90+w*40,lf:-90-w*40,ra:90+w*40,rf:90-w*40,tor:w*18,lt:w*10,ls:w*10,rt:w*10,rs:w*10,drop:Math.abs(c)*5}][p.ds%5];
 if(q.drop===undefined)q.drop=Math.sin(T*2+p.ds)*.6;return{...BASE,...q}}

function draw(p){
 if(!p.vis)return;const u=sc(p.y),a=p.A||pose(p);
 g.fillStyle='rgba(0,0,0,.28)';g.beginPath();g.ellipse(p.x,p.y,14*u,4*u,0,0,7);g.fill();
 const hip=[p.x,p.y-28*u+a.drop*u],tr=rad(a.tor),sh=[hip[0]+Math.sin(tr)*26*u,hip[1]-Math.cos(tr)*26*u];
 for(const sd of[-1,1]){const h=[hip[0]+sd*4*u,hip[1]],k=lim(h[0],h[1],sd<0?a.lt:a.rt,14*u),f=lim(k[0],k[1],sd<0?a.ls:a.rs,14*u);
  ln(h,k,6.5*u,p.pants);ln(k,f,5.5*u,p.pants);C(f[0],f[1],3*u,p.skin)}
 ln(hip,sh,11*u,p.shirt);
 let hand;
 for(const sd of[-1,1]){const s0=[sh[0]+sd*6*u,sh[1]+1*u],e=lim(s0[0],s0[1],sd<0?a.la:a.ra,11*u),h=lim(e[0],e[1],sd<0?a.lf:a.rf,11*u);
  ln(s0,e,5*u,p.shirt);ln(e,h,4*u,p.skin);C(h[0],h[1],2.6*u,p.skin);if(sd>0)hand=h}
 p.hand=hand;
 const hr=tr+rad(a.hd),hc=[sh[0]+Math.sin(hr)*12*u,sh[1]-Math.cos(hr)*12*u];
 C(hc[0],hc[1],8.5*u,p.skin);
 if(p.hair){g.fillStyle=p.hair;g.beginPath();g.arc(hc[0],hc[1],8.8*u,Math.PI*1.05,Math.PI*1.95);g.fill()}
 C(hc[0]-3*u,hc[1]-0.5*u,1*u,'#222');C(hc[0]+3*u,hc[1]-.5*u,1*u,'#222');
 if(p.item)item(p,u);
 p.top=[hc[0],hc[1]-12*u]}
function item(p,u){const[x,y]=p.hand,i=p.item;
 if(i=='flower'){C(x,y-3*u,5*u,'#ffd0e6');C(x,y-3*u,2.5*u,'#fff');}
 if(i=='bucket'){R(x-8*u,y-9*u,16*u,13*u,'#ff8a1f');R(x-9*u,y-11*u,18*u,3*u,'#c62828');R(x-2*u,y-6*u,4*u,8*u,'#ffe082')}
 if(i=='candle'){R(x-1.5*u,y-14*u,3*u,14*u,'#fff');C(x,y-17*u+Math.sin(T*20)*.8,3*u,'#ffb000')}
 if(i=='krathong'){g.fillStyle='#2e9b3e';g.beginPath();g.ellipse(x,y,10*u,4*u,0,0,7);g.fill();C(x,y-4*u,4*u,'#ff7eb6');C(x,y-9*u,2*u,'#ffb000')}
 if(i=='garlic'){C(x,y-3*u,7*u,'#f3ecd8');C(x-3*u,y-5*u,3*u,'#fff')}
 if(i=='food'){R(x-6*u,y-6*u,12*u,8*u,'#8d5a2b');C(x,y-7*u,5*u,'#fff')}
 if(i=='bowl'){g.fillStyle='#222';g.beginPath();g.arc(x,y-1*u,8*u,0,Math.PI);g.fill()}
 if(i=='cup'){R(x-4*u,y-10*u,8*u,12*u,'#c9302c')}
 if(i=='pot'){R(x-6*u,y-7*u,12*u,9*u,'#4aa3ff')}
 if(i=='coin')C(x,y,3*u,'#ffd700')}
function tag(p){if(!p.top||!p.name)return;let[x,y]=p.top;g.font='bold 12px Sarabun,Tahoma';const w=g.measureText(p.name).width+12;
 g.fillStyle='rgba(0,0,0,.6)';g.beginPath();g.roundRect(x-w/2,y-14,w,18,9);g.fill();TX(p.name,x,y-1,12,'#fff');
 if(p.say&&T<p.su){g.font='bold 13px Sarabun,Tahoma';const bw=g.measureText(p.say).width+18,bx=Math.max(bw/2+4,Math.min(956-bw/2,x));
  g.fillStyle='#fff';g.beginPath();g.roundRect(bx-bw/2,y-48,bw,26,10);g.fill();g.beginPath();g.moveTo(x-5,y-22);g.lineTo(x+5,y-22);g.lineTo(x,y-14);g.fill();
  TX(p.say,bx,y-30,13,'#222')}}

/* ---------- สร้างตัวละคร + ระบบคิวคำสั่ง ---------- */
const SK=['#f5cfa0','#e0ac69','#c68642','#8d5524'],HR=['#1a1a1a','#3b2314','#5a3a1a','#111'],
 mk=(name,seat)=>{const h=H(name);return{name,seat,x:SPAWN[0],y:SPAWN[1],pose:'stand',q:[],cur:null,ph:0,vis:K!='crem',ds:h%5,tm:0,
  shirt:'hsl('+h%360+',60%,48%)',pants:'hsl('+(h>>3)%360+',30%,26%)',skin:SK[h%4],hair:HR[(h>>2)%4]}};
const go=(x,y)=>({go:[x,y]}),ps=(po,d)=>({pose:po,dur:d||0}),say=(s,d,po)=>({say:s,dur:d,pose:po}),
 itm=i=>({do:p=>p.item=i}),act=f=>({do:f}),hide=()=>({do:p=>p.dead=true}),
 B3=[0,1,2].flatMap(()=>[ps('pray',.5),ps('bow',1)]);
function sm(p,dt){const t=pose(p),A=p.A||(p.A={...t}),r=Math.min(1,dt*(p.pose=='walk'?16:9));for(const k in t)A[k]+=(t[k]-A[k])*r}
function upd(dt){for(const n in P){const p=P[n];
 if(!p.cur){p.cur=p.q.shift();p.tm=0;if(p.cur){const c=p.cur;if(c.pose!==undefined)p.pose=c.pose;
  if(c.say){p.say=c.say;p.su=T+c.dur+.6}if(c.do){c.do(p);p.cur=null}}}
 const c=p.cur;
 if(c){if(c.go){const dx=c.go[0]-p.x,dy=c.go[1]-p.y,d=Math.hypot(dx,dy),mx=c.go[2]||105,sp=(p.v=Math.min(mx,(p.v||0)+dt*280,d*5+20))*dt;p.pose='walk';p.ph+=dt*p.v*.1;
   if(d<=sp){p.x=c.go[0];p.y=c.go[1];p.cur=null}else{p.x+=dx/d*sp;p.y+=dy/d*sp}}
  else{p.v=0;p.tm+=dt;if(p.tm>=(c.dur||0))p.cur=null}}
 else if(p.pose=='walk')p.pose='stand';
 if(p.dead)delete P[n];else sm(p,dt)}
 for(const k of kr)k.x=(k.x+k.v*dt+30)%1020-30;
 for(const w of wp){w.x+=w.vx*dt;w.y+=w.vy*dt;w.vy+=500*dt;w.l-=dt}wp=wp.filter(w=>w.l>0);
 for(const n of NP){n.ph+=dt*(n.mon?3.5:8);if(n.mon){if(n.hold>T){n.pose='carry';n.item='bowl';n.ph=0}else{n.pose='walk';n.item=null;n.x+=35*dt;if(n.x>1080)n.x=-120}}sm(n,dt)}}

/* ---------- แผนการเคลื่อนไหวของแต่ละคำสั่ง ---------- */
const WISH=['ขอให้โชคดี','ขอให้ร่ำรวย','ขอให้สุขภาพแข็งแรง','ขอให้สอบผ่าน','ขอให้ความรักสมหวัง','ขอให้ครอบครัวมีความสุข','ขอให้หายป่วยไว ๆ','ขอให้การงานก้าวหน้า','ขอให้ค้าขายดี','ขอให้เจอคนดี ๆ','ขอให้ไม่มีทุกข์โศก','ขอให้ปลอดภัยตลอดปี','ขอให้ถูกหวย','ขอให้เงินทองไหลมาเทมา','ขอบคุณแม่น้ำที่ให้น้ำ','ขอขมาพระแม่คงคา','ขอให้พ่อแม่อายุยืน','ขอให้มีแต่รอยยิ้ม','ขอให้ฝันเป็นจริง','ขอให้เพื่อนรักกันนาน','ขอให้ได้เลื่อนขั้น','ขอให้ลูกหลานเป็นคนดี','ขอให้เดินทางปลอดภัย','ขอให้มีบ้านมีรถ','ขอให้ใจเย็นลง','ขอให้ทุกวันเป็นวันดี','ขอให้ไร้โรคภัย','ขอให้ชีวิตราบรื่น','ขอให้พบความสงบ','ขอให้ทุกคนสบายดี'],
 EMO=['🐘','🌸','🌟','🐟','🪷','🕊️','🍀','💖','🌈','🦋','🐢','☀️'];
function wish(){let w;do{w=EMO[Math.random()*EMO.length|0]+' '+WISH[Math.random()*WISH.length|0]}while(recent.includes(w));recent.push(w);if(recent.length>14)recent.shift();return w}
const CH=['อิมานิ มะยัง ภันเต สังฆะทานานิ สะปะริวารานิ','ภิกขุสังฆัสสะ โอโณชะยามะ','สาธุ โน ภันเต ภิกขุสังโฆ อิมานิ สังฆะทานานิ สะปะริวารานิ ปะฏิคคัณหาตุ','อัมหากัง ทีฆะรัตตัง หิตายะ สุขายะ'];
const PL={
temple:{
 enter:p=>{const[x,y]=SP(p.seat);return[go(480,520),go(480,305),ps('pray',.6),...B3,go(x,305),go(x,y),ps('floor')]},
 light:p=>{const[x,y]=SP(p.seat);return[ps('stand',.3),go(x,305),go(330,300),ps('carry',.4),itm('candle'),act(()=>lit=Math.min(5,lit+1)),ps('carry',1.2),itm(null),go(630,300),ps('carry',1.2),go(480,305),ps('pray',.6),...B3,go(x,305),go(x,y),ps('floor')]},
 leave:p=>{const[x,y]=SP(p.seat);return[ps('stand',.4),go(x,305),go(480,305),go(480,590),hide()]}},
sala:{
 enter:p=>{const[x,y]=SP(p.seat);return[go(480,480),go(x,480),go(x,y),ps('chair')]},
 offer:p=>{const[x,y]=SP(p.seat);return[ps('stand',.4),go(x,470),go(130,430),ps('carry',.6),itm('bucket'),ps('carry',.8),go(480,300),ps('floor',.6),ps('offer',.5),
  ...CH.map(s=>say(s,3,'offer')),act(()=>pb=Math.min(6,pb+1)),itm(null),ps('prayf',1.5),say('สาธุ 🙏',1.5,'prayf'),ps('stand',.4),go(x,470),go(x,y),ps('chair')]},
 leave:p=>{const[x,y]=SP(p.seat);return[ps('stand',.4),go(x,470),go(480,470),go(480,590),hide()]}},
crem:{
 enter:p=>[],
 flower:p=>[act(p=>{p.x=60;p.y=540;p.vis=true}),itm('flower'),ps('carry'),go(480,440),go(480,340),go(480,300),ps('squat',1),act(()=>flw++),itm(null),
  say('ขอให้ไปสู่สุคติ 🙏',2.5,'pray'),go(480,440),go(60,545),act(p=>{p.vis=false;p.x=SPAWN[0];p.y=SPAWN[1]})],
 home:p=>[hide()]},
loy:{
 buy:p=>{const bx=450+Math.random()*350|0;return[go(345,310),ps('carry',.3),itm('coin'),say('หยอดเหรียญ 🪙',1.2,'carry'),itm(null),go(200,315),ps('carry',.5),itm('krathong'),go(bx,335),
  ps('squat',1),act(()=>{kr.push({x:bx,y:370+Math.random()*60,v:6+Math.random()*10,o:Math.random()*9})}),itm(null),say(wish(),3.5,'pray'),go(990,305),hide()]}},
mor:{
 enter:p=>{const[x,y]=SP(p.seat);return[go(480,520),go(x,520),go(x,y),ps('chair')]},
 stage:p=>{const[x,y]=SP(p.seat);return[ps('stand',.3),go(x,y+34),go(480,250),go(stx(p.seat),170),ps('dance')]},
 down:p=>{const[x,y]=SP(p.seat);return[ps('stand',.2),go(480,250),go(x,y+34),go(x,y),ps('chair')]},
 home:p=>[ps('stand',.3),go(480,520),go(930,520),hide()]},
market:{
 enter:p=>{const[x,y]=BP(p.name);return[go(150,480),go(x,y),ps('stand',.8)]},
 buy:p=>{const[x,y]=BP(p.name);return[go(x,y-40),go(480,300),say('ขอกระเทียมโลนึงจ้ะ 🧄',2.5,'stand'),ps('carry',1.2),itm('garlic'),say('ขอบคุณจ้ะ 💰',1.8,'carry'),go(x,y),ps('stand')]},
 leave:p=>[ps('stand',.5),go(80,500),go(-30,520),hide()]},
alms:{
 enter:p=>{const[x,y]=SP(p.seat);return[go(x,520),go(x,y),ps('stand',.5),itm('food')]},
 alms:p=>{const[x,y]=SP(p.seat);return[itm('food'),ps('carry',.6),act(q=>{const m=NP.filter(n=>n.mon).sort((a,b)=>Math.abs(a.x-q.x)-Math.abs(b.x-q.x))[0];if(!m)return;m.hold=T+14;q.q.unshift(go(m.x,372),ps('squat',.8),say('ใส่บาตร 🍚 สาธุ',2.8,'pray'),act(()=>{m.hold=T+1.5}),itm(null),ps('stand',.5),go(x,y))})]},
 leave:p=>[ps('stand',.4),go(480,590),hide()]},
songkran:{
 enter:p=>{const[x,y]=BP(p.name);return[go(x,y),ps('stand',.5)]},
 splash:p=>{const[x,y]=BP(p.name);return[go(150,440),ps('squat',.9),itm('pot'),ps('carry',.5),go(x,y-30),say('สุขสันต์สงกรานต์! 💦',1.5,'carry'),ps('throw',.35),
  act(q=>{for(let i=0;i<26;i++)wp.push({x:q.x+10,y:q.y-30,vx:130+Math.random()*140,vy:-160-Math.random()*80,l:1.4})}),ps('throw',.6),itm(null),ps('stand',.4),go(x,y)]},
 bathe:p=>{const[x,y]=BP(p.name);return[go(150,440),ps('squat',.8),itm('pot'),ps('carry',.3),go(480,330),say('สรงน้ำพระ ขอพร 🙏',2.2,'carry'),ps('throw',.4),
  act(()=>{for(let i=0;i<14;i++)wp.push({x:480,y:245,vx:(Math.random()-.5)*50,vy:Math.random()*30,l:.8})}),itm(null),ps('pray',1),go(x,y),ps('stand')]},
 leave:p=>[ps('stand',.4),go(-30,540),hide()]},
fortune:{
 enter:p=>{const[x,y]=BP(p.name);return[go(x,y),ps('stand',.5)]},
 shake:p=>{const[x,y]=BP(p.name),n=1+(Math.random()*28|0);return[go(480,400),ps('squat',.6),itm('cup'),ps('shake',3.5),say('เซียมซีใบที่ '+n+': '+FT[n%FT.length],4.5,'carry'),itm(null),ps('pray',1.2),go(x,y),ps('stand')]},
 leave:p=>[ps('stand',.4),go(990,520),hide()]},
meditate:{
 enter:p=>{const[x,y]=SP(p.seat);return[go(480,520),go(x,520),go(x,y),ps('prayf',.8),ps('zen')]},
 walk:p=>{const[x,y]=SP(p.seat);return[ps('stand',.9),go(x,y-22,45),go(x,282,45),go(840,282,38),go(840,538,38),go(110,538,38),go(110,282,38),go(x,282,38),go(x,y,45),ps('prayf',.8),ps('zen')]},
 leave:p=>[ps('stand',.5),go(480,590),hide()]}};

/* ---------- ฉากหลัง ---------- */
function seatsDots(){for(let i=0;i<100;i++){const[x,y]=SP(i);R(x-17,y-5,34,10,'rgba(255,230,160,.2)')}}
function buddha(x,y,k){const q=g.createRadialGradient(x,y-80*k,10,x,y-80*k,90*k);q.addColorStop(0,'#fff4b0');q.addColorStop(1,'rgba(255,200,60,0)');g.fillStyle=q;g.fillRect(x-100*k,y-180*k,200*k,200*k);
 g.fillStyle='#d9a21b';g.beginPath();g.moveTo(x-62*k,y);g.quadraticCurveTo(x-50*k,y-70*k,x,y-72*k);g.quadraticCurveTo(x+50*k,y-70*k,x+62*k,y);g.fill();
 C(x,y-90*k,23*k,'#e8b830');C(x,y-116*k,9*k,'#f4cc50');C(x,y-128*k,4*k,'#ffd84a');C(x-8*k,y-92*k,2*k,'#5a3a00');C(x+8*k,y-92*k,2*k,'#5a3a00');R(x-22*k,y-30*k,44*k,8*k,'#c48a10');
 g.fillStyle='#f6a6c8';g.beginPath();g.ellipse(x,y+4*k,80*k,10*k,0,0,7);g.fill()}
const BG={
temple(){R(0,0,960,230,'#6e1a1a');g.fillStyle=L(230,560,'#9a6a35','#5c3a1a');g.fillRect(0,230,960,330);
 [40,892].forEach(x=>{R(x,0,28,560,'#a8201f');for(let y=20;y<560;y+=70)R(x,y,28,6,'#f0c040')});
 [110,190,700,780].forEach(x=>{R(x,40,64,150,'#f0c040');R(x+4,44,56,142,'#2a5d8f');C(x+32,100,16,'#f0c040');R(x+18,118,28,50,'#e8a020')});
 R(340,214,280,20,'#d4a017');R(370,196,220,20,'#f0c040');buddha(480,200,1.1);
 [250,710].forEach(x=>C(x,70,7+Math.sin(T*3+x),'#ffd36b'));
 R(298,262,64,10,'#5a3a1a');for(let i=0;i<5;i++){R(304+i*12,248,5,14,'#fff');if(i<lit)C(306.5+i*12,244+Math.sin(T*20+i),3.2,'#ffb000')}
 R(598,262,64,10,'#5a3a1a');for(let i=0;i<5;i++){R(604+i*12,236,2,26,i<lit?'#c33':'#8a5a3a');if(i<lit)for(let j=0;j<4;j++)C(605+i*12+Math.sin(T*2+j+i)*5,232-j*9-(T*8%9),2+j*.6,'rgba(220,220,220,.22)')}
 seatsDots();R(430,548,100,12,'#2b1608');TX('ประตู',480,558,10,'#fc8')},
sala(){R(0,0,960,560,'#2f7a35');R(120,200,720,300,'#a8743a');R(120,200,720,10,'#6b3a12');
 g.fillStyle='#8a1c1c';g.beginPath();g.moveTo(70,200);g.lineTo(200,50);g.lineTo(760,50);g.lineTo(890,200);g.fill();R(70,194,820,10,'#f0c040');
 for(let x=130;x<840;x+=230)R(x,200,18,300,'#6b3a12');R(380,205,200,36,'#5a2f10');R(95,425,75,10,'#5a3a1a');R(125,420,16,6,'#d9730a');
 for(let i=0;i<pb;i++){R(430+i*16,255,13,11,'#ff8a1f');R(429+i*16,253,15,3,'#c62828')}
 for(let i=0;i<12;i++){const[x,y]=SP(i);R(x-15,y-2,30,4,'#7a4a1a');R(x-14,y+2,3,14,'#5a3a1a');R(x+11,y+2,3,14,'#5a3a1a')}},
crem(){g.fillStyle=L(0,330,'#3b2a5a','#e8895a');g.fillRect(0,0,960,330);R(0,330,960,230,'#2f6a30');R(440,330,80,230,'#c9bda0');
 R(300,170,360,160,'#efe3c4');R(300,170,360,8,'#c9a227');
 [[150,70,'#a8201f'],[110,100,'#c9a227'],[70,135,'#a8201f']].forEach((r,i)=>{g.fillStyle=r[2];g.beginPath();g.moveTo(480-r[0]*1.6-i*10,170-i*30+30);g.lineTo(480,r[1]+20-i*5);g.lineTo(480+r[0]*1.6+i*10,170-i*30+30);g.fill()});
 R(473,30,14,80,'#f0c040');R(430,205,100,100,'#1a1a1a');const f=g.createRadialGradient(480,290,5,480,270,60);f.addColorStop(0,'rgba(255,200,60,.95)');f.addColorStop(1,'rgba(255,60,0,0)');g.fillStyle=f;g.fillRect(430,205,100,100);
 for(let i=0;i<8;i++)R(410,310+i*14,140,12,i%2?'#d8ccb0':'#c9bda0');
 for(let k=0;k<Math.min(flw,14);k++){C(436+k*6.5,300,4,'#ffd0e6');C(436+k*6.5,300,1.8,'#fff')}
 for(let j=0;j<5;j++)C(480+Math.sin(T+j)*12,32-((T*20+j*20)%100),6+j*2,'rgba(210,210,210,.25)');
 for(let x of[100,860]){R(x,300,10,60,'#5a3a1a');C(x+5,290,36,'#1f5a25')}},
loy(){g.fillStyle=L(0,300,'#06103a','#1b2a6b');g.fillRect(0,0,960,300);for(let i=0;i<60;i++)C(i*97%960,i*53%260,1+Math.sin(T*2+i)*.6,'#fff');C(820,70,32,'#fff7cf');C(808,62,32,'#06103a77');
 for(let j=0;j<8;j++){const y=260-((T*14+j*60)%300);C(60+j*115,y,9,'rgba(255,170,40,.85)');C(60+j*115,y,15,'rgba(255,170,40,.2)')}
 R(0,290,960,50,'#2b4a2b');g.fillStyle=L(335,560,'#0b2a55','#12447a');g.fillRect(0,335,960,225);
 for(let i=0;i<16;i++){g.strokeStyle='rgba(255,255,255,.12)';g.beginPath();g.ellipse((i*83+T*10)%960,350+i*13,40,5,0,0,7);g.stroke()}
 R(30,160,230,140,'#8a5a2b');R(20,130,250,34,'#c0392b');TX('ร้านกระทง',145,155,20,'#fff');
 for(let i=0;i<6;i++){g.fillStyle='#2e9b3e';g.beginPath();g.ellipse(60+i*35,215,14,6,0,0,7);g.fill();C(60+i*35,208,5,'#ff7eb6')}
 R(310,190,70,110,'#1c6fb0');R(325,215,40,8,'#000');R(325,235,40,24,'#8fe');TX('หยอด',345,252,12,'#014');TX('เหรียญ',345,180,12,'#fc8');
 for(const k of kr){const y=k.y+Math.sin(T*2+k.o)*3;g.fillStyle='#2e9b3e';g.beginPath();g.ellipse(k.x,y,15,6,0,0,7);g.fill();C(k.x,y-5,6,'#ff7eb6');C(k.x,y-10,3,'#ffb000');
  g.fillStyle='rgba(255,180,50,.2)';g.beginPath();g.arc(k.x,y-9,13,0,7);g.fill()}},
mor(){g.fillStyle=L(0,560,'#241346','#0f0820');g.fillRect(0,0,960,560);R(40,20,880,210,'#1a1030');R(40,150,880,80,'#4a3a7a');
 for(let i=0;i<6;i++){g.fillStyle='hsla('+((i*60+T*80)%360)+',90%,60%,.2)';g.beginPath();g.moveTo(150+i*130,20);g.lineTo(60+i*130+Math.sin(T+i)*50,230);g.lineTo(240+i*130+Math.sin(T+i)*50,230);g.fill()}
 for(const x of[50,830]){R(x,50,80,150,'#111');const z=Math.abs(Math.sin(T*8))*4;C(x+40,95,22+z,'#333');C(x+40,95,8,'#666');C(x+40,160,17+z,'#333');C(x+40,160,6,'#666')}
 TX('หมอลำซิ่ง 🎶',480,60,34,'#ffd36b');
 for(let k=0;k<6;k++){const tx=170+(k%3)*240,ty=300+Math.floor(k/3)*150;C(tx,ty,42,'#8a1c1c');C(tx,ty,32,'#b02a2a');
  C(tx-14,ty-8,6,'#f4a');C(tx+10,ty-10,6,'#fc4');C(tx+4,ty+12,7,'#8d5');R(tx-24,ty+2,6,16,'#2e7d32');R(tx+20,ty-4,6,16,'#e0a020')}
 for(let i=0;i<24;i++){const[x,y]=SP(i);C(x,y+5,11,'#caa24a')}
 R(905,235,55,325,'#333');for(let y=240;y<560;y+=40)R(930,y,4,20,'#ee8');
 const cy=(T*130%720)-90;R(915,cy,36,62,'#e53935');R(920,cy+8,26,14,'#8fe');R(918,cy+54,8,6,'#ffd');R(940,cy+54,8,6,'#ffd')},
market(){g.fillStyle=L(0,200,'#8fd0f5','#e9f6ff');g.fillRect(0,0,960,200);R(0,200,960,360,'#cdb083');
 for(let i=0;i<14;i++)R(i*70,330+(i%3)*60,50,4,'rgba(0,0,0,.06)');
 [[200,'#2e9b3e','ผักสด 🥬'],[480,'#e0b020','กระเทียมสด 🧄 กก.ละ 80'],[760,'#c0392b','พริกสด 🌶️']].forEach(([x,c,t])=>{
  for(let i=0;i<8;i++)R(x-100+i*25,140,25,28,i%2?c:'#fff');R(x-100,168,200,6,'rgba(0,0,0,.2)');R(x-96,170,6,90,'#5a3a1a');R(x+90,170,6,90,'#5a3a1a');
  R(x-90,238,180,26,'#7a4a1a');TX(t,x,128,17,'#222');
  for(let i=0;i<9;i++)C(x-70+i*17,232-(i%2)*5,8,c=='#e0b020'?'#f3ecd8':c)})},
alms(){g.fillStyle=L(0,300,'#ff9f6b','#ffe9b8');g.fillRect(0,0,960,300);C(760,150,55,'#fff1a8');R(0,300,960,260,'#4f8f3a');R(0,300,960,70,'#8a7a6a');
 for(let x=0;x<960;x+=80)R(x,330,40,4,'#b8a890');
 g.fillStyle='#8a1c1c';g.beginPath();g.moveTo(80,200);g.lineTo(160,130);g.lineTo(240,200);g.fill();R(95,200,130,100,'#f3e3b8');R(145,235,30,65,'#6b3a12');
 R(385,170,120,130,'#d9d2c2');R(380,160,130,14,'#7a7a8a');TX('สำนักงานที่ดิน',445,200,12,'#222');for(let i=0;i<3;i++)R(398+i*36,215,22,28,'#7ab');R(425,265,40,35,'#5a3a1a');TX('วัด',160,222,12,'#a33');R(640,215,90,85,'#e8c9a0');R(635,205,100,12,'#a33');TX('ร้านข้าวแกง',685,245,11,'#222');
 [330,560,880].forEach(x=>{R(x,200,14,100,'#5a3a1a');C(x+7,190,44,'#2f7a35')});
 for(let i=0;i<10;i++){const[x,y]=SP(i);R(x-18,y+8,36,5,'#e8d9a8')}},
songkran(){g.fillStyle=L(0,250,'#59b8f0','#d6f0ff');g.fillRect(0,0,960,250);R(0,250,960,310,'#e3d3a0');
 TX('สุขสันต์วันสงกรานต์ 💦',480,60,34,'#0a5a8a');R(380,255,200,16,'#b8860b');buddha(480,262,.7);
 g.fillStyle='#4aa3ff';g.beginPath();g.ellipse(150,455,70,24,0,0,7);g.fill();R(80,430,140,24,'#2d7fd8');
 for(let i=0;i<8;i++)C(60+i*120,100+Math.sin(T*2+i)*6,10,['#ff5a5a','#ffd23f','#5ad17a','#ff8ad8'][i%4])},
fortune(){R(0,0,960,230,'#6e1a1a');g.fillStyle=L(230,560,'#8a5a2b','#4a2a10');g.fillRect(0,230,960,330);
 [40,892].forEach(x=>{R(x,0,28,560,'#a8201f');for(let y=20;y<560;y+=70)R(x,y,28,6,'#f0c040')});
 buddha(480,215,.9);R(380,218,200,16,'#d4a017');
 for(let r=0;r<3;r++)for(let c=0;c<6;c++){R(110+c*34,60+r*38,30,34,'#5a2f10');R(113+c*34,63+r*38,24,10,'#c9a227');R(640+c*34,60+r*38,30,34,'#5a2f10');R(643+c*34,63+r*38,24,10,'#c9a227')}
 R(440,375,80,8,'#5a3a1a');for(let i=0;i<9;i++)R(450+i*7,350,3,28,'#e0a860')},
meditate(){g.fillStyle=L(0,560,'#06140f','#122f1c');g.fillRect(0,0,960,560);C(840,70,30,'#e8f0d0');
 for(let i=0;i<9;i++){R(i*120+30,60,16,200,'#2a1a0e');C(i*120+38,70,46,'#0d3a1f')}
 R(60,262,840,270,'#6b4a22');R(60,262,840,8,'#3a2410');buddha(480,290,.45);
 for(let i=0;i<30;i++){const[x,y]=SP(i);R(x-17,y-4,34,10,'rgba(255,200,120,.25)')}
 for(let i=0;i<16;i++)C(60+i*58+Math.sin(T+i)*20,150+Math.sin(T*1.3+i*2)*60+i%3*70,2.2,'rgba(220,255,120,'+(.5+Math.sin(T*3+i)*.4)+')')}};

/* ---------- เริ่มต้น / วนลูปวาด ---------- */
if(K=='sala')NP.push({name:'พระสงฆ์',x:480,y:240,pose:'floor',vis:true,ph:0,ds:0,shirt:'#e8820c',pants:'#d9730a',skin:'#c98e5a',hair:null});
if(K=='mor')NP.push({name:'นักร้อง',x:480,y:165,pose:'sing',vis:true,ph:0,ds:2,shirt:'#ff3da0',pants:'#222',skin:'#e0ac69',hair:'#111'});
if(K=='market')NP.push({name:'แม่ค้า',x:480,y:240,pose:'carry',vis:true,ph:0,ds:1,shirt:'#2e9b3e',pants:'#333',skin:'#e0ac69',hair:'#222'});
if(K=='alms')for(let i=0;i<5;i++)NP.push({name:'พระ',x:i*230-120,y:335,pose:'walk',vis:true,ph:i*2,ds:i,o:i*230,mon:true,shirt:'#e8820c',pants:'#d9730a',skin:'#c98e5a',hair:null});
function loop(ts){const dt=Math.min(.05,(ts-(loop.t||ts))/1000);loop.t=ts;T+=dt;upd(dt);g.clearRect(0,0,960,560);BG[K]();
 const all=[...Object.values(P),...NP].filter(p=>p.vis).sort((a,b)=>a.y-b.y);all.forEach(draw);all.forEach(tag);wp.forEach(w=>C(w.x,w.y,3,'rgba(120,200,255,.85)'));requestAnimationFrame(loop)}
function place(p,st){if(K=='crem')return;if(BPS.includes(K)){[p.x,p.y]=BP(p.name);return}if(K=='mor'&&st=='stage'){p.x=stx(p.seat);p.y=170;p.pose='dance';return}
 const[x,y]=SP(p.seat);p.x=x;p.y=y;p.pose=K=='temple'?'floor':K=='meditate'?'zen':K=='alms'?(p.item='food','stand'):'chair'}
const STT={browse:'🛒 เดินเลือกของ',play:'🎉 เล่นน้ำ',seated:'นั่งอยู่',stage:'🕺 บนเวที',wait:'⏳ รออยู่',away:'✅ เสร็จแล้ว'};
function poll(){fetch('/api/poll/'+K+'?since='+last).then(r=>r.json()).then(d=>{
 ap(d.theme);document.title=d.title;
 if(last<0){d.people.forEach(q=>{if(q.st=='away')return;const p=mk(q.name,q.seat);P[q.name]=p;place(p,q.st)});if(K=='sala')pb=0}
 else d.events.forEach(e=>{let p=P[e.name];if(e.type=='enter'||e.type=='buy'){p=mk(e.name,e.seat);P[e.name]=p}if(p)p.q.push(...PL[K][e.type](p,e))});
 last=d.last;const h=d.people.map(q=>'<div>'+q.name+'<small>'+(STT[q.st]||'')+'</small></div>').join('')||'<small>ยังไม่มีใคร</small>';
 if(h!=old){$('pl').innerHTML=h;old=h;ppl=d.people}}).catch(()=>{})}
let ppl=[];
if(A){S.cmds.forEach(c=>{const b=document.createElement('button');b.className='btn';b.textContent=c.l;b.onclick=()=>ask(c);$('ctl').appendChild(b)})}
function ask(c){$('mt').textContent=c.l;$('er').textContent='';let lst=[];
 if(c.ask=='text')$('mi').innerHTML='<input id="nm" maxlength="20" placeholder="ชื่อตัวละคร (แสดงเหนือหัว)">';
 else{lst=ppl.filter(q=>c.st.includes(q.st)).map(q=>q.name);
  $('mi').innerHTML=lst.length?'<select id="nm">'+(lst.length>1?'<option value="*">★ ทุกคนที่ทำได้ ('+lst.length+')</option>':'')+lst.map(n=>'<option>'+n+'</option>').join('')+'</select>':'<i>ไม่มีตัวละครที่ทำคำสั่งนี้ได้ตอนนี้</i>'}
 $('ok').onclick=async()=>{const e=$('nm');if(!e||!e.value)return;const ns=e.value=='*'?lst:[e.value];let bad='';
  for(const n of ns){const d=await(await fetch('/api/cmd',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({scene:K,type:c.t,name:n})})).json();if(!d.ok)bad=d.msg;if(ns.length>1)await new Promise(r=>setTimeout(r,700))}
  if(bad)$('er').textContent=bad;else{$('m').classList.remove('on');poll()}};
 $('m').classList.add('on');setTimeout(()=>$('nm')&&$('nm').focus(),50)}
poll();setInterval(poll,400);requestAnimationFrame(loop);
"""

# ---------------------------------------------------------------- เกมรวม (สวนสาธารณะ ผู้เล่นหลายคนเรียลไทม์)
GAME = {}
@app.post('/api/game/sync')
def gsync():
    d = request.get_json(force=True, silent=True) or {}
    now, i = time.time(), str(d.get('id', ''))[:20]
    with LOCK:
        if d.get('bye'):
            GAME.pop(i, None)
        elif i and d.get('name'):
            try:
                GAME[i] = {'name': str(d['name'])[:16], 'x': max(0, min(2600, float(d.get('x', 0)))), 'y': float(d.get('y', 480)),
                           'em': str(d.get('em', ''))[:4], 'say': str(d.get('say', ''))[:30], 'sn': int(d.get('sn', 0)),
                           'seat': int(d.get('seat', -1)), 't': now}
            except (ValueError, TypeError):
                pass
        for k in [k for k, v in GAME.items() if now - v['t'] > 6]:
            del GAME[k]
        since = d.get('since') if isinstance(d.get('since'), dict) else {}
        sc = {}
        for k, D in DB['sc'].items():
            try:
                sv = int(since.get(k, -1))
            except (ValueError, TypeError):
                sv = -1
            sc[k] = {'last': D['n'], 'people': [{'name': n, **p} for n, p in D['people'].items()],
                     'events': [e for e in D['ev'] if e['id'] > sv] if sv >= 0 else []}
        return jsonify(players=[{'id': k, **v} for k, v in GAME.items()], mv=int(now // 1800) % 15, pos=int(now % 1800),
                       sc=sc, title=DB['title'], theme=DB['theme'])

@app.get('/game')
def game_page():
    html = head() + """
<div class="wrap"><div class="stage"><div class="top"><a class="btn" href="/home">⬅</a><h3>🎮 สวนสาธารณะ เล่นร่วมกันแบบเรียลไทม์</h3></div>
<canvas id="cv" width="960" height="560"></canvas><div class="ctl" id="ctl"></div></div>
<div class="side"><h4>👥 ผู้เล่นออนไลน์</h4><span id="pl"></span></div></div>
<div class="modal on" id="m"><div class="box"><b>ตั้งชื่อตัวละครของคุณ</b><input id="nm" maxlength="14" placeholder="ชื่อที่จะแสดงเหนือหัว">
<button class="btn" id="ok">เข้าสวนสาธารณะ</button></div></div>
<div class="modal" id="cp"><div class="box" style="max-width:440px"><b>🎛️ แผงควบคุมเมือง</b><select id="cz"></select><div class="ctl" id="cc"></div>
<div id="ci" style="display:flex;gap:8px;flex-direction:column"></div><span id="cer" style="color:#f88"></span><button class="btn" onclick="cp.classList.remove('on')">ปิด</button></div></div><script>""" + THEME_JS + 'const SCENES=' + json.dumps(SCENES) + ';' + FACTORY + GAME_JS + "</script></body></html>"
    return html.replace('__THEME__', DB['theme']).replace('__CTRL__', 'true' if is_ctl() else 'false')

GAME_A = r"""
const K='game',$=id=>document.getElementById(id),cv=$('cv'),g=cv.getContext('2d');let T=0;
const H=s=>[...s].reduce((a,c)=>(a*31+c.charCodeAt(0))>>>0,7);
const R=(x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(x,y,w,h)},C=(x,y,r,c)=>{g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,7);g.fill()};
const L=(y0,y1,a,b)=>{const q=g.createLinearGradient(0,y0,0,y1);q.addColorStop(0,a);q.addColorStop(1,b);return q};
const TX=(t,x,y,sz,c)=>{g.fillStyle=c||'#fff';g.font='bold '+sz+'px Sarabun,Tahoma';g.textAlign='center';g.fillText(t,x,y)};
//COMMON//
const CTRL=__CTRL__,W=12200,PW=2600,ID=Math.random().toString(36).slice(2,10),SK=['#f5cfa0','#e0ac69','#c68642','#8d5524'],HR=['#1a1a1a','#3b2314','#5a3a1a','#111'];
const MOV=[['รักข้ามฟ้า','ดราม่ารักข้ามชนชั้น'],['บ้านหลังสุดท้าย','ปริศนาและครอบครัว'],['ดอกไม้ริมทาง','ชีวิตสาวชนบท'],['เงาจันทร์ในเรือนไทย','ย้อนยุคสุดซึ้ง'],['ลูกสาวนายอำเภอ','รักวุ่น ๆ ในหมู่บ้าน'],
 ['คืนวันฝนพรำ','ความลับใต้สายฝน'],['สายลมที่ปลายนา','กลับบ้านเกิด'],['ตลาดน้ำหัวใจ','โรแมนติกคอมเมดี้'],['เพลงรักลูกทุ่ง','นักร้องสาวไต่ฝัน'],['ครูสาวแห่งบ้านนา','ครูผู้เสียสละ'],
 ['พี่น้องสองแผ่นดิน','ศึกชิงมรดก'],['เมียหลวงเมียน้อย','ดราม่าสุดแซ่บ'],['ชายแดนหัวใจ','ทหารกล้ากับความรัก'],['ข้าวต้มมัดสายใย','ครอบครัวอบอุ่น'],['ตำนานรักริมโขง','รักตำนานพญานาค']];
const LINES=['พี่ไม่เคยลืมสัญญาวันนั้นเลยนะ','ฉันไม่ได้รักเธอ... แต่ก็ขาดเธอไม่ได้','แม่คะ หนูขอโทษที่ทำให้แม่เสียใจ','ไปเสียเถอะ อย่ากลับมาอีก!','ฝนตกแบบนี้ ไม่ต้องกลับก็ได้นะ','เรื่องในอดีตมันผ่านไปแล้วนะคะ',
 'คุณรู้ความจริงทั้งหมดแล้วใช่ไหม','เราจะผ่านมันไปด้วยกันนะ','ขอบคุณที่รอฉันมาตลอด','บ้านหลังนี้มีความลับที่ฉันไม่เคยบอกใคร','ถ้าชาติหน้ามีจริง ขอให้เราได้เจอกันอีก','พรุ่งนี้... ฉันจะแต่งงานแล้ว'];
const SEATS=[],SHOPS=[{x:640,e:'🧋',n:'ร้านชานม',c:'#2aa198'},{x:930,e:'🍿',n:'ป๊อปคอร์น',c:'#cc4444'},{x:1220,e:'🍦',n:'ไอศกรีม',c:'#e07ab0'}];
[300,520,780,1060,1380].forEach(x=>SEATS.push({x,y:490}));
for(let r=0;r<2;r++)for(let i=0;i<7;i++)SEATS.push({x:1690+i*72,y:472+r*34});
const lane=n=>470+H(n)%3*12,
 mkp=n=>{const h=H(n);return{name:n,x:200,y:lane(n),tx:200,pose:'stand',ph:0,vis:true,ds:h%5,seat:-1,em:'',sn:0,v:0,
 shirt:'hsl('+h%360+',60%,48%)',pants:'hsl('+(h>>3)%360+',30%,26%)',skin:SK[h%4],hair:HR[(h>>2)%4]}};
let me=null,others={},keys={l:0,r:0},camX=0,mv=0,mpos=0,mt=performance.now(),sn=0,old='';
const ZK=['temple','sala','crem','loy','mor','market','alms','songkran','fortune','meditate'],SCN={},PPL={},SINCE={},
 ZL={temple:515,sala:520,crem:500,loy:312,mor:535,market:470,alms:420,songkran:480,fortune:480,meditate:540};let busy=false;
ZK.forEach((k,i)=>{SCN[k]=makeScene(k);SCN[k].ox=PW+i*960});
const laneAt=(x,n)=>x<PW?lane(n):ZL[ZK[Math.min(9,Math.floor((x-PW)/960))]]+H(n)%3*7,
 esc=t=>String(t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const vend=SHOPS.map(s=>({...mkp('พ่อค้า'),x:s.x,y:462,pose:'carry',ds:1}));
function sm(p,dt){const t=pose(p),A=p.A||(p.A={...t}),r=Math.min(1,dt*(p.pose=='walk'?16:9));for(const k in t)A[k]+=(t[k]-A[k])*r}
const free=i=>!Object.values(others).some(o=>o.seat==i),
 nearSeat=()=>{let b=-1,d=60;SEATS.forEach((s,i)=>{const e=Math.abs(s.x-me.x);if(e<d&&free(i)){d=e;b=i}});return b},
 nearShop=()=>SHOPS.find(s=>Math.abs(s.x-me.x)<80),
 talk=t=>{me.say=t;me.su=T+3;sn++};
function stand(){me.seat=-1;me.y=lane(me.name)}
function step(dt){ZK.forEach(k=>SCN[k].upd(dt));
 if(me){const want=keys.r-keys.l;if(me.seat>=0&&want)stand();
  if(me.seat<0){me.v+=(want*165-me.v)*Math.min(1,dt*9);me.x=Math.max(30,Math.min(W-30,me.x+me.v*dt));me.y+=(laneAt(me.x,me.name)-me.y)*Math.min(1,dt*6);
   const m=Math.abs(me.v)>8;me.pose=m?'walk':(me.em?'carry':'stand');me.ph+=dt*Math.abs(me.v)*.1}else me.pose='chair';
  sm(me,dt)}
 for(const k in others){const o=others[k],dx=o.tx-o.x;o.x+=dx*Math.min(1,dt*9);o.y+=((o.ty===undefined?o.y:o.ty)-o.y)*Math.min(1,dt*9);const m=Math.abs(dx)>1.5&&o.seat<0;
  o.pose=o.seat>=0?'chair':m?'walk':(o.em?'carry':'stand');if(m)o.ph+=dt*Math.abs(dx)*.9;sm(o,dt)}
 vend.forEach(v=>sm(v,dt))}
function movie(){const x=1730,y=90,w=400,h=210,mp=mpos+(performance.now()-mt)/1000,M=MOV[mv],hue=(mv*24)%360,k=Math.floor(mp/70)%3;
 R(1716,76,428,238,'#222');R(1890,314,20,150,'#333');R(1700,200,16,60,'#111');R(2144,200,16,60,'#111');
 g.save();g.beginPath();g.rect(x,y,w,h);g.clip();
 g.fillStyle=L(y,y+h,'hsl('+hue+',50%,25%)','hsl('+((hue+40)%360)+',60%,45%)');g.fillRect(x,y,w,h);
 if(k==0)for(let i=0;i<40;i++){g.strokeStyle='rgba(200,220,255,.5)';g.beginPath();const rx=x+(i*53+T*60)%w,ry=y+(i*37+T*400)%h;g.moveTo(rx,ry);g.lineTo(rx-4,ry+14);g.stroke()}
 if(k==1)C(x+330,y+50,26,'#fff7cf');
 if(k==2)for(let i=0;i<6;i++)TX('❤',x+40+i*70,y+60+Math.sin(T*2+i)*10,22,'#ff6b8a');
 R(x,y+h-70,w,70,'rgba(0,0,0,.3)');
 [[x+120,0],[x+270,1]].forEach(([ax,j])=>{const b=Math.sin(T*2+j*2)*3;C(ax,y+85+b,16,'#e0ac69');R(ax-14,y+101+b,28,52,j?'#c0392b':'#2a6fb0');R(ax-12,y+150+b,10,26,'#222');R(ax+2,y+150+b,10,26,'#222')});
 R(x,y+h-34,w,34,'rgba(0,0,0,.65)');TX(LINES[(Math.floor(mp/6)+mv*3)%LINES.length],x+w/2,y+h-11,16,'#fff');
 if(mp%1800<25){R(x,y,w,h,'rgba(0,0,0,.72)');TX('🎬 '+M[0],x+w/2,y+95,28,'#ffd36b');TX(M[1],x+w/2,y+135,16,'#fff')}
 g.restore();TX('🎬 โรงหนังกลางแปลง',1930,62,18,'#ffd36b')}
function world(){g.fillStyle=L(0,440,'#0a1030','#2b2f70');g.fillRect(0,0,960,440);
 for(let i=0;i<70;i++)C((i*137+960*9-camX*.1)%960,(i*61)%300,1+Math.sin(T*2+i)*.5,'#fff');C(830-camX*.05,70,28,'#fff7cf');
 for(let i=0;i<22;i++){const x=i*180-camX*.4;R(x,300,14,140,'#0a1a14');C(x+7,290,54,'#0f2a1e')}
 g.fillStyle=L(430,560,'#1f5a2a','#123a1a');g.fillRect(0,430,960,130);R(0,448,960,84,'#8a7a62');
 for(let i=0;i<30;i++)R(((i*70-camX)%960+960)%960,448+(i%3)*28,40,2,'rgba(0,0,0,.12)');
 g.save();g.translate(-camX,0);
 for(let x=150;x<PW;x+=300){R(x,330,6,128,'#222');const q=g.createRadialGradient(x+3,326,2,x+3,326,70);q.addColorStop(0,'rgba(255,230,150,.55)');q.addColorStop(1,'rgba(255,230,150,0)');g.fillStyle=q;g.fillRect(x-70,256,146,140);C(x+3,326,7,'#ffe9a0')}
 [60,420,1500,1660,2300,2500].forEach(x=>{R(x,350,18,110,'#4a2f14');C(x+9,335,60,'#1d6b2e');C(x-20,360,36,'#175a26');C(x+38,362,36,'#175a26')});
 SEATS.forEach((s,i)=>{if(i<5){R(s.x-32,s.y-12,64,6,'#8a5a2b');R(s.x-32,s.y-34,64,5,'#8a5a2b');R(s.x-30,s.y-12,5,18,'#5a3a1a');R(s.x+25,s.y-12,5,18,'#5a3a1a')}else{R(s.x-15,s.y-8,30,6,'#a33');R(s.x-15,s.y-24,30,5,'#a33')}});
 SHOPS.forEach(s=>{for(let i=0;i<8;i++)R(s.x-64+i*16,370,16,22,i%2?s.c:'#fff');R(s.x-60,392,120,70,'#5a3a1a');R(s.x-70,438,140,8,'#3a2410');TX(s.e,s.x,424,30);TX(s.n,s.x,364,14,'#fff')});
 movie();g.restore()}
function hud(){const mp=mpos+(performance.now()-mt)/1000,left=1800-(Math.floor(mp)%1800),M=MOV[mv];g.fillStyle='rgba(0,0,0,.55)';g.beginPath();g.roundRect(10,10,470,30,10);g.fill();
 g.textAlign='left';g.fillStyle='#ffd36b';g.font='bold 14px Sarabun,Tahoma';g.fillText('🎬 ฉายอยู่: '+M[0]+'  เหลือ '+Math.floor(left/60)+':'+String(left%60).padStart(2,'0')+'  | เดินไปทางขวาเพื่อดูหนัง ➜',20,30)}
function loop(ts){const dt=Math.min(.05,(ts-(loop.t||ts))/1000);loop.t=ts;T+=dt;step(dt);
 if(me){camX+=(Math.max(0,Math.min(W-960,me.x-480))-camX)*Math.min(1,dt*6);const sh=nearShop();$('bs').textContent=me.seat>=0?'🧍 ลุก':'🪑 นั่ง';$('bb').textContent=sh?'ซื้อ '+sh.e:'🛒 ซื้อของ'}
 g.clearRect(0,0,960,560);if(camX<PW)world();g.save();g.translate(-camX,0);
 const emo=p=>{if(p.em&&p.hand)TX(p.em,p.hand[0],p.hand[1]-6,18)};
 ZK.forEach(k=>{const z=SCN[k],ox=z.ox;if(ox>camX+960||ox+960<camX)return;g.save();g.translate(ox,0);g.save();g.beginPath();g.rect(0,0,960,560);g.clip();z.bg();g.restore();
  const gp=[...Object.values(others),...(me?[me]:[])].filter(p=>p.x>=ox&&p.x<ox+960);gp.forEach(p=>p.x-=ox);
  const al=[...Object.values(z.P),...z.NP,...gp].sort((a,b)=>a.y-b.y);al.forEach(draw);al.forEach(tag);al.forEach(emo);z.fx();gp.forEach(p=>p.x+=ox);
  const S=SCENES[k];g.fillStyle='rgba(0,0,0,.5)';g.beginPath();g.roundRect(330,44,300,30,12);g.fill();TX(S.e+' '+S.n,480,66,18,'#ffd36b');g.restore()});
 const all=[...Object.values(others),...vend,...(me?[me]:[])].filter(p=>p.x<PW).sort((a,b)=>a.y-b.y);
 all.forEach(draw);all.forEach(tag);all.forEach(emo);g.restore();hud();requestAnimationFrame(loop)}
function send(){if(busy)return;busy=true;fetch('/api/game/sync',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({since:SINCE,...(me?{id:ID,name:me.name,x:me.x,y:me.y,em:me.em,say:me.say||'',sn,seat:me.seat}:{id:ID})})})
 .then(r=>r.json()).then(d=>{mv=d.mv;mpos=d.pos;mt=performance.now();const seen={};ap(d.theme);document.title=d.title;
  for(const k of ZK){const q=d.sc[k],z=SCN[k];if(!q)continue;PPL[k]=q.people;if(SINCE[k]===undefined)z.load(q.people);else q.events.filter(e=>e.id>SINCE[k]).forEach(e=>z.handle(e));SINCE[k]=q.last}
  d.players.forEach(q=>{if(q.id==ID)return;seen[q.id]=1;let o=others[q.id];if(!o){o=others[q.id]=mkp(q.name);o.x=q.x;o.y=q.y;o.sn=q.sn}
   o.tx=q.x;o.ty=q.y;o.seat=q.seat;o.em=q.em;if(q.sn!=o.sn){o.sn=q.sn;o.say=q.say;o.su=T+3}});
  for(const k in others)if(!seen[k])delete others[k];
  const h=d.players.map(q=>'<div>'+(q.id==ID?'⭐ ':'')+q.name+'<small>'+(q.seat>=0?'🪑 นั่งอยู่':'🚶 เดินอยู่')+'</small></div>').join('')||'<small>ยังไม่มีใคร</small>';
  if(h!=old){$('pl').innerHTML=h;old=h}}).catch(()=>{}).finally(()=>{busy=false})}
$('ctl').innerHTML='<button class="btn" id="bl" style="font-size:28px;padding:8px 34px;touch-action:none">◀</button><button class="btn" id="br" style="font-size:28px;padding:8px 34px;touch-action:none">▶</button>'
 +'<button class="btn" id="bs">🪑 นั่ง</button><button class="btn" id="bb">🛒 ซื้อของ</button><button class="btn" data-e="👋">👋</button><button class="btn" data-e="❤️">❤️</button><button class="btn" data-e="😂">😂</button>';
const TPS=[['🌳 สวนสาธารณะ',200],['🎬 โรงหนังกลางแปลง',1750],...ZK.map((k,i)=>[SCENES[k].e+' '+SCENES[k].n,PW+i*960+120])];
$('ctl').insertAdjacentHTML('beforeend','<select id="tp" style="width:auto"><option value="">🗺️ ไปที่...</option>'+TPS.map(t=>'<option value="'+t[1]+'">'+t[0]+'</option>').join('')+'</select>'+(CTRL?'<button class="btn" id="bc">🎛️ ควบคุมเมือง</button>':''));
$('tp').onchange=()=>{if(me&&$('tp').value){stand();me.x=+$('tp').value;me.v=0}$('tp').value='';$('tp').blur()};
$('cz').innerHTML=ZK.map(k=>'<option value="'+k+'">'+SCENES[k].e+' '+SCENES[k].n+'</option>').join('');
function cpCmds(){const k=$('cz').value;$('cc').innerHTML='';$('ci').innerHTML='';SCENES[k].cmds.forEach(c=>{const b=document.createElement('button');b.className='btn';b.textContent=c.l;b.onclick=()=>cpAsk(k,c);$('cc').appendChild(b)})}
function cpAsk(k,c){$('cer').textContent='';let lst=[];
 if(c.ask=='text')$('ci').innerHTML='<input id="cn" maxlength="20" placeholder="ชื่อตัวละคร (แสดงเหนือหัว)">';
 else{lst=(PPL[k]||[]).filter(q=>c.st.includes(q.st)).map(q=>q.name);
  $('ci').innerHTML=lst.length?'<select id="cn">'+(lst.length>1?'<option value="*">★ ทุกคนที่ทำได้ ('+lst.length+')</option>':'')+lst.map(n=>'<option>'+esc(n)+'</option>').join('')+'</select>':'<i>ไม่มีตัวละครที่ทำคำสั่งนี้ได้ตอนนี้</i>'}
 const ok=document.createElement('button');ok.className='btn';ok.textContent='ตกลง';
 ok.onclick=async()=>{const e=$('cn');if(!e||!e.value)return;const ns=e.value=='*'?lst:[e.value];let bad='';
  for(const n of ns){const d=await(await fetch('/api/cmd',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({scene:k,type:c.t,name:n})})).json();if(!d.ok)bad=d.msg;if(ns.length>1)await new Promise(r=>setTimeout(r,700))}
  $('cer').textContent=bad;if(!bad&&c.ask=='text')$('cn').value=''};
 $('ci').appendChild(ok);if($('cn').focus)$('cn').focus()}
function cpOpen(){const z=me?Math.max(0,Math.min(9,Math.floor((me.x-PW)/960))):0;if(me&&me.x>=PW)$('cz').value=ZK[z];$('cp').classList.add('on');cpCmds()}
$('cz').onchange=cpCmds;if(CTRL)$('bc').onclick=cpOpen;
[['bl','l'],['br','r']].forEach(([id,k])=>{const b=$(id);b.onpointerdown=e=>{keys[k]=1;e.preventDefault()};b.onpointerup=b.onpointerleave=b.onpointercancel=()=>keys[k]=0});
$('bs').onclick=()=>{if(!me)return;if(me.seat>=0){stand();return}const i=nearSeat();if(i>=0){me.seat=i;me.x=SEATS[i].x;me.y=SEATS[i].y;me.v=0}else talk('ไม่มีที่นั่งใกล้ ๆ 🤔')};
$('bb').onclick=()=>{if(!me)return;const s=nearShop();if(s){me.em=s.e;talk('ขอ'+s.n+'หน่อยค่ะ '+s.e)}else talk('เดินไปที่ร้านค้าก่อนนะ 🛒')};
document.querySelectorAll('[data-e]').forEach(b=>b.onclick=()=>me&&talk(b.dataset.e));
onkeydown=e=>{if(e.key=='ArrowLeft'||e.key=='a')keys.l=1;if(e.key=='ArrowRight'||e.key=='d')keys.r=1};
onkeyup=e=>{if(e.key=='ArrowLeft'||e.key=='a')keys.l=0;if(e.key=='ArrowRight'||e.key=='d')keys.r=0};
onbeforeunload=()=>navigator.sendBeacon('/api/game/sync',new Blob([JSON.stringify({id:ID,bye:1})],{type:'application/json'}));
function join(){const n=$('nm').value.trim()||('ผู้เล่น'+(Math.random()*99|0));me=mkp(n);me.x=200+Math.random()*300;$('m').classList.remove('on')}
$('ok').onclick=join;$('nm').onkeydown=e=>{if(e.key=='Enter')join()};
send();setInterval(send,100);requestAnimationFrame(loop);
"""
_com = SCENE_JS[SCENE_JS.index("const rad="):SCENE_JS.index("/* ---------- สร้างตัวละคร")].replace("Math.min(956-bw/2,x)", "Math.min(1e9,x)")
GAME_JS = GAME_A.replace('//COMMON//', _com)
def _cut(a, b):
    return SCENE_JS[SCENE_JS.index(a):SCENE_JS.index(b)]
FACTORY = ("function makeScene(K){let lit=0,flw=0,pb=0,kr=[],recent=[],wp=[];const P={},NP=[];"
           + _cut("function SP(i){", "/* ---------- ท่าทางตัวละคร") + _cut("const SK=['#f5cfa0'", "function loop(ts){")
           + _cut("function place(p,st){", "const STT") +
           """return{P,NP,upd,bg:BG[K],load(a){a.forEach(q=>{if(q.st=='away')return;const p=mk(q.name,q.seat);P[q.name]=p;place(p,q.st)})},
handle(e){let p=P[e.name];if(e.type=='enter'||e.type=='buy'){p=mk(e.name,e.seat);P[e.name]=p}if(p)p.q.push(...PL[K][e.type](p,e))},
fx(){wp.forEach(w=>C(w.x,w.y,3,'rgba(120,200,255,.85)'))}}}""")
MGR_JS = r"""
function mgrOpen(){let m=document.getElementById('mg');if(!m){m=document.createElement('div');m.id='mg';m.className='modal';
 m.innerHTML='<div class="box"><b>👔 จัดการผู้จัดการ</b><div id="ml"></div><input id="mn" maxlength="20" placeholder="ชื่อผู้จัดการ"><input id="mp" placeholder="รหัสผ่าน (อย่างน้อย 4 ตัว)"><button class="btn" id="ma">➕ เพิ่มผู้จัดการ</button><span id="mr" style="color:#f88"></span><button class="btn" id="mc">ปิด</button></div>';
 document.body.appendChild(m);document.getElementById('mc').onclick=()=>m.classList.remove('on');
 document.getElementById('ma').onclick=()=>fetch('/api/mgr/add',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:mn.value,pw:mp.value})}).then(r=>r.json()).then(d=>{mr.textContent=d.ok?'':d.msg;if(d.ok){mn.value=mp.value='';mgrList()}})}
 m.classList.add('on');mgrList()}
function mgrList(){fetch('/api/mgr/list').then(r=>r.json()).then(d=>{const l=document.getElementById('ml');l.textContent='';
 (d.names||[]).forEach(n=>{const r=document.createElement('div');r.textContent=n+' ';const b=document.createElement('button');b.textContent='ลบ';
  b.onclick=()=>fetch('/api/mgr/del',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:n})}).then(mgrList);r.appendChild(b);l.appendChild(r)});
 if(!d.names||!d.names.length)l.textContent='ยังไม่มีผู้จัดการ'})}
"""

# ================================================================ เมืองจำลองแนว GTA (เฟส 1)
import random, re, datetime
BKK = datetime.timezone(datetime.timedelta(hours=7))
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'citydata.json')
PRICES = {'gold': 56000, 'pole': 5000, 'goldheist': 100000, 'bike': 50000, 'car': 300000, 'repair': 20, 'call': 10, 'garlic': 80}
GOLD = {'bar': [1, 2, 5], 'kim': [10, 100], 'neck': [1, 5]}
USERS, PLAYERS, DIRTY = {}, {}, [False]
NAME_RE = re.compile(r'^[\w\u0E00-\u0E7F]{2,14}$')

def now_bkk():
    return datetime.datetime.now(BKK).strftime('%d/%m/%Y %H:%M:%S')

def snapshot():
    return {'users': USERS, 'prices': PRICES, 'admin_pass': ADMIN_PASS, 'mgrs': MGRS}

def load_city():
    global ADMIN_PASS
    try:
        d = json.load(open(DATA_FILE, encoding='utf-8'))
        USERS.update(d.get('users', {}))
        PRICES.update(d.get('prices', {}))
        ADMIN_PASS = d.get('admin_pass', ADMIN_PASS)
    except Exception:
        pass

def saver():                      # บันทึกข้อมูลลงไฟล์ทุก 2 วินาทีเมื่อมีการเปลี่ยนแปลง (เขียนไฟล์ชั่วคราวก่อนแล้วค่อยสลับ ป้องกันไฟล์เสีย)
    while True:
        time.sleep(2)
        if DIRTY[0]:
            DIRTY[0] = False
            try:
                with LOCK:
                    txt = json.dumps(snapshot(), ensure_ascii=False)
                with open(DATA_FILE + '.tmp', 'w', encoding='utf-8') as f:
                    f.write(txt)
                os.replace(DATA_FILE + '.tmp', DATA_FILE)
            except Exception:
                DIRTY[0] = True

def new_user(pw, money):
    used = {u['acct'] for u in USERS.values()}
    while True:
        a = ''.join(random.choices('0123456789', k=10))
        if a not in used:
            break
    return {'pw': pw, 'money': money, 'acct': a, 'created': now_bkk(), 'inv': {}, 'worn': '', 'notes': []}

def ensure_admin():
    if 'admin' not in USERS:
        USERS['admin'] = new_user('', 10 ** 12)
        USERS['admin']['acct'] = '0000000000'

def prof(n):
    u = USERS[n]
    return {'name': n, 'money': u['money'], 'inf': n == 'admin', 'inv': u['inv'], 'worn': u['worn'], 'acct': u['acct'], 'created': u['created']}

def find(q):
    q = str(q).strip()
    if q in USERS:
        return q
    for n, u in USERS.items():
        if u['acct'] == q:
            return n
    return None

def cu():
    n = session.get('cu')
    if not n and session.get('adm'):      # แอดมินที่ล็อกอินหลังบ้านแล้ว เข้าเมืองได้ทันที
        with LOCK:
            ensure_admin()
        session['cu'] = n = 'admin'
    return n if n in USERS else None

@app.post('/api/c/register')
def c_register():
    d = request.get_json(force=True, silent=True) or {}
    n, p = str(d.get('name', '')).strip(), str(d.get('pw', ''))
    if not NAME_RE.match(n) or len(p) < 4:
        return jsonify(ok=False, msg='ชื่อ 2-14 ตัว (ไทย/อังกฤษ/ตัวเลข ไม่มีเว้นวรรค) และรหัสผ่านอย่างน้อย 4 ตัว')
    with LOCK:
        if n.casefold() in {x.casefold() for x in USERS} or n.casefold() in ('admin', 'แอดมิน'):
            return jsonify(ok=False, msg='ชื่อนี้ถูกใช้แล้ว (ชื่อบนหัวห้ามซ้ำกัน)')
        USERS[n] = new_user(generate_password_hash(p), 1000)
        DIRTY[0] = True
    session['cu'] = n
    return jsonify(ok=True, me=prof(n), book=True)

@app.post('/api/c/login')
def c_login():
    d = request.get_json(force=True, silent=True) or {}
    n, p = str(d.get('name', '')).strip(), str(d.get('pw', ''))
    with LOCK:
        if n == 'admin':
            if p != ADMIN_PASS:
                return jsonify(ok=False, msg='ชื่อหรือรหัสผ่านไม่ถูกต้อง')
            ensure_admin()
        else:
            u = USERS.get(n)
            if not u or not check_password_hash(u['pw'], p):
                return jsonify(ok=False, msg='ชื่อหรือรหัสผ่านไม่ถูกต้อง')
    session['cu'] = n
    return jsonify(ok=True, me=prof(n))

@app.get('/api/c/me')
def c_me():
    n = cu()
    return jsonify(ok=True, me=prof(n), prices=PRICES) if n else jsonify(ok=False)

@app.get('/api/c/logout')
def c_logout():
    PLAYERS.pop(session.pop('cu', None), None)
    return redirect('/city')

@app.post('/api/c/sync')
def c_sync():
    n = cu()
    if not n:
        return jsonify(ok=False), 401
    d = request.get_json(force=True, silent=True) or {}
    now, u = time.time(), USERS[n]
    try:
        x, y, z = max(0, min(3200, float(d.get('x', 0)))), max(0, min(2400, float(d.get('y', 0)))), max(0, min(200, float(d.get('z', 0))))
        sn = int(d.get('sn', 0))
    except (TypeError, ValueError):
        x, y, z, sn = 1600, 1290, 0, 0
    hold = d.get('hold') if isinstance(d.get('hold'), str) and u['inv'].get(d.get('hold'), 0) > 0 and not d['hold'].startswith('neck') else ''
    PLAYERS[n] = {'x': x, 'y': y, 'z': z, 'hold': hold, 'worn': u['worn'], 'say': str(d.get('say', ''))[:40], 'sn': sn, 't': now}
    out = []
    for k, p in list(PLAYERS.items()):          # ส่งเฉพาะผู้เล่นที่อยู่ใกล้ (ลดภาระเมื่อคนเยอะ)
        if k == n:
            continue
        if now - p['t'] > 8:
            PLAYERS.pop(k, None)
        elif abs(p['x'] - x) < 1300 and abs(p['y'] - y) < 900:
            out.append({'name': k, **{kk: p[kk] for kk in ('x', 'y', 'z', 'hold', 'worn', 'say', 'sn')}})
    notes, u['notes'] = u.get('notes', []), []
    if notes:
        DIRTY[0] = True
    return jsonify(ok=True, players=out, me=prof(n), notes=notes, online=len(PLAYERS), prices=PRICES)

@app.post('/api/c/act')
def c_act():
    global ADMIN_PASS
    n = cu()
    if not n:
        return jsonify(ok=False, msg='กรุณาเข้าสู่ระบบ'), 401
    d = request.get_json(force=True, silent=True) or {}
    t, admin = d.get('t'), n == 'admin'
    bad = lambda m: jsonify(ok=False, msg=m)
    with LOCK:
        u = USERS[n]
        if t in ('transfer', 'mint'):
            if t == 'mint' and not admin:
                return bad('เฉพาะแอดมินเท่านั้น')
            to = find(d.get('to', ''))
            try:
                amt = int(d.get('amount', 0))
            except (TypeError, ValueError):
                amt = 0
            if not to:
                return bad('ไม่พบชื่อหรือเลขบัญชีนี้')
            if amt <= 0 or amt > 10 ** 12:
                return bad('จำนวนเงินไม่ถูกต้อง')
            if t == 'transfer':
                if to == n:
                    return bad('โอนให้ตัวเองไม่ได้')
                if not admin:
                    if u['money'] < amt:
                        return bad('เงินในบัญชีไม่พอ')
                    u['money'] -= amt
            if to != 'admin':
                USERS[to]['money'] += amt
            USERS[to].setdefault('notes', []).append({'m': '💰 ได้รับเงิน {:,} ฿ จาก {}'.format(amt, 'แอดมิน' if t == 'mint' else n)})
        elif t in ('buy', 'sell'):
            kind, size = d.get('kind'), d.get('size')
            if kind not in GOLD or size not in GOLD[kind]:
                return bad('ไม่มีสินค้านี้')
            key, price = '%s%d' % (kind, size), PRICES['gold'] * size
            if t == 'buy':
                if not admin:
                    if u['money'] < price:
                        return bad('เงินไม่พอ')
                    u['money'] -= price
                u['inv'][key] = u['inv'].get(key, 0) + 1
                if kind == 'neck':
                    u['worn'] = key           # สร้อยคอซื้อแล้วสวมทันที
            else:
                if u['inv'].get(key, 0) < 1:
                    return bad('ไม่มีของชิ้นนี้ในกระเป๋า')
                u['inv'][key] -= 1
                if u['inv'][key] == 0:
                    del u['inv'][key]
                    if u['worn'] == key:
                        u['worn'] = ''
                if not admin:
                    u['money'] += price
        elif t == 'prices' and admin:
            for k, v in (d.get('p') or {}).items():
                try:
                    if k in PRICES and int(v) >= 0:
                        PRICES[k] = int(v)
                except (TypeError, ValueError):
                    pass
        elif t == 'adminpass' and admin:
            if str(d.get('cur', '')) != ADMIN_PASS:
                return bad('รหัสปัจจุบันไม่ถูกต้อง')
            if len(str(d.get('new', ''))) < 4:
                return bad('รหัสใหม่ต้องอย่างน้อย 4 ตัว')
            ADMIN_PASS = str(d['new'])
        else:
            return bad('คำสั่งไม่ถูกต้อง')
        DIRTY[0] = True
        return jsonify(ok=True, me=prof(n), prices=PRICES)

@app.get('/api/c/backup')
def c_backup():
    if cu() != 'admin':
        return jsonify(ok=False), 403
    with LOCK:
        txt = json.dumps(snapshot(), ensure_ascii=False, indent=1)
    fn = 'city-backup-' + datetime.datetime.now(BKK).strftime('%Y%m%d-%H%M') + '.json'
    return Response(txt, mimetype='application/json', headers={'Content-Disposition': 'attachment; filename=' + fn})

@app.post('/api/c/restore')
def c_restore():
    global ADMIN_PASS
    if cu() != 'admin':
        return jsonify(ok=False, msg='เฉพาะแอดมิน'), 403
    d = request.get_json(force=True, silent=True)
    if not isinstance(d, dict) or not isinstance(d.get('users'), dict):
        return jsonify(ok=False, msg='ไฟล์สำรองไม่ถูกต้อง')
    with LOCK:
        USERS.clear()
        USERS.update(d['users'])
        ensure_admin()
        PRICES.update({k: v for k, v in (d.get('prices') or {}).items() if k in PRICES})
        if d.get('admin_pass'):
            ADMIN_PASS = str(d['admin_pass'])
        if isinstance(d.get('mgrs'), dict):
            MGRS.clear()
            MGRS.update(d['mgrs'])
            save_mgrs()
        DIRTY[0] = True
    return jsonify(ok=True, users=len(USERS))

CITY_CSS = """
body{overflow:hidden;user-select:none;-webkit-user-select:none}
#cv{position:fixed;inset:0;width:100vw;height:100vh;display:block;touch-action:none;background:#2d5a2a}
.hud{position:fixed;top:8px;left:8px;background:#000b;border:2px solid var(--c);border-radius:14px;padding:6px 14px;font-weight:700;z-index:5}
#dp{position:fixed;left:14px;bottom:18px;display:grid;grid-template-columns:repeat(3,62px);grid-template-rows:repeat(3,62px);gap:6px;z-index:5}
#dp button{font-size:26px;border-radius:16px;border:2px solid var(--c);background:#000b;color:#fff;touch-action:none}
#ac{position:fixed;right:14px;bottom:18px;display:flex;flex-direction:column;gap:8px;z-index:5}
#ac .btn{font-size:24px;padding:10px 16px}
#ent{position:fixed;left:50%;bottom:110px;transform:translateX(-50%);display:none;font-size:20px;z-index:6}
#cb{position:fixed;left:50%;bottom:20px;transform:translateX(-50%);display:none;gap:6px;width:min(480px,66vw);z-index:7}
#ts{position:fixed;top:56px;left:50%;transform:translateX(-50%);z-index:30;display:flex;flex-direction:column;gap:6px;align-items:center}
.toast{background:#000d;border:2px solid var(--c);border-radius:12px;padding:8px 16px;font-weight:700}
.row{display:flex;gap:8px;align-items:center;justify-content:space-between;background:#fff2;border-radius:10px;padding:6px 10px;margin:4px 0}
.row button{padding:6px 12px;border-radius:10px;border:0;font:inherit;font-weight:700;cursor:pointer}
.modal{z-index:40}
"""
CITY_BODY = """
<canvas id="cv"></canvas>
<div class="hud">💰 <span id="mn">0</span> ฿ &nbsp;|&nbsp; <span id="tm">--:--</span> &nbsp;|&nbsp; 👥 <span id="on">1</span></div>
<div id="ts"></div>
<div id="dp"><span></span><button id="bu">▲</button><span></span><button id="bl">◀</button><span></span><button id="br">▶</button><span></span><button id="bd">▼</button><span></span></div>
<div id="ac"><button class="btn" id="bj">🦘</button><button class="btn" id="bt">💬</button><button class="btn" id="bw">👛</button><button class="btn" id="bg">🎒</button><button class="btn" id="bk" style="display:none">🛠️</button></div>
<button class="btn" id="ent"></button>
<div id="cb"><input id="ci" maxlength="40" placeholder="พิมพ์ข้อความแล้วกดส่ง..."><button class="btn" id="cs">ส่ง</button></div>
<div class="modal on" id="au"><div class="box"><b style="font-size:22px">🏙️ เข้าสู่เมืองจำลอง</b>
<input id="lu" maxlength="14" placeholder="ชื่อตัวละคร (แสดงเหนือหัว ห้ามซ้ำ)"><input id="lp" type="password" placeholder="รหัสผ่าน">
<button class="btn" id="lg">เข้าสู่ระบบ</button><button class="btn" id="rg">สมัครสมาชิกใหม่</button><span id="le" style="color:#f88"></span><a class="btn" style="text-decoration:none;text-align:center" href="/home">⬅ กลับเมนู</a></div></div>
<div class="modal" id="md"><div class="box" style="width:min(480px,94vw);max-height:86vh;overflow:auto"><b id="mt" style="font-size:20px"></b><div id="mb"></div><button class="btn" onclick="md.classList.remove('on')">ปิด</button></div></div>
"""

CITY_A = r"""
const K='city',$=id=>document.getElementById(id),cv=$('cv'),g=cv.getContext('2d');let T=0;
const H=s=>[...s].reduce((a,c)=>(a*31+c.charCodeAt(0))>>>0,7);
const R=(x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(x,y,w,h)},C=(x,y,r,c)=>{g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,7);g.fill()};
const L=(y0,y1,a,b)=>{const q=g.createLinearGradient(0,y0,0,y1);q.addColorStop(0,a);q.addColorStop(1,b);return q};
const TX=(t,x,y,sz,c)=>{g.fillStyle=c||'#fff';g.font='bold '+sz+'px Sarabun,Tahoma';g.textAlign='center';g.fillText(t,x,y)};
//COMMON//
const WW=3200,WH=2400,RX=[800,1600,2400],RY=[600,1200,1800],RW=200;
const SK=['#f5cfa0','#e0ac69','#c68642','#8d5524'],HR=['#1a1a1a','#3b2314','#5a3a1a','#111'];
const OPEN={gold:1,bank:1};
const BL=[
 {x:150,y:140,w:420,h:280,n:'วัด (อุโบสถ)',e:'🛕',c:'#a8201f',k:'temple'},{x:1000,y:140,w:340,h:260,n:'ร้านทอง',e:'💰',c:'#b8901f',k:'gold'},
 {x:1800,y:140,w:340,h:260,n:'ร้านขายรถ',e:'🚗',c:'#2a6fb0',k:'car'},{x:2600,y:140,w:420,h:260,n:'สถานีตำรวจ',e:'🚓',c:'#2d3a8c',k:'police'},
 {x:150,y:760,w:420,h:260,n:'ตลาดสด',e:'🧄',c:'#2e9b3e',k:'market'},{x:1000,y:760,w:340,h:260,n:'ธนาคาร',e:'🏦',c:'#6b4fa8',k:'bank'},
 {x:1800,y:760,w:340,h:260,n:'อู่ซ่อมรถ',e:'🔧',c:'#c45a00',k:'garage'},{x:2600,y:760,w:420,h:260,n:'โรงหนังกลางแปลง',e:'🎬',c:'#8a1c1c',k:'cinema'},
 {x:150,y:1360,w:480,h:300,n:'ค่ายทหาร (มีคุก)',e:'🪖',c:'#4a5a2a',k:'army'},{x:1000,y:1360,w:400,h:260,n:'เวทีหมอลำ',e:'🎤',c:'#9a2a8a',k:'mor'},
 {x:1800,y:1360,w:440,h:260,n:'ลานลอยกระทง',e:'🪷',c:'#1a5a8a',k:'loy'},{x:2600,y:1360,w:420,h:260,n:'ศาลาสังฆทาน',e:'🧺',c:'#a8743a',k:'sala'},
 {x:150,y:1960,w:520,h:280,n:'สวนสาธารณะ',e:'🌳',c:'#2f7a35',k:'park'},{x:1000,y:1960,w:340,h:260,n:'เมรุ',e:'🔥',c:'#555',k:'crem'},
 {x:1800,y:1960,w:340,h:260,n:'ศาลเสี่ยงเซียมซี',e:'🎋',c:'#7a2a1a',k:'fortune'},{x:2600,y:1960,w:420,h:260,n:'ลานสมาธิ',e:'🧘',c:'#1a4a3a',k:'meditate'}];
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),esc=t=>String(t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])),
 onRoad=(x,y,m)=>RX.some(r=>Math.abs(x-r)<RW/2+m)||RY.some(r=>Math.abs(y-r)<RW/2+m),
 hit=(x,y)=>BL.some(b=>x>b.x-14&&x<b.x+b.w+14&&y>b.y-4&&y<b.y+b.h+6);
let sd=7;const rnd=()=>(sd=sd*16807%2147483647)/2147483647,TR=[],LP=[],MS=[],CARS=[];
for(let i=0;i<300;i++){const x=rnd()*WW,y=rnd()*WH,r=24+rnd()*18;if(!onRoad(x,y,50)&&!BL.some(b=>x>b.x-60&&x<b.x+b.w+60&&y>b.y-60&&y<b.y+b.h+90))TR.push([x,y,r])}
RY.forEach(y=>{for(let x=120;x<WW;x+=240)if(!RX.some(r=>Math.abs(x-r)<RW)){LP.push([x,y-RW/2-10]);LP.push([x+120,y+RW/2+10])}});
RX.forEach(x=>{for(let y=120;y<WH;y+=240)if(!RY.some(r=>Math.abs(y-r)<RW)){LP.push([x-RW/2-10,y]);LP.push([x+RW/2+10,y+120])}});
RX.forEach(x=>RY.forEach(y=>[[-1,-1],[1,-1],[-1,1],[1,1]].forEach(d=>MS.push([x+d[0]*(RW/2+16),y+d[1]*(RW/2+16)]))));
const CC=['#d33','#39c','#fc3','#3a6','#eee','#888','#c6c'];
RY.forEach((y,i)=>[1,-1].forEach((d,j)=>{for(let k=0;k<2;k++)CARS.push({h:1,i,d,off:i*500+j*900+k*1500,sp:110+(i*17+j*11+k*23)%50,c:CC[(i+j+k*3)%7]})}));
RX.forEach((x,i)=>[1,-1].forEach((d,j)=>{for(let k=0;k<2;k++)CARS.push({h:0,i,d,off:i*300+j*700+k*1000,sp:100+(i*13+j*7+k*19)%50,c:CC[(i*2+j+k)%7]})}));
const carPos=(c,t)=>{const Ln=c.h?WW:WH,s=(c.off+t*c.sp)%Ln;return c.h?(c.d>0?[s,RY[c.i]-50]:[WW-s,RY[c.i]+50]):(c.d>0?[RX[c.i]+50,s]:[RX[c.i]-50,WH-s])};
/* ---------- สถานะผู้เล่น ---------- */
let pf=null,me=null,others={},keys={l:0,r:0,u:0,d:0},camX=0,camY=0,PR={gold:56000},busy=false,sn=0,near=null;
const mkp=n=>{const h=H(n);return{name:n,x:0,y:0,tx:0,ty:0,z:0,vx:0,vy:0,vz:0,pose:'stand',ph:0,vis:true,ds:h%5,hold:'',worn:'',sn:0,
 shirt:'hsl('+h%360+',60%,48%)',pants:'hsl('+(h>>3)%360+',30%,26%)',skin:SK[h%4],hair:HR[(h>>2)%4]}};
function sm(p,dt){const t=pose(p),A=p.A||(p.A={...t}),r=Math.min(1,dt*(p.pose=='walk'?16:9));for(const k in t)A[k]+=(t[k]-A[k])*r}
const gh=()=>((Date.now()/1000)%720)/720*24,nightA=()=>clamp((.15-Math.cos((gh()-13)/24*2*Math.PI))/.5,0,1);
function step(dt){
 if(me){let dx=keys.r-keys.l,dy=keys.d-keys.u;const m=Math.hypot(dx,dy);if(m){dx/=m;dy/=m}
  const sp=me.z>0?190:170,k=Math.min(1,dt*10);me.vx+=(dx*sp-me.vx)*k;me.vy+=(dy*sp-me.vy)*k;
  const nx=me.x+me.vx*dt,ny=me.y+me.vy*dt;if(!hit(nx,me.y))me.x=nx;else me.vx=0;if(!hit(me.x,ny))me.y=ny;else me.vy=0;
  me.x=clamp(me.x,20,WW-20);me.y=clamp(me.y,50,WH-20);
  if(me.z>0||me.vz>0){me.vz-=1300*dt;me.z+=me.vz*dt;if(me.z<=0){me.z=0;me.vz=0}}
  const spd=Math.hypot(me.vx,me.vy);me.pose=me.z>0?'jump':spd>12?'walk':(me.hold?'raise':'stand');me.ph+=dt*spd*.1;sm(me,dt);
  near=BL.find(b=>Math.hypot(me.x-(b.x+b.w/2),me.y-(b.y+b.h+14))<85)||null;
  $('ent').style.display=near?'block':'none';if(near)$('ent').textContent='เข้า '+near.e+' '+near.n}
 for(const k in others){const o=others[k],dx=o.tx-o.x,dy=o.ty-o.y,sp=Math.hypot(dx,dy)*9;o.x+=dx*Math.min(1,dt*9);o.y+=dy*Math.min(1,dt*9);
  o.pose=o.z>2?'jump':sp>14?'walk':(o.hold?'raise':'stand');o.ph+=dt*sp*.1;sm(o,dt)}}
/* ---------- วาดโลก ---------- */
function holdItem(p){if(!p.hand)return;const[x,y]=p.hand;
 if(p.hold&&p.hold.startsWith('bar')){R(x-8,y-9,16,9,'#ffd700');R(x-6,y-8,8,2,'#fff9')}
 else if(p.hold&&p.hold.startsWith('kim')){g.fillStyle='#e6b800';g.beginPath();g.moveTo(x-13,y-11);g.lineTo(x+13,y-11);g.lineTo(x+8,y);g.lineTo(x-8,y);g.fill();R(x-8,y-10,16,2,'#fff8')}
 if(p.worn&&p.top){g.strokeStyle='#ffd700';g.lineWidth=2;g.beginPath();g.arc(p.top[0],p.top[1]+21,6,.1,Math.PI-.1);g.stroke();if(p.worn.endsWith('5'))C(p.top[0],p.top[1]+27,2.5,'#ffd700')}}
const dw=p=>{if(p.z>0){g.fillStyle='rgba(0,0,0,.28)';g.beginPath();g.ellipse(p.x,p.y,12,4,0,0,7);g.fill()}const y0=p.y;p.y-=p.z||0;draw(p);holdItem(p);p.y=y0};
function building(b,n){R(b.x+10,b.y+10,b.w,b.h,'rgba(0,0,0,.28)');R(b.x,b.y,b.w,b.h,b.c);R(b.x,b.y,b.w,36,'rgba(0,0,0,.28)');R(b.x-4,b.y-4,b.w+8,8,'rgba(255,255,255,.25)');
 for(let wx=b.x+24;wx<b.x+b.w-40;wx+=52)for(let wy=b.y+56;wy<b.y+b.h-60;wy+=48){R(wx,wy,30,28,n>.3?'#ffe08a':'#bfe3f5');R(wx+14,wy,2,28,'rgba(0,0,0,.25)')}
 R(b.x+b.w/2-30,b.y+b.h-46,60,46,'#3a2410');R(b.x+b.w/2-26,b.y+b.h-42,52,42,n>.3?'#ffd36b':'#6a4a28');
 g.fillStyle='rgba(0,0,0,.55)';g.beginPath();g.roundRect(b.x+b.w/2-110,b.y+8,220,26,10);g.fill();TX(b.e+' '+b.n,b.x+b.w/2,b.y+27,17,'#fff');
 if(!OPEN[b.k])TX('🚧 เร็ว ๆ นี้',b.x+b.w/2,b.y+b.h/2+10,16,'rgba(255,255,255,.85)')}
function world(vx,vy,vw,vh,n){
 R(vx,vy,vw,vh,'#3f7d3a');
 RY.forEach(y=>{R(vx,y-RW/2-16,vw,16,'#a9a9a0');R(vx,y+RW/2,vw,16,'#a9a9a0');R(vx,y-RW/2,vw,RW,'#38383f')});
 RX.forEach(x=>{R(x-RW/2-16,vy,16,vh,'#a9a9a0');R(x+RW/2,vy,16,vh,'#a9a9a0');R(x-RW/2,vy,RW,vh,'#38383f')});
 RY.forEach(y=>{for(let x=Math.floor(vx/60)*60;x<vx+vw;x+=60)if(!RX.some(r=>Math.abs(x+17-r)<RW/2+10))R(x,y-2,34,4,'#eee')});
 RX.forEach(x=>{for(let y=Math.floor(vy/60)*60;y<vy+vh;y+=60)if(!RY.some(r=>Math.abs(y+17-r)<RW/2+10))R(x-2,y,4,34,'#eee')});
 RX.forEach(x=>RY.forEach(y=>{for(let i=0;i<9;i++){R(x-RW/2+6+i*21,y-RW/2-30,13,26,'#eee');R(x-RW/2+6+i*21,y+RW/2+4,13,26,'#eee');R(x-RW/2-30,y-RW/2+6+i*21,26,13,'#eee');R(x+RW/2+4,y-RW/2+6+i*21,26,13,'#eee')}}));
 BL.forEach(b=>{if(b.x<vx+vw&&b.x+b.w>vx&&b.y<vy+vh&&b.y+b.h+20>vy)building(b,n)});
 TR.forEach(([x,y,r])=>{if(x>vx-60&&x<vx+vw+60&&y>vy-60&&y<vy+vh+60){R(x-4,y-6,8,r*.6,'#4a2f14');C(x,y-r*.5,r,'#1d6b2e');C(x-r*.4,y-r*.2,r*.6,'#237a35')}});
 LP.forEach(([x,y])=>{if(x>vx-30&&x<vx+vw+30&&y>vy-30&&y<vy+vh+60){R(x-2,y-26,4,26,'#333');C(x,y-28,5,n>.2?'#fff3b0':'#bbb')}});
 MS.forEach(([x,y])=>{if(x>vx-30&&x<vx+vw+30&&y>vy-100&&y<vy+vh+60){R(x-3,y-90,6,90,'#555');R(x-14,y-96,28,8,'#444');C(x-9,y-92,3,n>.2?'#fff7c0':'#ccc');C(x+9,y-92,3,n>.2?'#fff7c0':'#ccc')}})}
function carDraw(c,t,n){const[x,y]=carPos(c,t),w=c.h?58:30,h=c.h?30:58;R(x-w/2+3,y-h/2+3,w,h,'rgba(0,0,0,.3)');R(x-w/2,y-h/2,w,h,c.c);
 if(c.h){R(x-w/2+14,y-h/2+3,24,h-6,'rgba(30,40,60,.75)');R(x+w/2-4,y-h/2+3,4,6,n>.3?'#fff7a0':'#ddd');R(x+w/2-4,y+h/2-9,4,6,n>.3?'#fff7a0':'#ddd');if(c.d<0){}}
 else{R(x-w/2+3,y-h/2+14,w-6,24,'rgba(30,40,60,.75)')}}
function lights(vx,vy,vw,vh,n,t){if(n<=.02)return;g.globalCompositeOperation='lighter';
 const spot=(x,y,r,a)=>{if(x<vx-r||x>vx+vw+r||y<vy-r||y>vy+vh+r)return;const q=g.createRadialGradient(x,y,2,x,y,r);q.addColorStop(0,'rgba(255,225,150,'+a*n+')');q.addColorStop(1,'rgba(255,225,150,0)');g.fillStyle=q;g.fillRect(x-r,y-r,r*2,r*2)};
 LP.forEach(([x,y])=>spot(x,y-10,120,.4));MS.forEach(([x,y])=>spot(x,y+10,330,.5));
 BL.forEach(b=>spot(b.x+b.w/2,b.y+b.h+30,110,.35));
 CARS.forEach(c=>{const[x,y]=carPos(c,t);const f=c.h?[x+(c.d>0?50:-50),y]:[x,y+(c.d>0?50:-50)];spot(f[0],f[1],80,.45)});
 g.globalCompositeOperation='source-over'}
function frame(dt){
 const Zm=clamp(Math.min(cv.width,cv.height)/640,.75,1.3),vw=cv.width/Zm,vh=cv.height/Zm,n=nightA(),t=Date.now()/1000;
 if(me){camX+=(clamp(me.x-vw/2,0,Math.max(0,WW-vw))-camX)*Math.min(1,dt*8);camY+=(clamp(me.y-vh/2,0,Math.max(0,WH-vh))-camY)*Math.min(1,dt*8)}
 g.setTransform(Zm,0,0,Zm,-camX*Zm,-camY*Zm);world(camX,camY,vw,vh,n);
 CARS.forEach(c=>carDraw(c,t,n));
 const all=[...Object.values(others),...(me?[me]:[])].sort((a,b)=>a.y-b.y);all.forEach(dw);all.forEach(tag);
 if(n>.02){g.setTransform(1,0,0,1,0,0);g.fillStyle='rgba(6,10,44,'+(n*.58)+')';g.fillRect(0,0,cv.width,cv.height);g.setTransform(Zm,0,0,Zm,-camX*Zm,-camY*Zm);lights(camX,camY,vw,vh,n,t)}
 const h=gh();$('tm').textContent=(n>.5?'🌙 ':'☀️ ')+String(Math.floor(h)).padStart(2,'0')+':'+String(Math.floor(h%1*60)).padStart(2,'0')}
function loop(ts){const dt=Math.min(.05,(ts-(loop.t||ts))/1000);loop.t=ts;T+=dt;if(cv.width!=innerWidth||cv.height!=innerHeight){cv.width=innerWidth;cv.height=innerHeight}step(dt);frame(dt);requestAnimationFrame(loop)}
/* ---------- เครือข่าย ---------- */
async function api(u,b){const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})});return r.json()}
const toast=t=>{const e=document.createElement('div');e.className='toast';e.textContent=t;$('ts').appendChild(e);setTimeout(()=>e.remove(),4200)};
function setPf(p){pf=p;$('mn').textContent=p.inf?'∞':p.money.toLocaleString();$('bk').style.display=p.inf?'block':'none'}
function send(){if(busy||!me)return;busy=true;api('/api/c/sync',{x:me.x,y:me.y,z:me.z,hold:me.hold,say:me.say||'',sn}).then(d=>{
  if(!d.ok){$('au').classList.add('on');return}
  const seen={};d.players.forEach(q=>{seen[q.name]=1;let o=others[q.name];if(!o){o=others[q.name]=mkp(q.name);o.x=q.x;o.y=q.y;o.sn=q.sn}
   o.tx=q.x;o.ty=q.y;o.z=q.z;o.hold=q.hold;o.worn=q.worn;if(q.sn!=o.sn){o.sn=q.sn;o.say=q.say;o.su=T+4}});
  for(const k in others)if(!seen[k])delete others[k];
  PR=d.prices;setPf(d.me);me.worn=pf.worn;if(me.hold&&!pf.inv[me.hold])me.hold='';$('on').textContent=d.online;d.notes.forEach(x=>toast(x.m))}).catch(()=>{}).finally(()=>{busy=false})}
function start(p){setPf(p);me=mkp(p.name);me.x=1500+Math.random()*200;me.y=1290;camX=me.x-480;camY=me.y-280;others={};$('au').classList.remove('on')}
async function authGo(reg){const d=await api(reg?'/api/c/register':'/api/c/login',{name:$('lu').value,pw:$('lp').value});
 if(!d.ok){$('le').textContent=d.msg;return}$('le').textContent='';start(d.me);if(d.book)book()}
/* ---------- หน้าต่างต่าง ๆ ---------- */
function modal(t,h){$('mt').textContent=t;$('mb').innerHTML=h;$('md').classList.add('on')}
const GN={bar:'ทองคำแท่ง',kim:'ทองกิมตึ๋ง',neck:'สร้อยคอทอง'},GS={bar:[1,2,5],kim:[10,100],neck:[1,5]},GE={bar:'🟨',kim:'🥇',neck:'📿'};
function goldShop(){let h='<p>💰 ราคาทองวันนี้ <b>'+PR.gold.toLocaleString()+'</b> ฿ / บาท</p>';
 for(const k in GS)for(const z of GS[k]){const key=k+z,own=(pf.inv||{})[key]||0;
  h+='<div class="row"><span>'+GE[k]+' '+GN[k]+' '+z+' บาท<br><small>'+(PR.gold*z).toLocaleString()+' ฿</small></span><span><button onclick="gb(\'buy\',\''+k+'\','+z+')">ซื้อ</button> <button onclick="gb(\'sell\',\''+k+'\','+z+')" '+(own?'':'disabled')+'>ขาย ('+own+')</button></span></div>'}
 modal('💰 ร้านทอง',h)}
async function gb(t,k,z){const d=await api('/api/c/act',{t,kind:k,size:z});if(!d.ok)return toast('⚠️ '+d.msg);setPf(d.me);PR=d.prices;me.worn=pf.worn;toast(t=='buy'?'✅ ซื้อสำเร็จ'+(k=='neck'?' (สวมสร้อยแล้ว)':''):'✅ ขายสำเร็จ');goldShop()}
function bag(){const inv=pf.inv||{},ks=Object.keys(inv);let h=ks.length?'':'<p>กระเป๋าว่างเปล่า — ไปซื้อทองที่ร้านทองได้เลย</p>';
 ks.forEach(key=>{const k=key.replace(/\d+$/,''),z=key.slice(k.length);h+='<div class="row"><span>'+GE[k]+' '+GN[k]+' '+z+' บาท × '+inv[key]+'</span>'
  +(k=='neck'?'<span>'+(pf.worn==key?'✅ สวมอยู่':'')+'</span>':'<button onclick="holdIt(\''+key+'\')">'+(me.hold==key?'เก็บ':'ชูขึ้น')+'</button>')+'</div>'});modal('🎒 กระเป๋า',h)}
function holdIt(key){me.hold=me.hold==key?'':key;bag()}
function wallet(){let h='<p>👤 <b>'+esc(pf.name)+'</b><br>🏦 เลขบัญชี <b>'+pf.acct+'</b><br>💰 เงิน <b>'+(pf.inf?'ไม่จำกัด':pf.money.toLocaleString()+' ฿')+'</b></p>'
 +'<b>โอนเงิน</b><input id="tt" placeholder="ชื่อ หรือ เลขบัญชีผู้รับ"><input id="ta" type="number" min="1" placeholder="จำนวนเงิน"><button class="btn" onclick="doTr(\'transfer\')">โอนเงิน</button>'
 +(pf.inf?'<hr><b>👑 เสกเงินให้ผู้เล่น</b><button class="btn" onclick="doTr(\'mint\')">เสกเงินตามช่องด้านบน</button>':'')
 +'<hr><button class="btn" onclick="book()">📒 ใบเปิดบัญชี / สมุดบัญชี</button> <a class="btn" style="text-decoration:none" href="/api/c/logout">ออกจากระบบ</a>';modal('👛 กระเป๋าเงิน',h)}
async function doTr(t){const d=await api('/api/c/act',{t,to:$('tt').value,amount:$('ta').value});if(!d.ok)return toast('⚠️ '+d.msg);setPf(d.me);toast(t=='mint'?'✨ เสกเงินสำเร็จ':'✅ โอนเงินสำเร็จ');wallet()}
const bookHTML=()=>'<!doctype html><meta charset=utf-8><title>สมุดบัญชี</title><body style="font-family:Tahoma;background:#eee"><div style="max-width:430px;margin:30px auto;background:#fff;border:3px solid #6b4fa8;border-radius:16px;padding:22px"><h2 style="color:#6b4fa8;margin:0">🏦 ใบเปิดบัญชีธนาคารตัวละคร</h2><hr><p>ชื่อตัวละคร: <b>'+esc(pf.name)+'</b></p><p>เลขบัญชี: <b>'+pf.acct+'</b></p><p>วันเวลาที่เปิดบัญชี (เวลากรุงเทพฯ): <b>'+pf.created+'</b></p><small>ใช้เลขบัญชีหรือชื่อโอนเงินในเกม และยื่นให้แอดมินเมื่อรับเงินหรือรางวัล</small></div></body>';
function book(){modal('📒 ใบเปิดบัญชีธนาคาร','<p>ชื่อ: <b>'+esc(pf.name)+'</b><br>เลขบัญชี: <b>'+pf.acct+'</b><br>เปิดเมื่อ: <b>'+pf.created+'</b> (เวลากรุงเทพฯ)</p><button class="btn" id="dl">⬇️ ดาวน์โหลดสมุดบัญชี</button>');
 $('dl').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([bookHTML()],{type:'text/html'}));a.download='bankbook-'+pf.acct+'.html';a.click()}}
const PLB={gold:'ราคาทอง/บาท',pole:'รางวัลขโมยสายไฟ/เสา',goldheist:'รางวัลปล้นร้านทอง',bike:'มอเตอร์ไซค์',car:'รถยนต์',repair:'ค่าซ่อม/เปอร์เซ็นต์',call:'ค่าโทร/ครั้ง',garlic:'กระเทียม'};
function adminP(){let h='<b>💲 ปรับราคา</b>';for(const k in PLB)h+='<div class="row"><span>'+PLB[k]+'</span><input style="width:130px" type="number" id="p_'+k+'" value="'+PR[k]+'"></div>';
 h+='<button class="btn" onclick="savePr()">บันทึกราคา</button><hr><b>🔑 เปลี่ยนรหัสแอดมิน</b><input id="pc" type="password" placeholder="รหัสปัจจุบัน"><input id="pn" type="password" placeholder="รหัสใหม่"><button class="btn" onclick="chgPw()">เปลี่ยนรหัส</button>'
 +'<hr><b>💾 สำรอง / กู้คืนข้อมูล</b><a class="btn" style="text-decoration:none" href="/api/c/backup">⬇️ ดาวน์โหลดไฟล์สำรอง</a><p>อัปเดตจากไฟล์สำรอง:</p><input type="file" id="rf" accept=".json,application/json" onchange="restoreF(this)">';modal('🛠️ แอดมิน',h)}
async function savePr(){const p={};for(const k in PLB)p[k]=$('p_'+k).value;const d=await api('/api/c/act',{t:'prices',p});if(d.ok){PR=d.prices;toast('✅ บันทึกราคาแล้ว')}else toast('⚠️ '+d.msg)}
async function chgPw(){const d=await api('/api/c/act',{t:'adminpass',cur:$('pc').value,new:$('pn').value});toast(d.ok?'✅ เปลี่ยนรหัสแล้ว':'⚠️ '+d.msg)}
async function restoreF(i){const f=i.files[0];if(!f)return;if(!confirm('ข้อมูลปัจจุบันจะถูกแทนที่ด้วยไฟล์นี้ ยืนยัน?'))return;let j;try{j=JSON.parse(await f.text())}catch(e){return toast('⚠️ ไฟล์ไม่ใช่ JSON')}
 const d=await api('/api/c/restore',j);toast(d.ok?'✅ กู้คืนสำเร็จ ('+d.users+' บัญชี)':'⚠️ '+d.msg)}
function openB(b){if(b.k=='gold')goldShop();else if(b.k=='bank')wallet();else modal(b.e+' '+b.n,'<p>🚧 สถานที่นี้อยู่ระหว่างก่อสร้าง จะเปิดให้ใช้งานในเฟสถัดไป</p>')}
/* ---------- ปุ่มควบคุม ---------- */
[['bu','u'],['bd','d'],['bl','l'],['br','r']].forEach(([id,k])=>{const b=$(id);b.onpointerdown=e=>{keys[k]=1;e.preventDefault()};b.onpointerup=b.onpointerleave=b.onpointercancel=()=>keys[k]=0});
const jump=()=>{if(me&&me.z<=0&&!me.vz)me.vz=430},chat=()=>{const c=$('cb');c.style.display=c.style.display=='flex'?'none':'flex';if(c.style.display=='flex')$('ci').focus()};
const say=()=>{const v=$('ci').value.trim();if(me&&v){me.say=v;me.su=T+4;sn++}$('ci').value='';$('cb').style.display='none'};
$('bj').onclick=jump;$('bt').onclick=chat;$('cs').onclick=say;$('bw').onclick=()=>pf&&wallet();$('bg').onclick=()=>pf&&bag();$('bk').onclick=()=>pf&&adminP();$('ent').onclick=()=>near&&openB(near);
$('lg').onclick=()=>authGo(false);$('rg').onclick=()=>authGo(true);$('lp').onkeydown=e=>{if(e.key=='Enter')authGo(false)};
onkeydown=e=>{if(document.activeElement&&document.activeElement.tagName=='INPUT'){if(e.key=='Enter'&&document.activeElement.id=='ci')say();return}
 const k=e.key.toLowerCase();if(k=='arrowleft'||k=='a')keys.l=1;if(k=='arrowright'||k=='d')keys.r=1;if(k=='arrowup'||k=='w')keys.u=1;if(k=='arrowdown'||k=='s')keys.d=1;
 if(k==' ')jump();if(k=='enter')chat();if(k=='e'&&near)openB(near)};
onkeyup=e=>{const k=e.key.toLowerCase();if(k=='arrowleft'||k=='a')keys.l=0;if(k=='arrowright'||k=='d')keys.r=0;if(k=='arrowup'||k=='w')keys.u=0;if(k=='arrowdown'||k=='s')keys.d=0};
fetch('/api/c/me').then(r=>r.json()).then(d=>{if(d.ok){PR=d.prices;start(d.me)}}).catch(()=>{});
setInterval(send,110);requestAnimationFrame(loop);
"""
_ccom = _com.replace("const sc=y=>.5+y/560*.55;", "const sc=y=>1;").replace(" else if(o=='sing')", " else if(o=='raise')q={la:-150,lf:-165,ra:150,rf:165};\n else if(o=='jump')q={la:-45,lf:-60,ra:45,rf:60,lt:-22,ls:-34,rt:22,rs:34};\n else if(o=='sing')")
assert "const sc=y=>1;" in _ccom and "o=='raise'" in _ccom
CITY_JS = CITY_A.replace('//COMMON//', _ccom)

@app.get('/city')
def city_page():
    html = head(CITY_CSS) + CITY_BODY + '<script>' + THEME_JS + CITY_JS + '</script></body></html>'
    return html.replace('__THEME__', DB['theme'])

load_city()

if __name__ == '__main__':
    threading.Thread(target=saver, daemon=True).start()
    print('เปิดเว็บที่ http://localhost:5000   (แอดมิน: admin / 1234)   เมืองจำลอง: /city')
    app.run(host='0.0.0.0', port=5000, threaded=True)
