import os,time,math,threading,sqlite3,datetime,statistics
from collections import deque
import requests
from flask import Flask,jsonify,render_template_string
app=Flask(__name__)
BASE='https://external-api.kalshi.com/trade-api/v2'
CB='https://api.exchange.coinbase.com/products/BTC-USD'
lock=threading.Lock(); state={}; history=deque(maxlen=600); flows=deque(maxlen=9000); seen=set(); previous=None; rounds={}; candles=[]
DB=os.getenv('TITAN_DB','titan_x.sqlite3')
def db(sql,args=(),fetch=False):
    with sqlite3.connect(DB,timeout=10) as c:
        cur=c.execute(sql,args); return cur.fetchall() if fetch else None
db('CREATE TABLE IF NOT EXISTS signals (ticker TEXT PRIMARY KEY, side TEXT, time REAL, score REAL, result TEXT)')
def get(url,params=None):
    r=requests.get(url,params=params,timeout=7,headers={'User-Agent':'TITAN-X/1.0'});r.raise_for_status();return r.json()
def ts(s): return datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
def num(x):
    try: return float(x)
    except (ValueError,TypeError): return None
def quote(m,k):
    v=num(m.get(k+'_dollars')); return v*100 if v is not None else num(m.get(k))
def market_loop():
    while True:
        try:
            now=time.time(); ms=get(BASE+'/markets',{'series_ticker':'KXBTC15M','status':'open','limit':100}).get('markets',[])
            valid=[m for m in ms if ts(m['open_time'])<=now<ts(m['close_time'])];m=min(valid,key=lambda x:ts(x['close_time'])) if valid else None
            with lock: state.update(market=m,market_at=time.time(),market_error=None)
            for ticker, in db('SELECT ticker FROM signals WHERE result IS NULL',fetch=True):
                if m and ticker==m['ticker']: continue
                try:
                    result=get(BASE+'/markets/'+ticker)['market'].get('result')
                    if result in ('yes','no'): db('UPDATE signals SET result=? WHERE ticker=?',(result,ticker))
                except Exception: pass
        except Exception as e:
            with lock: state['market_error']=str(e)
        time.sleep(3)
def candle_loop():
    global candles
    while True:
        try:
            c=get(CB+'/candles',{'granularity':60}); c=sorted(c,key=lambda x:x[0])[-60:]
            with lock: candles=c
        except Exception: pass
        time.sleep(20)
def feed_loop():
    global previous
    while True:
        try:
            book=get(CB+'/book',{'level':2});trades=get(CB+'/trades',{'limit':100}); now=time.time()
            bids=[(float(x[0]),float(x[1])) for x in book['bids'][:30]];asks=[(float(x[0]),float(x[1])) for x in book['asks'][:30]]
            mid=(bids[0][0]+asks[0][0])/2; bp=sum(p*q for p,q in bids);ap=sum(p*q for p,q in asks);imb=(bp-ap)/max(bp+ap,1)
            b,a=bids[0],asks[0];micro=(a[0]*b[1]+b[0]*a[1])/max(a[1]+b[1],1e-10); mp=(micro-mid)/max(a[0]-b[0],.01)*2
            ofi=0
            if previous:
                pb,pa=previous;ofi=(b[1] if b[0]>=pb[0] else 0)-(pb[1] if b[0]<=pb[0] else 0)-(a[1] if a[0]<=pa[0] else 0)+(pa[1] if a[0]>=pa[0] else 0)
                ofi=math.tanh(ofi/max(b[1]+a[1],.01))
            previous=(b,a)
            for t in reversed(trades):
                tid=t['trade_id']; stamp=ts(t['time'])
                if tid not in seen and stamp>=now-120:
                    seen.add(tid);flows.append((stamp,float(t['price'])*float(t['size'])*(1 if t['side']=='sell' else -1)))
            if len(seen)>30000: seen.clear(); seen.update(t['trade_id'] for t in trades)
            while flows and flows[0][0]<now-120: flows.popleft()
            vals=[v for t,v in flows if t>=now-60];buy=sum(max(v,0) for v in vals);sell=sum(max(-v,0) for v in vals); delta=(buy-sell)/max(buy+sell,1)
            history.append((now,mid,ofi)); old=next((p for t,p,o in history if t>=now-45),mid);moment=math.tanh((mid-old)/max(mid*.0005,1)); ofiavg=statistics.mean([o for t,p,o in history if t>=now-20])
            score=.30*imb+.32*delta+.16*mp+.12*ofiavg+.10*moment
            with lock:
                state.update(price=mid,feed_at=now,feed_error=None,buy=buy,sell=sell,imb=imb,score=score,bids=bids,asks=asks,momentum=moment,flow=buy-sell,ready=len(history)>=12,flow_count=len(vals),volatility=statistics.pstdev([p for t,p,o in history if t>=now-60]))
        except Exception as e:
            with lock: state['feed_error']=str(e)
        time.sleep(2)
