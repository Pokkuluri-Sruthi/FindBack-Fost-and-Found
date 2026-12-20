let token = localStorage.getItem("findback_token") || "";
let authMode = "login";
const $ = (s) => document.querySelector(s);
function authHeaders(){ return token ? {Authorization:`Bearer ${token}`} : {}; }
async function loadItems(){
 const type=$("#filter").value;
 const res=await fetch(`/api/items${type?`?item_type=${type}`:""}`);
 const items=await res.json();
 $("#items").innerHTML=items.length?items.map(x=>`<article class="card">${x.image_path?`<img src="${x.image_path}" alt="Item photo">`:""}<span class="tag">${x.type} · ${x.category}</span><h3>${escapeHtml(x.title)}</h3><p>${escapeHtml(x.description)}</p><p><b>Location:</b> ${escapeHtml(x.location)}<br><b>Date:</b> ${escapeHtml(x.event_date)}</p><button class="outline" onclick="showMatches(${x.id})">Find possible matches</button> ${token?`<button class="primary" onclick="claimItem(${x.id})">Submit claim</button>`:""}</article>`).join(""):"<p>No reports yet. Be the first to add one.</p>";
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
async function showMatches(id){
 const r=await fetch(`/api/items/${id}/matches`); const data=await r.json();
 alert(data.length?data.map(x=>`${x.score}% — ${x.item.title} (${x.item.type}) at ${x.item.location}`).join("\n"):"No possible matches yet.");
}
async function claimItem(id){
 const message=prompt("Describe private details that help verify ownership:");
 if(!message)return;
 const fd=new FormData();fd.append("message",message);
 const r=await fetch(`/api/items/${id}/claims`,{method:"POST",headers:authHeaders(),body:fd});
 const d=await r.json();alert(d.message||d.detail||"Request submitted");
}
$("#filter").addEventListener("change",loadItems);
$("#itemForm").addEventListener("submit",async e=>{
 e.preventDefault();if(!token){$("#formMsg").textContent="Please log in before submitting a report.";$("#authModal").classList.remove("hidden");return;}
 const r=await fetch("/api/items",{method:"POST",headers:authHeaders(),body:new FormData(e.target)});
 const d=await r.json();$("#formMsg").textContent=d.message||d.detail||"Request failed";
 if(r.ok){e.target.reset();loadItems();}
});
$("#authBtn").onclick=()=>$("#authModal").classList.remove("hidden");
$("#closeModal").onclick=()=>$("#authModal").classList.add("hidden");
$("#loginTab").onclick=()=>setMode("login");$("#registerTab").onclick=()=>setMode("register");
function setMode(m){authMode=m;$("#nameWrap").classList.toggle("hidden",m!=="register");$("#loginTab").classList.toggle("active",m==="login");$("#registerTab").classList.toggle("active",m==="register");}
$("#authForm").addEventListener("submit",async e=>{
 e.preventDefault();const fd=new FormData(e.target);const endpoint=authMode==="login"?"/api/login":"/api/register";
 const r=await fetch(endpoint,{method:"POST",body:fd});const d=await r.json();
 if(r.ok){token=d.token;localStorage.setItem("findback_token",token);$("#authMsg").textContent=`Welcome ${d.name||""}`;$("#authModal").classList.add("hidden");loadItems();}
 else $("#authMsg").textContent=d.detail||"Could not authenticate";
});
loadItems();
