const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const ctx=vm.createContext({Intl,Date});
for(const f of ['jalali.js','audit-report-v20.js','audit-exchange-v21.js'])vm.runInContext(fs.readFileSync('src/'+f,'utf8'),ctx);
const X=ctx.V21Exchange,C=ctx.V8DateD,A=ctx.V20Audit;
const items=[{id:'4.1',title:'بند اول',kind:'clause'},{id:'A.5.1',title:'کنترل اول',kind:'control'},{id:'A.5.2',title:'کنترل دوم',kind:'control'}];
const names=['انطباق','عدم انطباق جزیی','عدم انطباق کلی','مشاهده','توصیه برای بهبود','نقطه قوت (Good Point)'],impl=['صفر','ابتدایی','جزئی','اجرا شده','کامل'];
const metaFields=[['organization','نام سازمان'],['auditor','نام ممیز'],['date','تاریخ ممیزی گزارش']],meta={organization:'سازمان',auditor:'ممیز',date:'2026-11-29'};
const initial={'4.1':{id:'4.1',status:0,compliance:0,applicable:true,reason:'',documents:'سند اول\nسند دوم',observations:'شرح',action:'اقدام',owner:'مالک',due:'2026-11-29',reviewer:'ممیز',correctiveAction:'اصلاح',previousCompliance:'0',updated:'2026-11-01T12:00:00Z',legacyExtra:'preserve'}};
const describe=(_,a)=>A.description(a,impl,names).map(([k,v])=>k+':\n'+v).join('\n');
const make=()=>{const out=X.exportTables(items,initial,meta,metaFields,names,impl,describe,C,[]);return {sheets:new Map([...out.tables,['__Didban_Audit',[['schema','didban-audit-xlsx-v1'],['snapshot:0',JSON.stringify(out.snapshot)]]]].map(([name,rows])=>[name,rows.map((row,i)=>({number:i+1,cells:row.map((v,j)=>({value:v,ref:String.fromCharCode(65+j)+(i+1)}))}))])),date1904:false}};
const options={items,current:initial,meta,metaFields,names,implementationNames:impl,calendar:C,now:'2026-11-30T12:00:00Z'};
const prepare=b=>X.prepare(b,options),audit=b=>b.sheets.get('ممیزی استاندارد');
const set=(b,id,col,v)=>{audit(b).find(r=>r.cells[1].value===id).cells[col].value=v};
let b=make(),d=prepare(b);assert.equal(d.changes.length,0);assert.equal(d.metaChanged,false);assert.equal(d.assessments['4.1'],initial['4.1']);assert.equal(Object.keys(d.assessments).length,1);
b=make();set(b,'4.1',10,' XML <&> _x0041_\n۰۱۲۳ ');set(b,'4.1',13,'');set(b,'4.1',14,'۱۴۰۵/۰۹/۰۸');set(b,'A.5.1',5,names[5]);set(b,'A.5.1',8,impl[4]);set(b,'A.5.1',7,'غیرقابل اعمال');set(b,'A.5.1',9,'خارج از دامنه');d=prepare(b);assert.equal(d.assessments['4.1'].documents,' XML <&> _x0041_\n۰۱۲۳ ');assert.equal(d.assessments['4.1'].owner,'');assert.equal(d.assessments['4.1'].due,'2026-11-29');assert.equal(d.assessments['4.1'].legacyExtra,'preserve');assert.equal(d.assessments['A.5.1'].compliance,5);assert.equal(d.assessments['A.5.1'].applicable,false);
// Description-only editing, then a contradictory structured value.
b=make();set(b,'4.1',6,describe(items[0],initial['4.1']).replace('سند اول','سند اصلاح‌شده'));assert.equal(prepare(b).assessments['4.1'].documents,'سند اصلاح‌شده\nسند دوم');set(b,'4.1',10,'مقدار دیگر');assert.throws(()=>prepare(b),/تعارض/);
// Clear one record without deleting its catalog row.
b=make();for(const c of Object.values(X.columns))if(c!==7)set(b,'4.1',c,'');assert.equal(prepare(b).assessments['4.1'],undefined);
// Native Excel serials, both date systems, Persian and Arabic input.
assert.equal(X.date(46355,false,C),'2026-11-29');assert.equal(X.date(44893,true,C),'2026-11-29');assert.equal(X.date('١٤٠٥/٠٩/٠٨',false,C),'2026-11-29');assert.throws(()=>X.date(60,false,C));assert.throws(()=>X.date('۱۴۰۵/۱۳/۰۱',false,C));
// Sort rows and reorder columns: identifier + header determine the destination.
b=make();for(const row of audit(b))[row.cells[4],row.cells[10]]=[row.cells[10],row.cells[4]];audit(b).splice(1,3,...audit(b).slice(1).reverse());assert.equal(prepare(b).changes.length,0);
for(const [mutate,pattern] of [
 [b=>set(b,'4.1',5,'وضعیت نامعتبر'),/وضعیت معتبر نیست/],
 [b=>set(b,'4.1',14,'۱۴۰۵\/۱۳\/۰۱'),/تاریخ/],
 [b=>set(b,'4.1',7,'غیرقابل اعمال'),/قابل حذف/],
 [b=>{set(b,'A.5.1',7,'غیرقابل اعمال');set(b,'A.5.1',8,impl[1])},/دلیل عدم کاربرد/],
 [b=>set(b,'A.5.1',4,'فقط ممیز'),/صریحاً/],
 [b=>audit(b)[1].cells[10].formula=true,/Paste Values/],
 [b=>set(b,'4.1',2,'تغییر عنوان'),/عنوان استاندارد/],
 [b=>audit(b).push(structuredClone(audit(b)[1])),/تکراری/],
 [b=>audit(b).splice(1,1),/حذف شده/],
 [b=>set(b,'4.1',1,'4.999'),/ناشناخته/],
 [b=>audit(b)[0].cells[10].value='ستون جدید',/ستون اضافی|ستون موردنیاز/],
 [b=>b.sheets.delete('__Didban_Audit'),/فراداده/]
]){b=make();mutate(b);assert.throws(()=>prepare(b),pattern);assert.equal(initial['4.1'].documents,'سند اول\nسند دوم');}
// Version 20: the seven-column description is decoded, default auditors do not create phantom records.
b=make();b.sheets.delete('__Didban_Audit');for(const row of audit(b))row.cells=row.cells.slice(0,7);for(const row of audit(b).slice(2))row.cells[4].value='ممیز';audit(b)[1].cells[6].value=audit(b)[1].cells[6].value.replace('تاریخ ممیزی','مهلت اقدام');d=prepare(b);assert.equal(d.legacy,true);assert.equal(Object.keys(d.assessments).length,1);assert.equal(d.assessments['4.1'].due,'2026-11-29');
// Imported file may originate in another organization with another default auditor.
b.sheets.get('اطلاعات گزارش')[2].cells[1].value='ممیز دیگر';for(const row of audit(b).slice(2))row.cells[4].value='ممیز دیگر';assert.equal(Object.keys(prepare(b).assessments).length,1);
// Audit dates cannot generate overdue-action alerts; project deadlines stay separate.
const html=fs.readFileSync('Didban_Amniat_Offline.html','utf8'),start=html.indexOf('function Kl('),end=html.indexOf('var C=',start);
assert(start>=0&&end>start);
const auditContext=vm.createContext({J:items,Yl:[],Kp:()=>50,Ql:()=> '2026-11-29'});
vm.runInContext(html.slice(start,end),auditContext);
const result=auditContext.Kl({'4.1':{status:2,due:'2020-01-01'},'A.5.1':{status:1,due:'2030-01-01'}});
assert.deepEqual(Array.from(result.critical,r=>r.id),['A.5.1']);
console.log('PASS v21 Excel field mapping, exact text, null/zero, clearing, dates, sorting, conflicts, validation and v20 migration');
