# ===== บันทึกไฟล์นี้เป็น app.py =====
# ติดตั้ง:  pip install flask
# รัน:      python app.py   แล้วเปิด http://localhost:5000
# แอดมิน:  user = admin   รหัส = 1234  (แก้ได้ที่ ADMIN ด้านล่าง)
from flask import Flask, request, jsonify, session
import threading, random

app = Flask(__name__)
app.secret_key = 'wat-sim-2026'
ADMIN = ('iceet', '1482')
L = threading.Lock()
S = {'title': 'วัดจำลอง', 'themes': {'1': 'gold', '2': 'saffron', '3': 'dusk', '4': 'night'},
     'ev': [], 'id': 0, 'lit': 0, 'p': {'1': {}, '2': {}, '3': {}, '4': {}}}
SEATS = {'1': 100, '2': 8}
EMO = ['🐘', '🪷', '🌙', '💰', '❤️', '🙏', '🌟', '🐉', '🍀', '🕊️', '🐟', '🌸']
TXT = ['ขอให้โชคดี', 'ขอให้ร่ำรวย', 'ขอให้สุขภาพแข็งแรง', 'ขอให้สมหวังในความรัก', 'ขอให้สอบผ่าน',
       'ขอให้ครอบครัวอบอุ่น', 'ขอให้พ้นทุกข์โศก', 'ขอให้ค้าขายร่ำรวย', 'ขอให้เจอคนดี', 'ขอให้ทุกอย่างราบรื่น',
       'ขอขมาพระแม่คงคา', 'ขอให้เงินทองไหลมา', 'ขอให้การงานก้าวหน้า', 'ขอให้มีแต่รอยยิ้ม', 'ขอให้โรคภัยหายไป',
       'ขอให้พ่อแม่อายุยืน', 'ขอให้มีความสุขทุกวัน', 'ขอให้ถูกหวย', 'ขอให้เรียนเก่ง', 'ขอให้เพื่อนรักกัน',
       'ขอให้ปีหน้าดีกว่าเดิม', 'ขอให้เดินทางปลอดภัย', 'ขอให้ใจสงบ', 'ขอให้มีบ้านหลังใหม่', 'ขอให้ได้เจอรักแท้',
       'ขอให้สัตว์เลี้ยงแข็งแรง', 'ขอให้ฝันเป็นจริง', 'ขอให้ผ่านพ้นอุปสรรค', 'ขอให้มีกินมีใช้', 'ขอให้โลกสงบสุข']


def add_ev(sc, a, n, **k):
    S['id'] += 1
    S['ev'].append(dict(id=S['id'], sc=sc, a=a, n=n, **k))
    S['ev'] = S['ev'][-150:]


@app.post('/api/login')
def login():
    d = request.json or {}
    if (d.get('u'), d.get('p')) == ADMIN:
        session['a'] = 1
        return jsonify(ok=1)
    return jsonify(ok=0, msg='ชื่อหรือรหัสผ่านไม่ถูกต้อง')


@app.post('/api/logout')
def logout():
    session.pop('a', None)
    return jsonify(ok=1)


@app.get('/api/me')
def me():
    return jsonify(a=bool(session.get('a')))


@app.post('/api/settings')
def settings():
    if not session.get('a'):
        return jsonify(ok=0, msg='ไม่มีสิทธิ์'), 403
    d = request.json or {}
    with L:
        S['title'] = (d.get('title') or S['title'])[:40]
        S['themes'].update({k: v for k, v in (d.get('themes') or {}).items() if k in S['themes']})
    return jsonify(ok=1)


@app.post('/api/act')
def act():
    if not session.get('a'):
        return jsonify(ok=0, msg='ไม่มีสิทธิ์'), 403
    d = request.json or {}
    sc, a, n = str(d.get('scene')), d.get('act'), (d.get('name') or '').strip()[:20]
    if sc not in S['p'] or not n:
        return jsonify(ok=0, msg='ข้อมูลไม่ครบ')
    with L:
        P, ex = S['p'][sc], {}
        if a == 'enter':
            if n in P:
                return jsonify(ok=0, msg='ชื่อนี้มีอยู่แล้ว')
            if sc in SEATS:
                used = {v['seat'] for v in P.values()}
                free = [i for i in range(SEATS[sc]) if i not in used]
                if not free:
                    return jsonify(ok=0, msg='ที่นั่งเต็มแล้ว')
                P[n] = {'seat': free[0]}
                ex['seat'] = free[0]
            else:
                P[n] = {'seat': -1}
        elif a == 'loy':
            P.pop(n, None)
            P[n] = {'seat': -1}
            while len(P) > 60:
                P.pop(next(iter(P)))
            ex['wish'] = random.choice(EMO) + ' ' + random.choice(TXT)
        else:
            if n not in P:
                return jsonify(ok=0, msg='ไม่พบชื่อนี้')
            if a in ('exit', 'home'):
                ex['seat'] = P[n]['seat']
                del P[n]
            elif a == 'light':
                S['lit'] = min(S['lit'] + 1, 12)
        add_ev(sc, a, n, **ex)
    return jsonify(ok=1)


