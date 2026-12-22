const V="kr-travel-map-v11";
const CORE=["./","index.html","regions.json","manifest.webmanifest","icon-192.png","icon-512.png","icon-180.png"];
self.addEventListener("install",e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting()))});
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener("fetch",e=>{
  const r=e.request;if(r.method!=="GET")return;
  const u=new URL(r.url);
  const font=u.host==="fonts.googleapis.com"||u.host==="fonts.gstatic.com"||(u.host==="www.gstatic.com"&&u.pathname.startsWith("/firebasejs/"))||(u.host==="cdn.jsdelivr.net"&&u.pathname.startsWith("/gh/orioncactus/pretendard"));
  if(u.origin!==location.origin&&!font)return;
  // network first for the page and festival list so updates arrive, cache fallback offline
  if(r.mode==="navigate"||u.pathname.endsWith("/festivals.json")){e.respondWith(fetch(r).then(res=>{const c=res.clone();caches.open(V).then(x=>x.put(r,c));return res}).catch(()=>caches.match(r,{ignoreSearch:true}).then(m=>m||(r.mode==="navigate"?caches.match("index.html"):Response.error()))));return}
  e.respondWith(caches.match(r).then(m=>m||fetch(r).then(res=>{if(res.ok||res.type==="opaque"){const c=res.clone();caches.open(V).then(x=>x.put(r,c))}return res})));
});