@app.route('/api/state')
def api():
    with lock: s=dict(state); c=list(candles)
    now=time.time();m=s.pop('market',None);fresh=not s.get('feed_error') and now-s.get('feed_at',0)<10; mf=not s.get('market_error') and now-s.get('market_at',0)<12
    target=num(m.get('floor_strike')) if m else None; remaining=max(0,ts(m['close_time'])-now) if m else 0; ticker=m.get('ticker') if m else None
    valid=bool(fresh and mf and m and remaining>0 and target is not None and s.get('ready') and s.get('flow_count',0)>=10)
    signal='—'; score=None
    if valid:
        raw=s['score']; distance=(s['price']-target)/max(s['price']*.001,1); score=max(-1,min(1,.8*raw+.2*math.tanh(distance)))
        if abs(score)>=.24:
            side='yes' if score>0 else 'no'
            db('INSERT OR IGNORE INTO signals VALUES (?,?,?,?,NULL)',(ticker,side,now,score))
        rows=db('SELECT side,score FROM signals WHERE ticker=?',(ticker,),True)
        if rows: signal='UP' if rows[0][0]=='yes' else 'DOWN'
        else: signal='ANALIZANDO'
    rows=db('SELECT side,result FROM signals WHERE result IS NOT NULL',fetch=True);wins=sum(a==b for a,b in rows)
    return jsonify(price=s.get('price') if fresh else None,target=target if mf else None,remaining=remaining if mf else None,ticker=ticker if mf else None,yes=quote(m,'yes_ask') if m and mf else None,no=quote(m,'no_ask') if m and mf else None,score=score,signal=signal,feed_ok=fresh,market_ok=mf,ready=valid,buy=s.get('buy') if fresh else None,sell=s.get('sell') if fresh else None,imb=s.get('imb') if fresh else None,flow=s.get('flow') if fresh else None,bids=s.get('bids',[]) if fresh else [],asks=s.get('asks',[]) if fresh else [],volatility=s.get('volatility') if fresh else None,momentum=s.get('momentum') if fresh else None,candles=c,settled=len(rows),wins=wins)
