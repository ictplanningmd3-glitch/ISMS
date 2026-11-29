"""Audit Excel exchange and audit-date semantics, scoped to audit records only."""
import re

def integrate(base):
 def replace(a,b,count=1):
  nonlocal base
  if base.count(a)!=count:raise RuntimeError('v21 integration anchor: '+a[:100]+' count='+str(base.count(a)))
  base=base.replace(a,b)
 replace('async function dsExcel(assessments,projects,risk,meta,customTables){','async function dsExcel(assessments,projects,risk,meta,customTables){if(!customTables)return V21ExportAuditExcel(assessments,meta);')
 replace('function DSReportDialog({assessments,projects,onClose,initialMode})','function DSReportDialog({assessments,projects,onClose,initialMode,onExcelImport})')
 replace("DH('form',{onSubmit:run},...DSOrgGroups.map(","DH(V21ExcelUpload,{onImport:onExcelImport}),DH('form',{onSubmit:run},...DSOrgGroups.map(")
 replace('[dsImport,setDSImport]=Ia.useState(null);','[dsImport,setDSImport]=Ia.useState(null),[v21Excel,setV21Excel]=Ia.useState(null);')
 replace('function dsExportAll(){', '''async function v21PrepareExcel(file){const oldAudit=localStorage.getItem(nL),oldMeta=localStorage.getItem('didban-report-meta'),oldRegistry=DSRaw.getItem(DSRegistryKey),book=await V21Xlsx.read(file);const draft=V21Exchange.prepare(book,{items:J,current:t,meta:DSReadReportMeta(),metaFields:DSOrgGroups.flatMap(([,fields])=>Object.entries(fields)),names:dcNames,implementationNames:Kt,calendar:V8DateD,now:new Date().toISOString()});iL(JSON.stringify({assessments:draft.assessments}));DSValidateMeta(draft.meta);draft.fileName=file.name;draft.originalAudit=oldAudit;draft.originalMeta=oldMeta;draft.originalRegistry=oldRegistry;draft.organizationChanged=(draft.meta.organization||'')!==(DSCurrent().organization||'');setDSReport(null);setV21Excel(draft)}
function v21ApplyExcel(draft){V21CommitExcel(draft);l(draft.assessments);o(false);L(null);O(null);setV21Excel(null);h('');A('اطلاعات اکسل ممیزی با موفقیت اعمال شد.');setTimeout(()=>A(''),6000)}
function dsExportAll(){''')
 replace('dsReport&&(0,i.jsx)(DSReportDialog,{assessments:t,projects:q,onClose:()=>setDSReport(null),initialMode:dsReport})','v21Excel&&(0,i.jsx)(V21ExcelPreview,{draft:v21Excel,onCancel:()=>setV21Excel(null),onApply:v21ApplyExcel}),dsReport&&(0,i.jsx)(DSReportDialog,{assessments:t,projects:q,onClose:()=>setDSReport(null),initialMode:dsReport,onExcelImport:v21PrepareExcel})')
 # This existing audit key now represents the audit date. Project/RTP deadlines are untouched.
 replace('a[f.id].status<=1||a[f.id].status<3&&Gs(a[f.id].due)&&a[f.id].due<e','a[f.id].status<=1')
 # Audit component copy is escaped in the original bundle. Change only that component.
 a=base.index('function oL(');b=base.index('function ',a+12);component=base[a:b]
 component=re.sub(r'\\u([0-9a-fA-F]{4})',lambda m:chr(int(m[1],16)),component)
 component=component.replace('شکاف‌های بحرانی پیاده‌سازی و اقدام‌های معوق','شکاف‌های بحرانی پیاده‌سازی')
 component=component.replace('، یا وضعیت پایین‌تر از \\xABاجرا شده\\xBB همراه با مهلت اقدام گذشته.','. تاریخ ثبت‌شده، تاریخ ممیزی است و به‌عنوان سررسید اقدام ارزیابی نمی‌شود.')
 component=component.replace('f.due&&f.due<o&&(0,b.jsx)("small",{children:"مهلت اقدام گذشته است"})','f.due&&(0,b.jsx)("small",{children:"تاریخ ممیزی: "+Vs(f.due)})')
 base=base[:a]+component+base[b:]
 # Only the audit form and report labels use this exact text; independent project due labels stay intact.
 base=base.replace('مهلت اقدام','تاریخ ممیزی')
 base=base.replace('، یا اجرای ناکامل با مهلت گذشته است',' است')
 return base
