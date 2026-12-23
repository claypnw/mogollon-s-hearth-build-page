// Muse handoff: import after the original page script; no global overrides or remote requests.
// Assign page family in the script tag: data-hearth-family="menu|help|before|gilded|brews|build|prop|inventory|buildhelp|gildedhelp|testhelp".
const family=[...document.querySelectorAll('script[data-hearth-family]')].find(x=>x.src===import.meta.url)?.dataset.hearthFamily;
// Toolbar wording while this page has no reading section standing yet
// (fix J, 2026-12-22): the shared player shows this line on its toolbar in
// place of its standing hint. Only the Before the Hearth family has a
// sharper reason; every other family leaves the player's generic line.
if(family==='before')window.hearthEmptyHint='Make a backstory first — then Listen reads it to you.';
// The Before the Hearth page is tied to a character: mark it so the
// shared player's default voice follows the character rule there
// instead of the random roll every other page gets (Clay's design,
// 2026-12-22).
if(family==='before')window.hearthCharacterPage=true;
const qs=(s,r=document)=>r.querySelector(s), all=(s,r=document)=>[...r.querySelectorAll(s)];
const title=(el,fallback='Section')=>txt(el?.querySelector('h1,h2,h3,h4'))||fallback;
const providers=new Map();
const mark=(el,id,t,provide)=>{
 if(!el)return;
 if(el.getAttribute('data-hearth-narrate')!==id)el.setAttribute('data-hearth-narrate',id);
 if(el.getAttribute('data-hearth-title')!==t)el.setAttribute('data-hearth-title',t);
 if(provide){el.setAttribute('data-hearth-provider','');providers.set(id,{el,provide,t});}
};
const hide=(sel,root=document)=>all(sel,root).forEach(e=>{if(!e.hasAttribute('data-hearth-exclude'))e.setAttribute('data-hearth-exclude','')});
// Approved labels may live inside a native navigation or recipe card button. Only
// explicitly selected text elements get that exception; no form or control value.
// Never use a detached clone: ancestor exclusions and computed visibility would be lost.
const DENY='[data-hearth-private],[data-hearth-exclude],[data-hn-ui],[hidden],[inert],[aria-hidden="true"],[contenteditable]:not([contenteditable="false"]),form,input,textarea,select,option,script,style,template,noscript,svg,canvas,iframe,video,audio,[role="dialog"]';
function approvedVisible(el){
 if(!el||!el.isConnected||el.closest(DENY))return false;
 for(let x=el;x&&x.nodeType===1;x=x.parentElement){
  const cs=getComputedStyle(x);
  if(cs.display==='none'||cs.visibility==='hidden'||cs.visibility==='collapse'||cs.contentVisibility==='hidden'||Number(cs.opacity)===0)return false;
  if(x.tagName==='DETAILS'&&!x.open&&x!==el){const summary=x.querySelector(':scope > summary');if(!summary||!summary.contains(el))return false;}
 }
 return true;
}
function txt(el){
 if(!approvedVisible(el))return '';
 function walk(n){
  if(n.nodeType===3)return n.textContent;
  if(n.nodeType!==1||!approvedVisible(n)||n.matches('button,input,textarea,select'))return '';
  if(n.tagName==='BR')return '\n';
  const content=[...n.childNodes].map(walk).join('');
  return n.matches('address,article,blockquote,dd,div,dl,dt,figcaption,h1,h2,h3,h4,h5,h6,li,main,ol,p,section,summary,table,td,th,tr,ul')?'\n'+content+'\n':content;
 }
 return walk(el).trim();
}
function publicText(root,selectors){return all(selectors,root).map(txt).filter(Boolean).join('\n');}
document.addEventListener('hearth-narration-request',ev=>{
 const p=providers.get(ev.detail.id);
 if(p&&approvedVisible(p.el)){const text=p.provide();if(text){
  // Return only a current safe title. A cached title may have become private
  // after marking, so never use it as spoken fallback for custom providers.
  const id=ev.detail.id;
  const spokenTitle=id.startsWith('merchant-')?'Merchant':id.startsWith('recipe-')?'Recipe':id==='brew-index'?'Recipe index':id==='guest-menu'?'Guest menu overview':id.startsWith('prop-')?'Prop detail':id.startsWith('pronunciation-')?'Pronunciation':'Section';
  ev.detail.provide({text,title:spokenTitle,exact:p.el.hasAttribute('data-hearth-exact')});}}

});
function wrapHelp(){
 const headings=all('h2[id]');
 for(const h of headings){
  if(h.parentElement?.dataset.hearthHelpSection)continue;
  const div=document.createElement('section');div.dataset.hearthHelpSection='1';
  h.before(div);let x=h;
  while(x){let next=x.nextSibling;if(x!==h&&x.nodeType===1&&(x.matches('h1,h2,script,footer,.foot')))break;div.append(x);x=next;}
  mark(div,'help-'+h.id,txt(h)||'Help section');
 }
 hide('.indexbox,.menu-back,.mh-help-tab,.foot,nav,[role=navigation]');
}
function rowMarks(table){
 all('tbody tr',table).forEach((r,i)=>{
  if(r.cells.length<4)return;
  const name=txt(r.cells[1]), id=(name.match(/\((\d+)\)\s*$/)||[])[1]||String(i+1);
  if(!name)return;
  mark(r.cells[1],'prop-'+id,name,()=>[txt(r.cells[1]).replace(/Listen to this section/g,''),'Where or how used: '+txt(r.cells[2]),'Notes: '+txt(r.cells[3])].join('\n'));
 });
}
function refresh(){
 if(family==='menu'){
  const doors=qs('.doors');
  mark(doors,'guest-menu','Guest menu overview',()=>[txt(qs('h1',doors)),txt(qs('.sub',doors)),...all('nav a.btn:not([hidden])',doors).filter(x=>x.id!=='return-admin').map(x=>[txt(qs('.t',x)),txt(qs('.d',x))].join('. '))].join('\n'));
 }
 if(['help','buildhelp','gildedhelp','testhelp'].includes(family)){
  wrapHelp();
  if(family==='testhelp'){
   all('.hearbtn[data-say]').forEach((b,i)=>{
    // Keep original button element intact; use a new local, exact-text track.
    if(b.dataset.hearthWord)return;
    b.dataset.hearthWord='1';b.style.display='none';
    const span=document.createElement('span');span.className='hearth-word';b.after(span);
    span.setAttribute('data-hearth-individual-only','');span.setAttribute('data-hearth-exact','');
    mark(span,'pronunciation-'+i,'Pronounce '+b.dataset.say,()=>b.closest('[data-hearth-private],[data-hearth-exclude],[inert],[aria-hidden="true"]')?'':b.dataset.say);
   });
  }
 }
 if(family==='before'){
  // Provider is supplied by the original page's own lexical scope; do not read arbitrary form controls.
  const story=qs('#result .field');mark(story,'guest-story','Your backstory');story?.setAttribute('data-hearth-provider','');
  hide('#form,#side-quest,#traveler-card,#play-note,#pageAskYes,#pageAskNo,#brews');
 }
 if(family==='gilded'){
  const app=qs('#app');if(!app)return;
  hide('.gp-search-panel,.tabs,.card-foot,.checked-line,.map-line,.gp-map,.back-page1-wrap,.sec-cite,.src,.rs,.facts,nav,footer',app);
  all('article.card',app).forEach((a,i)=>{
   const t=title(a,'Merchant '+(i+1)),link=qs('h3 a',a)?.getAttribute('href')||String(i);
   mark(a,'merchant-'+link,t,()=>publicText(a,'.meta,h3,.teaser,.sw-line,.intro'));
  });
  const main=qs('main',app);
  if(main&&!qs('article.card',main)){
   const t=title(qs('.vendor-head',app),'Merchant details');
   const sections=all('.lede,.blurb,.why-box,.sweetroll-watch,.heraldry,.confession,.jest-banner',main);
   // Only actual rendered public descriptions, never business/home contact fields.
   sections.forEach((e,i)=>mark(e,'vendor-detail-'+i,txt(qs('h2,h3,.wb-title,.hb-title,.sw-label,.cf-label',e))||t+' · Part '+(i+1)));
  }
 }
 if(family==='brews'){
  hide('.print,.actions,.tools,.foot,nav,.bgfoot,.ingpic,.picslot');
  all('.screen .paper.recipe',document).forEach((a,i)=>{
   const t=title(a,'Recipe');
   mark(a,'recipe-'+(a.id||i),t,()=>{
    const top=publicText(a,'header .tag,header h2,header .byline,header p');
    const blocks=all('.fact,.ing,h3,p,.story,.quest',a).filter(el=>!el.closest('header,.bgfoot,.ingpic,.picslot')&&!el.parentElement.closest('.story,.quest,.ing,.fact'));
    return [top,...blocks.map(txt)].filter(Boolean).join('\n');
   });
  });
  // Index cards are native buttons. Narrate their public labels through a single index provider, not button DOM.
  const index=qs('.screen .paper:not(.recipe):not(.appendix)');
  if(index)mark(index,'brew-index','Recipe index',()=>all('.group h2,.group .card-copy',index).map(txt).filter(Boolean).join('\n'));
  const appendix=qs('.screen .appendix');mark(appendix,'brew-appendix','Keeper’s appendix');
 }
 if(family==='build'){
  all('main > section',document).filter(s=>s.id!=='props').forEach((s,i)=>mark(s,'build-'+(s.id||'chapter-'+i),title(s,'Build chapter '+(i+1))));
  const table=qs('#prop-table');if(table)rowMarks(table);
  hide('.menu-back,.mh-help-tab,.jumpbar,.top-link,.back-top');
 }
 if(family==='inventory'){
  const table=qs('#t');if(table)rowMarks(table);
  hide('.toolbar,.back,.menu-back,.mh-help-tab');
 }
 if(family==='prop'){
  hide('#edit,#tokenbox,#f-token,#editbtn,.back,.menu-back,.mh-help-tab');
  const view=qs('#view');
  mark(view,'prop-detail','Prop detail',()=>['Item: '+txt(qs('#v-item',view)),'Where or how used: '+txt(qs('#v-use',view)),'Notes: '+txt(qs('#v-notes',view))].join('\n'));
 }
}
refresh();
let queued=false;
new MutationObserver(rs=>{
 if(rs.every(r=>r.target.nodeType===1&&r.target.closest('[data-hn-ui]')))return;
 if(!queued){queued=true;setTimeout(()=>{queued=false;refresh();document.dispatchEvent(new Event("hearth-narration-refresh"));},0);}
}).observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:['hidden','aria-hidden','inert','style','class','open','data-hearth-private','data-hearth-exclude']});