@app.route('/')
def index(): return render_template_string(HTML)
HTML=r'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TITAN X</title><style>
*{box-sizing:border-box}body{margin:0;background:#080d0f;color:#ecf4f1;font-family:Arial,sans-serif;font-variant-numeric:tabular-nums}main{max-width:550px;margin:auto;padding:16px}.panel{position:relative;overflow:hidden;background:linear-gradient(140deg,#172222,#0d1517 75%);border:1px solid #293c37;border-radius:15px;padding:15px;margin-top:11px;animation:enter .7s both}.small{color:#849e95;font-size:10px;letter-spacing:1.5px}.green{color:#56f3aa}.red{color:#ef7177}.flex{display:flex;align-items:center;justify-content:space-between;gap:8px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:9px}.num{font-size:25px;font-weight:700;margin-top:6px;letter-spacing:-1px}.dot{display:inline-block;background:#51ffac;width:6px;height:6px;border-radius:50%;box-shadow:0 0 12px #51ffac;animation:pulse 1.3s infinite}.bar{background:#4df1a0;border-radius:2px;flex:1;box-shadow:0 0 7px #4df1a040}.sweep{transform-origin:75px 75px;animation:spin 5s linear infinite}.needle{transform-origin:180px 143px;transition:transform .8s}.orbit{transform-origin:50px 50px;animation:spin 3s linear infinite}.shine{position:absolute;top:0;height:1px;width:60%;background:linear-gradient(90deg,transparent,#85ffbc,transparent);animation:shine 4s infinite}.nav{display:flex;justify-content:space-around;text-align:center;font-size:10px;color:#839a92;padding:20px 0}svg{display:block}button{background:#14241e;color:#b9e8d2;border:1px solid #345345;border-radius:7px;padding:7px;cursor:pointer}button.active{background:#27543d;color:#56f3aa}@keyframes shine{from{left:-60%}to{left:100%}}@keyframes pulse{50%{opacity:.45}}@keyframes spin{to{transform:rotate(360deg)}}@keyframes enter{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:translateY(0)}}
</style></head><body><main>
<div class="flex"><div class="flex"><svg viewBox="0 0 58 62" width="48"><path d="M29 2L55 16V45L29 60L3 45V16Z" fill="#112920" stroke="#54d99b"/><path d="M12 19L29 12L46 19L29 44Z M17 24L29 30L41 24M29 30V49" fill="none" stroke="#a7ffd2" stroke-width="2"/></svg><div><div style="font-size:25px;font-weight:900;letter-spacing:5px">TITAN<span class="green"> X</span></div><div class="small">MARKET INTELLIGENCE</div></div></div><div class="small" id="status">CONECTANDO</div></div>
<div class="panel"><div class="shine"></div><div class="small">BITCOIN INDEX · COINBASE</div><div class="num" style="font-size:34px" id="price">—</div></div>
<div class="panel" style="text-align:center"><div class="shine"></div><div class="flex"><div class="small">DIRECTIONAL ENGINE</div><div class="small" id="engine">INICIANDO</div></div><svg viewBox="0 0 360 233" style="width:100%;max-width:360px;margin:auto"><defs><linearGradient id="g"><stop stop-color="#d75c4e"/><stop offset=".36" stop-color="#e4b879"/><stop offset=".54" stop-color="#d5d9c3"/><stop offset="1" stop-color="#50eaa2"/></linearGradient><radialGradient id="halo"><stop stop-color="#54e5a3" stop-opacity=".18"/><stop offset="1" stop-color="#54e5a3" stop-opacity="0"/></radialGradient></defs><ellipse cx="180" cy="128" rx="165" ry="120" fill="url(#halo)"/><g id="ticks"></g><path d="M44 161A140 140 0 0 1 316 161" stroke="url(#g)" stroke-width="19" fill="none" stroke-linecap="round"/><g id="needle" class="needle"><path d="M173 143L180 32L188 143Z" fill="#eafff3"/><circle cx="180" cy="143" r="10" fill="#d5eae0"/></g><text x="38" y="184" font-size="9" fill="#e68676">BEAR</text><text x="296" y="184" font-size="9" fill="#56f3aa">BULL</text><text id="score" x="180" y="191" fill="#56f3aa" font-size="36" font-weight="bold" text-anchor="middle">—</text><text x="180" y="211" fill="#8ba99b" letter-spacing="3" font-size="9" text-anchor="middle">FUERZA · NO PROBABILIDAD</text></svg><div style="background:#143026;border:1px solid #306c4b;padding:12px;border-radius:10px"><div class="small">SEÑAL DE RONDA</div><div id="signal" style="font-size:30px;font-weight:900;margin-top:4px">—</div></div><div class="flex" style="margin:16px 0 8px;font-size:11px"><span class="green" id="buyers">COMPRADORES —</span><span class="red" id="sellers">VENDEDORES —</span></div><div id="pressure" style="display:flex;gap:3px;height:17px"></div></div>
<div class="panel"><div class="flex"><b style="letter-spacing:2px">KALSHI</b><span class="small green">BTC 15 MIN</span></div><div class="flex" style="margin-top:13px"><div><div class="small">TARGET DE RONDA</div><div class="num" id="target">—</div><div class="small" style="margin-top:13px">DISTANCIA AL TARGET</div><div id="distance" class="green">—</div></div><svg viewBox="0 0 100 100" width="105"><circle cx="50" cy="50" r="44" stroke="#273c33" fill="none" stroke-width="3"/><circle id="ring" cx="50" cy="50" r="44" fill="none" stroke="#54f5a8" stroke-width="3" stroke-dasharray="0 277" transform="rotate(-90 50 50)"/><g class="orbit"><circle cx="50" cy="6" r="3" fill="#c9ffe2"/></g><text id="clock" x="50" y="52" text-anchor="middle" font-size="24" font-weight="bold" fill="#ecfff4">—</text><text x="50" y="66" text-anchor="middle" font-size="7" fill="#8bafa0">RESTANTE</text></svg></div><div class="grid" style="margin-top:15px"><div style="border:1px solid #347654;background:#163a2b;border-radius:10px;padding:13px"><div class="small green">↑ SUBE · YES ASK</div><div class="num green" id="yes">—</div></div><div style="border:1px solid #58373b;background:#2b2023;border-radius:10px;padding:13px"><div class="small red">↓ BAJA · NO ASK</div><div class="num red" id="no">—</div></div></div><div class="small" id="ticker" style="margin-top:12px">—</div></div>
<div class="panel" style="padding:14px 7px"><div class="flex" style="padding:0 8px"><div><b>BTC/USD</b><div class="small">MARKET STRUCTURE</div></div><div><button class="active" data-tf="1">1m</button> <button data-tf="5">5m</button> <button data-tf="15">15m</button></div></div><svg id="chart" viewBox="0 0 350 265" style="width:100%;margin-top:15px"></svg><div class="small" style="padding:8px">◆ TARGET KALSHI　▥ VOLUMEN COINBASE</div></div>
<div class="grid"><div class="panel"><div class="small">RADAR DE LIQUIDEZ</div><svg viewBox="0 0 150 150" style="width:100%;margin-top:8px"><defs><linearGradient id="rad"><stop stop-color="#55ff99" stop-opacity="0"/><stop offset="1" stop-color="#55ff99" stop-opacity=".32"/></linearGradient></defs><g fill="none" stroke="#29483b"><circle cx="75" cy="75" r="64"/><circle cx="75" cy="75" r="46"/><circle cx="75" cy="75" r="27"/><path d="M75 10V140M10 75H140M30 30L120 120M120 30L30 120"/></g><g class="sweep"><path d="M75 75L75 11A64 64 0 0 1 139 75Z" fill="url(#rad)"/><path d="M75 75L139 75" stroke="#62ffa6"/></g><g id="radar"></g></svg><div class="small" id="liquidity">—</div></div><div class="panel"><div class="small">PROFUNDIDAD</div><div id="depth" style="height:151px;margin-top:10px;display:flex;flex-direction:column;justify-content:space-around"></div><div class="small green" id="imb">—</div></div></div>
<div class="panel"><div class="small">FLUJO NETO DE CAPITAL · 60S</div><div class="num green" id="flow">—</div><svg viewBox="0 0 320 75" style="width:100%;margin-top:12px" id="flowchart"></svg><div class="flex"><span class="small" id="sell">VENTAS —</span><span class="small" id="buy">COMPRAS —</span></div></div>
<div class="grid"><div class="panel"><div class="small">VELOCIDAD</div><div class="num" id="speed">—</div></div><div class="panel"><div class="small">VOLATILIDAD · 60S</div><div class="num" id="vol">—</div></div></div><div class="panel"><div class="small">SINCRONIZACIÓN DEL MOTOR</div><div class="flex" style="margin-top:15px"><span id="cb">COINBASE —</span><span id="ks">KALSHI —</span></div></div><div class="panel"><div class="small">HISTORIAL VERIFICADO POR KALSHI</div><div class="num" id="stats">—</div><div class="small">ACIERTOS / RONDAS LIQUIDADAS</div></div><div class="nav">TITAN X · SOLO SEÑALES · SIN ÓRDENES AUTOMÁTICAS</div></main><script>
const q=id=>document.getElementById(id),ns='http://www.w3.org/2000/svg';function e(tag,a,p){let n=document.createElementNS(ns,tag);for(let k in a)n.setAttribute(k,a[k]);p.append(n);return n}const money=v=>v==null?'—':v.toLocaleString('en-US',{style:'currency',currency:'USD'});const put=(id,t)=>q(id).textContent=t;let tf=1,last=null,flowHistory=[];
for(let i=0;i<49;i++){let a=(190+i*3.33)*Math.PI/180;e('line',{x1:180+157*Math.cos(a),y1:137+157*Math.sin(a),x2:180+163*Math.cos(a),y2:137+163*Math.sin(a),stroke:'#4a6b5b'},q('ticks'))}
document.querySelectorAll('button[data-tf]').forEach(b=>b.onclick=()=>{tf=Number(b.dataset.tf);document.querySelectorAll('button').forEach(x=>x.classList.toggle('active',x===b));if(last)chart(last)});
function chart(s){let c=q('chart');c.innerHTML='';let groups={};for(let v of s.candles){let k=Math.floor(v[0]/(tf*60))*tf*60;if(!groups[k])groups[k]=v.slice();else{let a=groups[k];a[1]=Math.min(a[1],v[1]);a[2]=Math.max(a[2],v[2]);a[4]=v[4];a[5]+=v[5]}}let a=Object.values(groups).slice(-30);if(!a.length){e('text',{x:175,y:120,'text-anchor':'middle',fill:'#82998f'},c).textContent='Cargando velas';return}let lo=Math.min(...a.map(v=>v[1]),s.target??Infinity,s.price??Infinity),hi=Math.max(...a.map(v=>v[2]),s.target??-Infinity,s.price??-Infinity);let pad=Math.max((hi-lo)*.1,1);lo-=pad;hi+=pad;let y=v=>12+(hi-v)/(hi-lo)*180,w=282/a.length;for(let i=0;i<5;i++){let v=hi-(hi-lo)*i/4;e('line',{x1:0,x2:283,y1:y(v),y2:y(v),stroke:'#293b35','stroke-dasharray':'3 5'},c);e('text',{x:285,y:y(v)+3,fill:'#84998e','font-size':9},c).textContent=v.toFixed(0)}let max=Math.max(...a.map(v=>v[5]),1);a.forEach((v,i)=>{let x=(i+.5)*w,color=v[4]>=v[3]?'#51efa4':'#ed6c74';e('line',{x1:x,x2:x,y1:y(v[2]),y2:y(v[1]),stroke:color},c);e('rect',{x:x-w*.32,y:Math.min(y(v[3]),y(v[4])),width:w*.64,height:Math.max(1,Math.abs(y(v[3])-y(v[4]))),fill:color},c);let h=v[5]/max*45;e('rect',{x:x-w*.32,y:245-h,width:w*.64,height:h,fill:color,opacity:.4},c);if(i%Math.max(1,Math.ceil(a.length/4))===0)e('text',{x:x,y:260,fill:'#84998e','font-size':8},c).textContent=new Date(v[0]*1000).toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'})});for(let [v,col,label] of [[s.target,'#dbbd85','TARGET'],[s.price,'#56f3aa','BTC']])if(v!=null){e('line',{x1:0,x2:283,y1:y(v),y2:y(v),stroke:col,'stroke-dasharray':'4 3'},c);e('text',{x:5,y:y(v)-4,fill:col,'font-size':9},c).textContent=label;e('rect',{x:284,y:y(v)-8,width:66,height:16,rx:3,fill:col},c);e('text',{x:317,y:y(v)+3,fill:'#10291d','font-size':9,'text-anchor':'middle'},c).textContent=v.toFixed(2)}}
function render(s){last=s;put('status',s.feed_ok&&s.market_ok?'● CONECTADO':'DATOS NO DISPONIBLES');put('engine',s.ready?'● ANALIZANDO':'SIN DATOS SUFICIENTES');put('price',money(s.price));put('target',money(s.target));put('distance',s.price!=null&&s.target!=null?money(s.price-s.target):'—');put('yes',s.yes==null?'—':s.yes.toFixed(1)+'¢');put('no',s.no==null?'—':s.no.toFixed(1)+'¢');put('ticker',s.ticker||'—');let t=s.remaining==null?null:Math.floor(s.remaining);put('clock',t==null?'—':String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0'));q('ring').setAttribute('stroke-dasharray',(t==null?0:t/900*277)+' 277');put('score',s.score==null?'—':Math.round(Math.abs(s.score)*100)+'%');q('needle').style.transform='rotate('+((s.score||0)*80)+'deg)';put('signal',s.signal==='UP'?'↑ UP':s.signal==='DOWN'?'↓ DOWN':s.signal);q('signal').style.color=s.signal==='UP'?'#56f3aa':s.signal==='DOWN'?'#ef7177':'#a0b8ad';let ratio=s.buy!=null&&s.buy+s.sell>0?s.buy/(s.buy+s.sell):null;put('buyers','COMPRADORES '+(ratio==null?'—':Math.round(ratio*100)+'%'));put('sellers','VENDEDORES '+(ratio==null?'—':Math.round((1-ratio)*100)+'%'));q('pressure').innerHTML='';for(let i=0;i<36;i++){let b=document.createElement('div');b.className='bar';b.style.background=ratio==null?'#293c37':i/36<ratio?'#4df1a0':'#ef7177';q('pressure').append(b)}put('flow',money(s.flow));put('buy','COMPRAS '+money(s.buy));put('sell','VENTAS '+money(s.sell));put('imb',s.imb==null?'—':'DESEQUILIBRIO '+(s.imb*100).toFixed(1)+'%');put('speed',s.momentum==null?'—':s.momentum>.2?'ALCISTA':s.momentum<-.2?'BAJISTA':'ESTABLE');put('vol',money(s.volatility));put('cb','COINBASE '+(s.feed_ok?'●':'○'));put('ks','KALSHI '+(s.market_ok?'●':'○'));put('stats',s.wins+' / '+s.settled);put('liquidity',s.feed_ok?'LIBRO L2 ACTIVO':'SIN DATOS');q('depth').innerHTML='';q('radar').innerHTML='';let levels=[...s.asks.slice(0,6).reverse(),...s.bids.slice(0,6)],max=Math.max(...levels.map(v=>v[1]),.001);levels.forEach((v,i)=>{let d=document.createElement('div');d.style.cssText='height:9px;background:#20302a;border-radius:2px';let b=document.createElement('div');b.style.cssText='height:100%;width:'+v[1]/max*100+'%;background:'+(i<6?'#a34c53':'#3caf78')+';'+(i<6?'margin-left:auto':'');d.append(b);q('depth').append(d);let angle=(i*137.5)*Math.PI/180,dist=18+40*(1-v[1]/max);e('circle',{cx:75+Math.cos(angle)*dist,cy:75+Math.sin(angle)*dist,r:2+v[1]/max*3,fill:i<6?'#ef7177':'#56f3aa'},q('radar'))});if(s.flow!=null){flowHistory.push(s.flow);flowHistory=flowHistory.slice(-60)}let f=q('flowchart');f.innerHTML='';if(flowHistory.length>1){let lo=Math.min(...flowHistory),hi=Math.max(...flowHistory);e('polyline',{points:flowHistory.map((v,i)=>`${i*320/Math.max(1,flowHistory.length-1)},${70-(v-lo)/Math.max(1,hi-lo)*65}`).join(' '),fill:'none',stroke:'#56f3aa','stroke-width':2},f)}chart(s)}
async function poll(){try{let r=await fetch('/api/state',{cache:'no-store'});if(!r.ok)throw Error();render(await r.json())}catch{put('status','CONEXIÓN PERDIDA');put('signal','—')}finally{setTimeout(poll,2000)}}poll();</script></body></html>'''
if __name__=='__main__':
    for fn in (market_loop,candle_loop,feed_loop):threading.Thread(target=fn,daemon=True).start()
    app.run(host='0.0.0.0',port=int(os.getenv('PORT','8080')),debug=False,threaded=True)