@app.get('/api/poll')
def poll():
    since = int(request.args.get('since', -1))
    with L:
        ev = [e for e in S['ev'] if e['id'] > since] if since >= 0 else []
        return jsonify(id=S['id'], ev=ev, title=S['title'], themes=S['themes'], p=S['p'], lit=S['lit'])


@app.get('/')
def index():
    return HTML


HTML = r'''<!doctype html><html lang="th"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>วัดจำลอง</title>
<link href="https://fonts.googleapis.com/css2?family=Mitr:wght@300;400;500&display=swap" rel="stylesheet">
<style>
:root{--a:#f5c542;--b1:#3b2a05;--b2:#120b01}
*{box-sizing:border-box;margin:0}
body{font-family:'Mitr',sans-serif;color:#fff;min-height:100vh;background:radial-gradient(circle at 50% 20%,var(--b1),var(--b2) 75%);background-attachment:fixed;overflow-x:hidden}
section{display:none;min-height:100vh;padding:70px 16px 24px;flex-direction:column;align-items:center}
section.on{display:flex}
#v0{justify-content:center;text-align:center;gap:14px}
#v0 .hi{font-size:clamp(46px,9vw,110px);color:var(--a);text-shadow:0 0 40px var(--a);animation:fl 3s ease-in-out infinite}
#v0 h1{font-weight:300;font-size:clamp(22px,4vw,44px);letter-spacing:2px}
@keyframes fl{50%{transform:translateY(-10px)}}
.btn{background:linear-gradient(135deg,var(--a),#fff6);border:0;color:#201400;padding:12px 26px;border-radius:40px;font:500 17px Mitr;cursor:pointer;box-shadow:0 6px 24px #0008;transition:.2s}
.btn:hover{transform:translateY(-3px) scale(1.04)}
.btn.s{padding:7px 16px;font-size:14px}
#bar{position:fixed;left:0;right:0;top:0;z-index:20;background:#140a0aee;border-bottom:3px solid var(--a);padding:12px;display:flex;gap:8px;flex-wrap:wrap;justify-content:center;align-items:center;transform:translateY(-100%);transition:.35s}
#bar.on{transform:none}
#tab{position:fixed;top:0;left:50%;margin-left:-35px;width:70px;height:7px;background:#e11;border-radius:0 0 8px 8px;z-index:25;cursor:pointer;box-shadow:0 0 12px #f33}
#bar.on+#tab{top:var(--bh,70px)}
input,select{background:#fff1;border:1px solid #fff5;color:#fff;border-radius:10px;padding:8px 12px;font:15px Mitr;outline:0}
option{color:#000}
#menu{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:20px;width:min(980px,100%);margin-top:20px}
.card{background:linear-gradient(160deg,#fff2,#fff0);border:1px solid #fff3;border-radius:22px;padding:30px 16px;text-align:center;cursor:pointer;transition:.25s;backdrop-filter:blur(6px)}
.card:hover{transform:translateY(-8px);border-color:var(--a);box-shadow:0 12px 40px #0008,0 0 30px var(--a)}
.card b{font-size:56px;display:block}.card span{font-size:20px}
h2{color:var(--a);font-weight:400;margin:6px 0}
#stage{display:flex;gap:14px;width:min(1240px,100%);flex-wrap:wrap;justify-content:center}
#cv{width:min(960px,100%);aspect-ratio:16/9;border-radius:20px;border:3px solid var(--a);box-shadow:0 0 40px #000a;background:#000}
#ros{width:230px;max-height:540px;overflow:auto;background:#0007;border:1px solid #fff3;border-radius:16px;padding:12px}
#ros div{padding:5px 8px;border-radius:8px;font-size:14px;margin:3px 0;background:#fff1}
#ctl{display:flex;gap:10px;margin-top:14px;flex-wrap:wrap;justify-content:center}
#ov{position:fixed;inset:0;background:#000b;display:none;align-items:center;justify-content:center;z-index:50}
#ov.on{display:flex}
#bx{background:#1a1208;border:2px solid var(--a);border-radius:20px;padding:24px;display:flex;flex-direction:column;gap:12px;min-width:270px}
#toast{position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:#c22;padding:10px 22px;border-radius:30px;z-index:60;display:none}
</style></head><body>
<div id="bar"></div><div id="tab"></div>
<section id="v0" class="on"><div class="hi">สวัสดี</div><h1 id="t0"></h1><button class="btn" id="go">เข้าสู่ระบบ</button></section>
<section id="v1"><h2 id="t1" style="font-size:34px"></h2><div id="menu"></div></section>
<section id="v2"><div style="display:flex;gap:12px;align-items:center;margin-bottom:10px"><button class="btn s" id="back">⬅ เมนู</button><h2 id="t2"></h2></div>
<div id="stage"><canvas id="cv" width="960" height="540"></canvas><div id="ros"></div></div><div id="ctl"></div></section>
<div id="ov"><div id="bx"></div></div><div id="toast"></div>
<script>
const $=s=>document.querySelector(s),cv=$('#cv'),g=cv.getContext('2d'),W=960,H=540;
const api=(u,b)=>fetch(u,b?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}:{}).then(r=>r.json());
const TH={gold:['ทอง','#f5c542','#3b2a05','#120b01','#ffcf4a'],red:['แดง','#ff4d4d','#4a0a0a','#160303','#ff2a2a'],black:['ดำ','#bbb','#1c1c1c','#050505','#000'],white:['ขาว','#fff','#5a6070','#262a35','#fff'],saffron:['ส้มจีวร','#ff8a1f','#4a2205','#150a02','#ff8a1f'],green:['เขียว','#4fd18b','#0b3a26','#03140d','#2fd27a'],blue:['ฟ้า','#5aa8ff','#0b2748','#030c18','#3d8bff'],purple:['ม่วง','#b57bff','#2c1450','#0d0618','#9b5cff'],pink:['ชมพู','#ff7eb6','#4a1230','#16040e','#ff6aa8'],night:['ราตรี','#8fa8ff','#0c1330','#02050f','#3050b0'],dusk:['พลบค่ำ','#ff9a5a','#3d1f3a','#120714','#ff7a40']};
const SCN=['','พระอุโบสถ','ถวายสังฆทาน','เผาศพ (เมรุ)','ลอยกระทง'],IC=['','🛕','🪷','🔥','🏮'];
const BT={1:[['🙏 คนเข้าโบสถ์','enter','n'],['🕯️ จุดธูปจุดเทียน','light','p'],['🚪 ออกโบสถ์','exit','p']],2:[['🧘 คนเข้าศาลา','enter','n'],['🪣 ถวายสังฆทาน','give','p'],['🚪 ออกศาลา','exit','p']],3:[['🪑 คนเข้าเก้าอี้','enter','n'],['🌼 วางดอกไม้จันทน์','flower','p'],['🏠 คนกลับบ้าน','home','p']],4:[['🏮 ซื้อกระทงและไปลอย','loy','n']]};
let me=false,ST={p:{1:{},2:{},3:{},4:{}},themes:{},title:'',lit:0},lastId=-1,sc=0,chars=[],T=0,gifts=0,flw=0,krats=[],lit=0,sig='',tint='#fff';
const show=v=>{document.querySelectorAll('section').forEach((s,i)=>s.classList.toggle('on',i==v))};
function toast(m){const t=$('#toast');t.textContent=m;t.style.display='block';setTimeout(()=>t.style.display='none',2200)}
function ask(title,kind,ok){const names=Object.keys(ST.p[sc]);$('#bx').innerHTML=`<h2>${title}</h2>`+(kind=='n'?'<input id=q maxlength=20 placeholder="ชื่อตัวละคร" autofocus>':`<select id=q>${names.map(n=>`<option>${n}</option>`).join('')}</select>`)+'<div style="display:flex;gap:8px;justify-content:center"><button class="btn s" id=ok>ตกลง</button><button class="btn s" id=no style="background:#555;color:#fff">ยกเลิก</button></div>';
 if(kind!='n'&&!names.length){toast('ยังไม่มีรายชื่อ ให้เพิ่มคนก่อน');return}
 $('#ov').classList.add('on');const q=$('#q');q.focus();const go=()=>{const v=q.value.trim();if(!v)return;$('#ov').classList.remove('on');ok(v)};
 $('#ok').onclick=go;q.onkeydown=e=>e.key=='Enter'&&go();$('#no').onclick=()=>$('#ov').classList.remove('on')}
// ---------- แถบแอดมิน ----------
function bar(){const b=$('#bar');
 if(!me)b.innerHTML='<b style="color:var(--a)">เข้าสู่ระบบหลังบ้าน</b><input id=u placeholder="ชื่อผู้ใช้"><input id=pw type=password placeholder="รหัสผ่าน"><button class="btn s" id=li>เข้าสู่ระบบ</button>';
 else b.innerHTML=`<b style="color:var(--a)">⚙️ ผู้ดูแล</b><input id=ti value="${ST.title}" maxlength=40>`+[1,2,3,4].map(i=>`<label style="font-size:13px">${IC[i]}<select id=th${i}>${Object.entries(TH).map(([k,v])=>`<option value=${k} ${ST.themes[i]==k?'selected':''}>${v[0]}</option>`).join('')}</select></label>`).join('')+'<button class="btn s" id=sv>บันทึก</button><button class="btn s" id=lo style="background:#777;color:#fff">ออกจากระบบ</button>';
 document.documentElement.style.setProperty('--bh',b.offsetHeight+'px');
 if(!me){$('#li').onclick=async()=>{const r=await api('/api/login',{u:$('#u').value,p:$('#pw').value});if(r.ok){me=true;bar();ctl()}else toast(r.msg)}}
 else{$('#sv').onclick=async()=>{await api('/api/settings',{title:$('#ti').value,themes:{1:$('#th1').value,2:$('#th2').value,3:$('#th3').value,4:$('#th4').value}});toast('บันทึกแล้ว ✔')};
  $('#lo').onclick=async()=>{await api('/api/logout',{});me=false;bar();ctl()}}}
$('#tab').onclick=()=>{bar();$('#bar').classList.toggle('on')};
function ctl(){$('#ctl').innerHTML=me&&sc?BT[sc].map((b,i)=>`<button class="btn" data-i=${i}>${b[0]}</button>`).join(''):'';
 $('#ctl').querySelectorAll('button').forEach(el=>el.onclick=()=>{const b=BT[sc][el.dataset.i];ask(b[0],b[2],async n=>{const r=await api('/api/act',{scene:sc,act:b[1],name:n});if(!r.ok)toast(r.msg)})})}
$('#go').onclick=()=>show(1);$('#back').onclick=()=>{sc=0;show(1);ctl()};
$('#menu').innerHTML=[1,2,3,4].map(i=>`<div class=card data-i=${i}><b>${IC[i]}</b><span>${SCN[i]}</span></div>`).join('');
document.querySelectorAll('.card').forEach(c=>c.onclick=()=>{sc=+c.dataset.i;$('#t2').textContent=IC[sc]+' '+SCN[sc];show(2);theme();build();ctl();roster(true)});
function theme(){const t=TH[ST.themes[sc||1]]||TH.gold,r=document.documentElement.style;r.setProperty('--a',t[1]);r.setProperty('--b1',t[2]);r.setProperty('--b2',t[3]);tint=t[4]}
function roster(f){const P=ST.p[sc]||{},s=JSON.stringify(P);if(!f&&s==sig)return;sig=s;const k=Object.keys(P);$('#ros').innerHTML=`<h2 style="font-size:18px">👥 รายชื่อ (${k.length})</h2>`+k.map((n,i)=>`<div>${i+1}. ${n}${P[n].seat>=0?` <small style="opacity:.6">ที่ ${P[n].seat+1}</small>`:''}</div>`).join('')}
// ---------- ตัวละคร ----------
const A={rest:[.1,.15,-.1,.15],lap:[.4,1.4,.5,1.4],wai:[.5,2.6,.5,2.6],carry:[.7,1.4,.7,1.4],raise:[2.5,3,2.5,3],fwd:[1.2,1.57,1.3,1.57],put:[1.4,1.6,1.4,1.6],reach:[1,1.9,1,1.9],tap:[1.5,1.57,0,.2]},LG={stand:[0,0,0,0],sit:[1.45,-1.3,1.5,1.6],kneel:[1.5,-1.4,1.5,-1.4]};
const pz=s=>{const[a,l,n]=s.split('/');return[+n,...A[a],...LG[l],l=='stand'?0:26]};
const hs=s=>[...s].reduce((a,c)=>(a*31+c.charCodeAt(0))>>>0,7);
function mk(n,x,y,o={}){const h=hs(n),base=o.base||'rest/stand/0',c={n,x,y,dir:1,ph:0,base,tgt:base,cur:pz(base),q:[],w:0,say:null,sayT:0,h:null,mv:0,shirt:`hsl(${h%360},65%,55%)`,pants:`hsl(${(h*7)%360},40%,28%)`,skin:['#f3c9a0','#e0ac80','#c68a5c'][h%3],hair:['#2a1a10','#111','#5a3a1a'][h%3],...o};chars.push(c);return c}
function upd(c,dt){if(c.sayT>0&&(c.sayT-=dt)<=0)c.say=null;c.mv=0;if(c.w>0)c.w-=dt;
 else for(let i=0;i<9&&c.q.length&&c.w<=0;i++){const s=c.q[0],k=s[0];
  if(k=='walk'){const dx=s[1]-c.x,dy=s[2]-c.y,d=Math.hypot(dx,dy),sp=(s[3]||100)*dt;if(d<=sp){c.x=s[1];c.y=s[2];c.q.shift()}else{c.x+=dx/d*sp;c.y+=dy/d*sp;if(Math.abs(dx)>1)c.dir=dx>0?1:-1;c.ph+=sp*.1;c.mv=1;break}}
  else{c.q.shift();if(k=='pose'){c.tgt=s[1];c.w=s[2]}else if(k=='say'){c.say=s[1];c.sayT=s[2]}else if(k=='wait')c.w=s[1];else if(k=='do')s[1](c);else if(k=='hold')c.h=s[1]}}
 if(!c.q.length&&c.w<=0&&!c.mv)c.tgt=c.base}
const dsc=y=>Math.max(.5,Math.min(1.1,.55+.5*(y-200)/340))*(sc==1?.8:1);
function seg(x,y,a,l){return[x+Math.sin(a)*l,y+Math.cos(a)*l]}
function ln(a,b,w,col){g.strokeStyle=col;g.lineWidth=w;g.lineCap='round';g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.stroke()}
function drawC(c){const s=dsc(c.y);let tg=pz(c.tgt);if(c.mv){const w=Math.sin(c.ph);tg=[.06,-w*.6,.3,w*.6,.3,w*.6,w*.6-Math.max(0,-w)*.7,-w*.6,-w*.6-Math.max(0,w)*.7,0]}
 const p=c.cur;for(let i=0;i<10;i++)p[i]+=(tg[i]-p[i])*(c.mv?.3:.14);
 const robe=c.monk,sh=robe?'#e8761a':c.shirt,pn=robe?'#d9660f':c.pants,hipH=32-p[9],lean=p[0]+Math.sin(T*2+c.ph)*.015,hip=[0,-hipH],top=[hip[0]+Math.sin(lean)*26,hip[1]-Math.cos(lean)*26];
 g.save();g.translate(c.x,c.y);g.scale(c.dir*s,s);g.fillStyle='#0004';g.beginPath();g.ellipse(0,0,18,5,0,0,7);g.fill();
 const leg=(t,sa,col)=>{const k=seg(hip[0],hip[1],t,16),f=seg(k[0],k[1],sa,16);ln(hip,k,8,col);ln(k,f,7,col);g.fillStyle='#222';g.beginPath();g.arc(f[0]+2,f[1],4,0,7);g.fill()};
 const sd=[top[0],top[1]+4],arm=(a,f,col)=>{const e=seg(sd[0],sd[1],a,13),h=seg(e[0],e[1],f,12);ln(sd,e,6,col);ln(e,h,5,c.skin);return h};
 leg(p[7],p[8],pn);arm(p[3],p[4],sh);ln(hip,top,13,sh);if(robe)ln([hip[0],hip[1]],[top[0]-3,top[1]],15,'#e8761a');
 leg(p[5],p[6],pn);const hd=arm(p[1],p[2],sh);
 const hc=[top[0]+Math.sin(lean)*10,top[1]-Math.cos(lean)*10];g.fillStyle=c.skin;g.beginPath();g.arc(hc[0],hc[1],9,0,7);g.fill();
 if(!robe){g.fillStyle=c.hair;g.beginPath();g.arc(hc[0]-1,hc[1]-1,9.5,Math.PI*.9,Math.PI*2.1);g.fill()}
 g.fillStyle='#222';g.beginPath();g.arc(hc[0]+4,hc[1],1.4,0,7);g.fill();
 if(c.h){g.save();g.translate(hd[0],hd[1]);g.scale(c.dir,1);if(c.h=='sang'){g.fillStyle='#ffd23a';g.fillRect(-9,-8,18,14);g.fillStyle='#e33';g.fillRect(-10,-11,20,4);g.fillRect(-2,-8,4,14)}else{g.font='18px serif';g.textAlign='center';g.fillText(c.h=='flow'?'💐':'🪷',0,4)}g.restore()}
 g.restore();
 const ty=c.y-70*s-(Math.cos(p[0])<.5?-26*s:0);g.font='500 12px Mitr';g.textAlign='center';const tw=g.measureText(c.n).width+12;g.fillStyle='#000a';g.beginPath();g.roundRect(c.x-tw/2,ty-13,tw,17,8);g.fill();g.fillStyle='#fff';g.fillText(c.n,c.x,ty)
 if(c.say){g.font='500 14px Mitr';const w=g.measureText(c.say).width+18,y=ty-22;g.fillStyle='#fffffff0';g.beginPath();g.roundRect(c.x-w/2,y-18,w,26,10);g.fill();g.beginPath();g.moveTo(c.x-5,y+8);g.lineTo(c.x,y+15);g.lineTo(c.x+5,y+8);g.fill();g.fillStyle='#222';g.fillText(c.say,c.x,y)}}
// ---------- ฉาก ----------
const lg=(y0,y1,a,b)=>{const q=g.createLinearGradient(0,y0,0,y1);q.addColorStop(0,a);q.addColorStop(1,b);return q};
const R=(x,y,w,h,f)=>{g.fillStyle=f;g.fillRect(x,y,w,h)},poly=(pts,f)=>{g.fillStyle=f;g.beginPath();pts.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));g.fill()};
const E=(t,x,y,sz)=>{g.font=sz+'px serif';g.textAlign='center';g.fillText(t,x,y)};
const seat=i=>sc==1?[i%20<10?100+(i%20)*34:554+(i%20-10)*34,355+Math.floor(i/20)*28]:[230+i*58,440];
function flame(x,y){const f=Math.sin(T*14+x)*2;g.fillStyle='#ffb02e';g.beginPath();g.ellipse(x,y-6,3,7+f/2,0,0,7);g.fill();g.fillStyle='#fff3a0';g.beginPath();g.ellipse(x,y-4,1.5,3.5,0,0,7);g.fill();const r=g.createRadialGradient(x,y-6,0,x,y-6,22);r.addColorStop(0,'#ffcf5a55');r.addColorStop(1,'#0000');g.fillStyle=r;g.fillRect(x-22,y-28,44,44)}
function bg1(){R(0,0,W,300,lg(0,300,'#5a2410','#c98a3a'));
 [40,740].forEach(x=>{R(x,60,180,170,'#e9c46a');R(x+8,68,164,154,lg(68,222,'#1d4e89','#0b2447'));g.fillStyle='#f4d35e';g.beginPath();g.arc(x+90,130,26,0,7);g.fill();R(x+25,170,130,8,'#e76f51');R(x+45,185,90,8,'#2a9d8f')});
 R(0,300,W,240,lg(300,540,'#8a5a2b','#3a2410'));for(let i=0;i<14;i++){g.strokeStyle='#0003';g.beginPath();g.moveTo(480+(i-7)*18,300);g.lineTo(480+(i-7)*90,540);g.stroke()}
 poly([[445,300],[515,300],[570,540],[390,540]],'#9b1c1c');R(0,0,40,540,'#7a2e12');R(920,0,40,540,'#7a2e12');
 const r=g.createRadialGradient(480,170,10,480,170,170);r.addColorStop(0,'#ffe58a99');r.addColorStop(1,'#0000');g.fillStyle=r;g.fillRect(300,0,360,340);
 R(380,270,200,30,'#d4a017');R(400,250,160,22,'#f2c14e');poly([[420,250],[540,250],[560,170],[400,170]],'#e8b923');g.fillStyle='#f4c430';g.beginPath();g.arc(480,140,30,0,7);g.fill();poly([[470,112],[480,85],[490,112]],'#ffd75e');R(440,170,80,24,'#e8b923');
 g.strokeStyle='#fff7';g.lineWidth=3;g.beginPath();g.arc(480,140,52,0,7);g.stroke();E('☸️',480,244,18);
 R(255,285,110,12,'#6b3b12');R(600,285,110,12,'#6b3b12');for(let i=0;i<12;i++){const x=262+i*9;R(x,277,4,10,'#fff');if(i<lit)flame(x+2,277)}
 for(let i=0;i<9;i++){R(612+i*11,262,2,26,'#7a3b10');g.fillStyle='#ff5a1f';g.fillRect(612+i*11,260,2,3)}
 g.fillStyle='#ffe8a0';g.font='13px Mitr';g.textAlign='center';g.fillText('รางเทียน',310,314);g.fillText('รางธูป',655,314);
 const q=g.createLinearGradient(0,500,0,540);q.addColorStop(0,'#0000');q.addColorStop(1,'#ffe9a066');R(380,500,200,40,q)}
function bg2(){R(0,0,W,300,lg(0,300,'#87c7ef','#f4e7c0'));poly([[0,150],[480,10],[960,150]],'#8b1e1e');poly([[0,150],[480,25],[960,150],[960,165],[0,165]],'#c0392b');R(0,160,W,8,'#f2c14e');
 [60,330,630,900].forEach(x=>R(x,165,26,170,lg(165,335,'#b88a4a','#6b4a1d')));
 R(0,330,W,210,lg(330,540,'#e9dcc0','#b49a6c'));for(let i=0;i<10;i++){g.strokeStyle='#0002';g.beginPath();g.moveTo(0,330+i*22);g.lineTo(W,330+i*22);g.stroke()}
 R(680,300,250,34,'#7a1f1f');R(690,296,230,8,'#f2c14e');
 R(70,380,100,40,'#8a5a2b');for(let i=0;i<3;i++){g.save();g.translate(95+i*28,375);g.fillStyle='#ffd23a';g.fillRect(-9,-8,18,14);g.fillStyle='#e33';g.fillRect(-10,-11,20,4);g.restore()}
 g.fillStyle='#fff';g.font='14px Mitr';g.textAlign='center';g.fillText('สังฆทาน',120,445);
 for(let i=0;i<8;i++){const[x,y]=seat(i);R(x-14,y-2,28,8,'#6b3b12')}
 for(let i=0;i<gifts;i++){g.save();g.translate(715+(i%4)*24,395+Math.floor(i/4)*14);g.fillStyle='#ffd23a';g.fillRect(-9,-8,18,14);g.fillStyle='#e33';g.fillRect(-10,-11,20,4);g.restore()}}
function bg3(){R(0,0,W,300,lg(0,300,'#26163d','#f08a4b'));g.fillStyle='#ffe9b0';g.beginPath();g.arc(120,90,28,0,7);g.fill();
 R(0,300,W,240,lg(300,540,'#6d6a68','#33312f'));poly([[430,300],[530,300],[640,540],[320,540]],'#a09a92');for(let i=1;i<9;i++){g.strokeStyle='#0004';g.beginPath();g.moveTo(430-i*12,300+i*26);g.lineTo(530+i*12,300+i*26);g.stroke()}
 R(300,280,360,24,'#cfc8bc');R(330,150,300,135,'#f3ece0');[350,590].forEach(x=>R(x,150,22,135,'#d8cfbf'));
 for(let i=0;i<3;i++){poly([[300+i*40,150-i*38],[660-i*40,150-i*38],[620-i*40,112-i*38],[340+i*40,112-i*38]],i%2?'#f2c14e':'#c0392b')}
 poly([[470,40],[490,40],[480,0]],'#ffd75e');R(477,10,6,50,'#f2c14e');
 R(430,200,100,85,'#120808');const f=g.createRadialGradient(480,260,5,480,260,70);f.addColorStop(0,`rgba(255,${120+Math.sin(T*9)*30},30,.85)`);f.addColorStop(1,'#0000');g.fillStyle=f;g.fillRect(410,180,140,120);
 for(let i=0;i<flw&&i<14;i++)E('🌼',444+(i%7)*12,296-Math.floor(i/7)*10,14)}
function bg4(){R(0,0,W,380,lg(0,380,'#050b24','#1b2a5e'));for(let i=0;i<60;i++){g.fillStyle=`rgba(255,255,255,${.4+.4*Math.sin(T*2+i)})`;g.fillRect((i*137)%W,(i*53)%250,2,2)}
 g.fillStyle='#fff6c8';g.beginPath();g.arc(800,80,34,0,7);g.fill();
 for(let i=0;i<9;i++){const x=(i*113+Math.sin(T*.5+i)*20)%W,y=300-((T*14+i*70)%300);E('🏮',x,y,22)}
 R(0,250,W,130,'#1d3a24');R(20,225,190,20,'#c0392b');for(let i=0;i<8;i++)R(20+i*24,225,12,20,'#fff');R(40,240,150,100,'#6b3b12');for(let i=0;i<6;i++)E('🪷',62+i*24,300,20);g.fillStyle='#ffe8a0';g.font='13px Mitr';g.textAlign='center';g.fillText('ร้านกระทง',115,330);
 R(30,255,0,0,'#000');R(235,250,76,110,'#2a6f9e');R(245,262,56,26,'#111');g.fillStyle='#7cf';g.font='11px Mitr';g.fillText('หยอดเหรียญ',273,279);R(262,305,22,6,'#000');
 R(0,380,W,160,lg(380,540,'#0d4d6b','#04202e'));for(let i=0;i<10;i++){g.strokeStyle=`rgba(255,255,255,${.12+.08*Math.sin(T+i)})`;g.beginPath();g.ellipse(100+i*90,400+(i%4)*35,60,5,0,0,7);g.stroke()}
 krats.forEach(k=>{k.x+=k.v*.016;const y=k.y+Math.sin(T*2+k.x*.03)*3,r=g.createRadialGradient(k.x,y,0,k.x,y,30);r.addColorStop(0,'#ffcf6a99');r.addColorStop(1,'#0000');g.fillStyle=r;g.fillRect(k.x-30,y-30,60,60);E('🪷',k.x,y+6,22);flame(k.x,y-6)});krats=krats.filter(k=>k.x<W+40).slice(-45)}
function shine(){if(sc==3||sc==4||sc==1){}g.globalCompositeOperation='soft-light';g.globalAlpha=.3;g.fillStyle=tint;g.fillRect(0,0,W,H);g.globalAlpha=1;g.globalCompositeOperation='source-over'}
// ---------- เหตุการณ์ ----------
const bow=k=>{const a=[['pose','wai/stand/.05',.6]];for(let i=0;i<k;i++)a.push(['pose','wai/kneel/.05',.7],['pose','fwd/kneel/1.3',.9],['pose','wai/kneel/.05',.5]);a.push(['pose','rest/stand/0',.3]);return a};
const bye=(x,y)=>[['do',c=>c.base='rest/stand/0'],['pose','rest/stand/0',.5],['walk',x,y],['walk',x,590],['do',c=>c.dead=1]];
const SIT=['do',c=>c.base='lap/sit/0'];
function onEv(e){if(e.sc!=sc)return;const n=e.n,c0=chars.find(c=>c.n==n),a=e.a,Q=(c,...s)=>c.q.push(...s),sp=ST.p[sc][n];
 if(sc==1){
  if(a=='enter'){const c=mk(n,480,590),[sx,sy]=seat(e.seat);Q(c,['walk',480,335],...bow(3),['walk',480,sy],['walk',sx,sy],SIT)}
  if(a=='light'&&c0&&sp){const[sx,sy]=seat(sp.seat);Q(c0,['do',c=>c.base='rest/stand/0'],['pose','rest/stand/0',.6],['walk',480,c0.y],['walk',480,335],['walk',330,332],['pose','put/stand/.15',1.1],['do',()=>lit=Math.min(lit+1,12)],['say','🕯️ จุดธูปเทียน',2],['walk',480,328],...bow(3),['walk',480,sy],['walk',sx,sy],SIT)}
  if(a=='exit'&&c0)Q(c0,...bye(480,c0.y))}
 if(sc==2){
  if(a=='enter'){const[sx,sy]=seat(e.seat),c=mk(n,sx,590);Q(c,['walk',sx,sy],SIT)}
  if(a=='give'&&c0&&sp){const[sx,sy]=seat(sp.seat),L=['อิมานิ มะยัง ภันเต','สังฆะทานานิ ภิกขุสังฆัสสะ','โอโณชะยามะ','สาธุ โน ภันเต','ภิกขุสังโฆ อิมานิ สังฆะทานานิ','ปะฏิคคัณหาตุ','อัมหากัง ทีฆะรัตตัง','หิตายะ สุขายะ'],st=[['do',c=>c.base='rest/stand/0'],['pose','rest/stand/0',.6],['walk',sx,500],['walk',130,420],['hold','sang'],['pose','carry/stand/.05',.5],['walk',680,380],['walk',680,352],['pose','carry/kneel/0',.9]];
   L.forEach(t=>st.push(['say',t,2.7],['wait',2.8]));st.push(['pose','raise/kneel/0',1.4],['hold',null],['do',()=>{gifts=Math.min(gifts+1,8);const m=chars.find(c=>c.monk);if(m){m.say='สาธุ ขออนุโมทนา 🙏';m.sayT=3}}],['pose','wai/kneel/.05',1.6],['pose','rest/stand/0',.4],['walk',sx,500],['walk',sx,sy],SIT);Q(c0,...st)}
  if(a=='exit'&&c0)Q(c0,...bye(c0.x,c0.y))}
 if(sc==3){if(a=='flower'){const c=mk(n,200,590);Q(c,['hold','flow'],['walk',480,540],['walk',480,330,75],['walk',480,314],['pose','put/stand/.2',1],['hold',null],['do',()=>flw++],['pose','wai/stand/.05',1.4],['walk',480,540],['walk',700,600],['do',c=>c.dead=1])}
  else toast(a=='enter'?n+' นั่งรอที่เก้าอี้ด้านล่าง':n+' กลับบ้านแล้ว')}
 if(sc==4&&a=='loy'){const c=mk(n,-50,352);Q(c,['walk',65,352],['pose','tap/stand/.1',.35],['pose','tap/stand/.05',.35],['pose','tap/stand/.1',.35],['say','🪙 หยอดเหรียญ',1.2],['walk',215,352],['pose','reach/stand/.3',.6],['hold','krat'],['pose','carry/stand/0',.3],['walk',520,368],['pose','reach/kneel/.6',.9],['do',c=>{krats.push({x:c.x+18,y:400,v:10+Math.random()*8});c.h=null}],['say',e.wish,3.8],['pose','wai/kneel/.1',3.8],['pose','rest/stand/0',.3],['walk',1010,352],['do',c=>c.dead=1])}}
function build(){chars=[];krats=[];gifts=0;flw=0;if(sc==1||sc==2)for(const n in ST.p[sc]){const[x,y]=seat(ST.p[sc][n].seat);mk(n,x,y,{base:'lap/sit/0'})}
 if(sc==2){gifts=0;mk('พระ',800,332,{monk:1,dir:-1,base:'wai/sit/0'})}}
async function tick(){try{const r=await api('/api/poll?since='+lastId);ST=r;$('#t0').textContent=$('#t1').textContent=r.title;document.title=r.title;lit=Math.max(lit,r.lit);
 if(lastId<0){lastId=r.id}else{r.ev.forEach(e=>{lastId=Math.max(lastId,e.id);onEv(e)})}
 if(sc){theme();roster()}}catch(x){}setTimeout(tick,450)}
let lt=0;function loop(t){const dt=Math.min(.05,(t-lt)/1000||0);lt=t;T+=dt;
 if(sc){g.clearRect(0,0,W,H);[0,bg1,bg2,bg3,bg4][sc]();chars=chars.filter(c=>!c.dead);chars.forEach(c=>upd(c,dt));chars.sort((a,b)=>a.y-b.y).forEach(drawC);shine()}requestAnimationFrame(loop)}
api('/api/me').then(r=>{me=r.a;bar()});tick();requestAnimationFrame(loop);
</script></body></html>'''

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, threaded=True)
