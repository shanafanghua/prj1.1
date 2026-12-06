(() => {
  'use strict';
  const { dates, news, translations: tr, map } = window.DAY_NEWS_DATA;
  const state = { lang: localStorage.getItem('day-news-lang') || 'zh-CN', lon: -75, lat: 12, drag: null, pages: {} };
  const $ = (s, root=document) => root.querySelector(s);
  const canvas = $('#globeCanvas');
  const ctx = canvas.getContext('2d');
  const leftRail = $('#leftRail');
  const rightRail = $('#rightRail');
  const languageSelect = $('#languageSelect');
  const dateSelect = $('#dateSelect');
  const regions = new Map(news.regions.map(r => [r.id, r]));

  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const localized = item => tr.items[item.id]?.[state.lang] || tr.items[item.id]?.en || item;
  const ui = key => tr.ui[state.lang]?.[key] || tr.ui.en[key] || key;
  const regionName = id => tr.regions[id]?.[state.lang] || regions.get(id).name;
  const fmtDate = iso => new Intl.DateTimeFormat(state.lang,{timeZone:'UTC',month:'short',day:'2-digit'}).format(new Date(iso));

  function render() {
    document.documentElement.lang = state.lang;
    document.querySelectorAll('[data-ui]').forEach(el => el.textContent = ui(el.dataset.ui));
    document.title = `${ui('title')} — ${news.date}`;
    const groups = news.regions.map((region, index) => {
      const items = news.items.filter(item => item.region === region.id);
      state.pages[region.id] ??= 0;
      const cards = items.map(item => {
        const text = localized(item);
        return `<article class="story" data-story="${item.id}"><div class="story-status">${esc(ui(item.status))}</div><h2>${esc(text.title)}</h2><p>${esc(text.summary)}</p><p class="story-meta"><span>${esc(fmtDate(item.publishedAt))} UTC · ${esc(item.source)}</span><a href="${esc(item.url)}" target="_blank" rel="noopener noreferrer">${esc(ui('open'))}</a></p></article>`;
      }).join('');
      const bars = Array.from({length:5},(_,i)=>`<i class="${i<region.heat?'on':''}"></i>`).join('');
      return `<section class="region-group" id="region-${region.id}" style="--region:${region.color}" data-region="${region.id}"><button class="region-heading" type="button"><span class="region-name">${esc(regionName(region.id))}</span><span class="heat-bars" data-heat="${region.heat}" aria-label="${ui('legend')} ${region.heat}">${bars}</span></button><div class="carousel"><div class="carousel-track" style="transform:translateX(-${state.pages[region.id]*100}%)">${cards}</div></div>${items.length>1?`<div class="pager"><button data-dir="-1" aria-label="Previous">‹</button><span>${state.pages[region.id]+1}/${items.length}</span><button data-dir="1" aria-label="Next">›</button></div>`:''}</section>`;
    });
    const leftIds = new Set(['north-america','europe','asia']);
    leftRail.innerHTML = groups.filter((_,i)=>leftIds.has(news.regions[i].id)).join('');
    rightRail.innerHTML = groups.filter((_,i)=>!leftIds.has(news.regions[i].id)).join('');
    $('#regionNav').innerHTML = news.regions.map(r=>`<button type="button" data-focus-region="${r.id}">${esc(regionName(r.id))}</button>`).join('');
    bindCards(); draw(); requestAnimationFrame(drawConnections);
  }

  function bindCards() {
    document.querySelectorAll('.region-heading').forEach(btn => btn.onclick = () => focusRegion(btn.closest('.region-group').dataset.region));
    document.querySelectorAll('[data-focus-region]').forEach(btn => btn.onclick = () => focusRegion(btn.dataset.focusRegion));
    document.querySelectorAll('.pager button').forEach(btn => btn.onclick = () => {
      const group = btn.closest('.region-group'); const id = group.dataset.region;
      const count = news.items.filter(x => x.region===id).length;
      state.pages[id] = Math.max(0, Math.min(count-1, state.pages[id]+Number(btn.dataset.dir)));
      render(); group.scrollIntoView({block:'nearest'});
    });
  }

  function focusRegion(id) { const [lon,lat] = regions.get(id).anchor; state.lon=-lon; state.lat=Math.max(-55,Math.min(55,lat)); draw(); requestAnimationFrame(drawConnections); canvas.focus({preventScroll:true}); }
  function project([lon,lat]) {
    const rad=Math.PI/180, lam=(lon+state.lon)*rad, phi=lat*rad, phi0=state.lat*rad;
    const cosc=Math.sin(phi0)*Math.sin(phi)+Math.cos(phi0)*Math.cos(phi)*Math.cos(lam);
    const r=canvas.width*.405; return {x:canvas.width/2+r*Math.cos(phi)*Math.sin(lam),y:canvas.height/2-r*(Math.cos(phi0)*Math.sin(phi)-Math.sin(phi0)*Math.cos(phi)*Math.cos(lam)),visible:cosc>0};
  }
  function draw() {
    const dpr=Math.min(2,window.devicePixelRatio||1), size=Math.max(420,Math.floor(canvas.clientWidth*dpr));
    if(canvas.width!==size){canvas.width=size;canvas.height=size}
    ctx.clearRect(0,0,size,size); const radius=size*.405;
    ctx.save();ctx.beginPath();ctx.arc(size/2,size/2,radius,0,Math.PI*2);ctx.clip();
    ctx.strokeStyle='rgba(133,186,194,.13)';ctx.lineWidth=1;
    for(let lat=-60;lat<=60;lat+=30){ctx.beginPath();for(let lon=-180;lon<=180;lon+=4){const p=project([lon,lat]);lon===-180?ctx.moveTo(p.x,p.y):ctx.lineTo(p.x,p.y)}ctx.stroke()}
    for(let lon=-150;lon<=180;lon+=30){ctx.beginPath();let active=false;for(let lat=-89;lat<=89;lat+=3){const p=project([lon,lat]);if(p.visible){active?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y);active=true}else active=false}ctx.stroke()}
    const middleEast = new Set(['Iran','Iraq','Israel','Jordan','Lebanon','Syria','Saudi Arabia','Yemen','Oman','United Arab Emirates','Qatar','Kuwait','Bahrain','Palestine']);
    const regionForCountry = feature => {const p=feature.properties||{}, name=p.NAME||p.ADMIN||'';if(middleEast.has(name))return 'middle-east';if(p.CONTINENT==='North America')return 'north-america';if(p.CONTINENT==='South America')return 'south-america';if(p.CONTINENT==='Europe')return 'europe';if(p.CONTINENT==='Africa')return 'africa';if(p.CONTINENT==='Oceania')return 'oceania';return 'asia'};
    map.features.forEach(feature => {
      const polygons=feature.geometry.type==='MultiPolygon'?feature.geometry.coordinates:feature.geometry.type==='Polygon'?[feature.geometry.coordinates]:[];
      const reg=regions.get(regionForCountry(feature))||regions.get('asia');ctx.beginPath();let visiblePoints=0;
      polygons.forEach(poly=>poly.forEach(ring=>{let active=false;ring.forEach(c=>{const p=project(c);if(p.visible){active?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y);active=true;visiblePoints++}else active=false});if(active)ctx.closePath()}));
      if(visiblePoints>1){ctx.globalAlpha=.38+reg.heat*.1;ctx.fillStyle=reg.color;ctx.fill();ctx.globalAlpha=1;ctx.strokeStyle='rgba(255,255,255,.82)';ctx.lineWidth=.55;ctx.stroke()}
    });
    news.items.forEach(item=>{const p=project(item.location);if(!p.visible)return;const reg=regions.get(item.region);ctx.beginPath();ctx.arc(p.x,p.y,4+item.heat*.7,0,Math.PI*2);ctx.fillStyle=reg.color;ctx.fill();ctx.strokeStyle='#eaffff';ctx.lineWidth=1.2;ctx.stroke()});
    ctx.restore();
  }
  function drawConnections(){
    const svg=$('#connections'); if(innerWidth<=780){svg.innerHTML='';return} const stage=$('.globe-stage').getBoundingClientRect();svg.setAttribute('viewBox',`0 0 ${stage.width} ${stage.height}`);let paths='';
    document.querySelectorAll('.region-group').forEach(group=>{const item=news.items.find(x=>x.region===group.dataset.region);const p=project(item.location);if(!p.visible)return;const card=group.getBoundingClientRect();const left=card.left<stage.left;const x2=left?card.right-stage.left:card.left-stage.left;const y2=card.top-stage.top+50;const x1=p.x/canvas.width*stage.width,y1=p.y/canvas.height*stage.height;const reg=regions.get(item.region);paths+=`<path d="M ${x1} ${y1} C ${(x1+x2)/2} ${y1}, ${(x1+x2)/2} ${y2}, ${x2} ${y2}" fill="none" stroke="${reg.color}" stroke-width="1" stroke-dasharray="4 5" opacity=".62"/>`});svg.innerHTML=paths;
  }
  canvas.addEventListener('pointerdown',e=>{state.drag={x:e.clientX,y:e.clientY,lon:state.lon,lat:state.lat};canvas.setPointerCapture(e.pointerId)});
  canvas.addEventListener('pointermove',e=>{if(!state.drag)return;state.lon=state.drag.lon+(e.clientX-state.drag.x)*.35;state.lat=Math.max(-60,Math.min(60,state.drag.lat-(e.clientY-state.drag.y)*.25));draw();drawConnections()});
  canvas.addEventListener('pointerup',()=>state.drag=null);
  canvas.addEventListener('keydown',e=>{const step=e.shiftKey?12:5;if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;e.preventDefault();if(e.key==='ArrowLeft')state.lon-=step;if(e.key==='ArrowRight')state.lon+=step;if(e.key==='ArrowUp')state.lat=Math.min(60,state.lat+step);if(e.key==='ArrowDown')state.lat=Math.max(-60,state.lat-step);draw();drawConnections()});
  document.querySelectorAll('[data-rotate]').forEach(btn=>btn.addEventListener('click',()=>{state.lon+=Number(btn.dataset.rotate)*12;draw();drawConnections();canvas.focus({preventScroll:true})}));
  canvas.addEventListener('click',e=>{const rect=canvas.getBoundingClientRect();let best=null;news.items.forEach(item=>{const p=project(item.location);if(!p.visible)return;const dx=p.x/canvas.width*rect.width-(e.clientX-rect.left),dy=p.y/canvas.height*rect.height-(e.clientY-rect.top),d=Math.hypot(dx,dy);if(!best||d<best.d)best={id:item.region,d}});if(best&&best.d<45){focusRegion(best.id);$(`#region-${best.id}`)?.scrollIntoView({behavior:'smooth',block:'center'})}});
  languageSelect.value=state.lang;languageSelect.addEventListener('change',()=>{state.lang=languageSelect.value;localStorage.setItem('day-news-lang',state.lang);render()});
  dates.available.forEach(d=>dateSelect.add(new Option(d.date,d.date)));dateSelect.value=dates.default;dateSelect.addEventListener('change',()=>{if(dateSelect.value!==dates.default)location.href=`?date=${dateSelect.value}`});
  window.addEventListener('resize',()=>{draw();requestAnimationFrame(drawConnections)}); render();
})();
