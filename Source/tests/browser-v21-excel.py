"""Round-trip the real downloaded XLSX through openpyxl and the production UI."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from openpyxl import load_workbook
from openpyxl.utils.datetime import CALENDAR_MAC_1904
from datetime import datetime
from zipfile import ZipFile,ZIP_DEFLATED
from xml.etree import ElementTree as ET
import argparse,json,os,copy

ap=argparse.ArgumentParser();ap.add_argument('--version',default='21');ap.add_argument('--url',default='http://127.0.0.1:8791/Didban_Amniat_Offline.html');ap.add_argument('--artifacts',default='/workspace/isms-build/v21/validation');args=ap.parse_args();out=Path(args.artifacts);out.mkdir(parents=True,exist_ok=True)
ids=['4.1','4.2','A.5.1','A.5.2','A.5.3','A.5.4','A.5.5','A.5.6']
audit={code:{'id':code,'status':i%5,'compliance':i if i<6 else None,'applicable':i!=6,'reason':'خارج از دامنه' if i==6 else 'مبنای کاربرد','documents':'شاهد '+code+'\nخط دوم & <سند> _x0041_','observations':'مشاهده اولیه','action':'اقدام پیشنهادی','owner':'مسئول اولیه','due':'2026-11-27','reviewer':'ممیز '+code,'correctiveAction':'اقدام قبلی','previousCompliance':str(i%6),'updated':'2026-11-27T08:00:00Z'} for i,code in enumerate(ids)}
meta={'organization':'سازمان آزمون','auditType':'ممیزی داخلی','auditor':'ممیز اصلی','reportNumber':'AUDIT-21','date':'2026-11-27','participants':[{'name':'حاضر محفوظ','role':'مدیر','opening':'بله','closing':'بله'}]}
other={'didban-isms-improvements-v1':[],'didban-risk-independent-v1':{'context':{'scope':'RISK_SENTINEL','accept':4},'assets':[],'risks':[]},'didban-rtp-independent-v2':{'version':2,'revision':0,'records':{'projects':[],'activities':[],'payments':[]},'settings':{'sentinel':'RTP_SENTINEL'},'audit':[]},'didban-bcms-independent-v2':{'version':2,'revision':0,'records':{'assessments':[]},'settings':{'sentinel':'BCMS_SENTINEL'},'audit':[]}}

with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('DIDBAN_CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage']);ctx=b.new_context(viewport={'width':1536,'height':1050},accept_downloads=True);page=ctx.new_page();page.set_default_timeout(10000);errors=[];external=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:external.append(r.url) if not r.url.startswith((args.url.rsplit('/',1)[0],'blob:','data:','file:')) else None);page.goto(args.url)
 assert page.locator('meta[name=didban-version]').get_attribute('content')==args.version
 page.evaluate("seed=>{const key='didban-security-workspaces-v1:default',r=JSON.parse(localStorage.getItem(key));r.projects.push({id:'other-project',title:'پروژه دیگر',organization:'سازمان دیگر',created:new Date().toISOString()});localStorage.setItem(key,JSON.stringify(r));for(const[k,v]of Object.entries(seed))localStorage.setItem('didban-project:default:'+r.activeId+':'+k,JSON.stringify(v));localStorage.setItem('didban-project:default:other-project:didban-isms-offline-v1','OTHER_PROJECT_UNCHANGED')}",{**other,'didban-isms-offline-v1':audit,'didban-report-meta':meta});page.reload()
 def raw(k):return page.evaluate("k=>{const r=JSON.parse(localStorage.getItem('didban-security-workspaces-v1:default'));return localStorage.getItem('didban-project:default:'+r.activeId+':'+k)}",k)
 def snapshot():return page.evaluate('()=>Object.fromEntries(Object.entries(localStorage))')
 def report():page.get_by_role('button',name='گزارش Word و Excel',exact=True).click()
 def export(name):
  try:
   with page.expect_download() as dl:page.get_by_role('button',name='دریافت Excel (.xlsx)',exact=True).click()
  except Exception:
   print('EXPORT DEBUG',errors,page.locator('[role=alert]').all_text_contents(),page.get_by_role('dialog').inner_text()[-1500:],page.locator('input:invalid,select:invalid').evaluate_all('(xs)=>xs.map(x=>[x.name,x.value,x.validationMessage])'),flush=True);raise
  dl.value.save_as(str(out/name));return out/name
 def upload(path):
  if not page.get_by_label('بارگذاری اکسل ممیزی',exact=True).count():report()
  page.get_by_label('بارگذاری اکسل ممیزی',exact=True).set_input_files(str(path))
 def preview():return page.get_by_role('dialog',name='پیش‌نمایش ورود اکسل',exact=True)
 def cancel():page.get_by_label('انصراف ورود اکسل',exact=True).click()
 def close_report():page.get_by_role('button',name='بستن گزارش',exact=True).click()
 report();original=export('original.xlsx');before=snapshot();upload(original);expect(preview()).to_be_visible();assert preview().locator('.v21-excel-counts strong').all_text_contents()==['۰','۰','۰'];cancel();assert snapshot()==before
 w=load_workbook(original);assert w.sheetnames==['اطلاعات گزارش','ممیزی استاندارد','خلاصه وضعیت','__Didban_Audit'];assert w['__Didban_Audit'].sheet_state=='veryHidden';s=w['ممیزی استاندارد'];assert(s.max_row,s.max_column)==(124,18);row={s.cell(i,2).value:i for i in range(2,125)};names=[s.cell(row[code],6).value for code in ids[:6]];impl=[v.formula1.strip('"').split(',') for v in s.data_validations.dataValidation if v.sqref.__str__().startswith('I')][0];assert len(impl)==5;assert s.cell(row['4.1'],15).value=='۱۴۰۵/۰۹/۰۶'
 # Native Excel dates, exact strings, clearing individual fields, independent statuses.
 r=row['4.1'];values={5:'۰۰۱۲۳ ممیز',6:names[4],8:'قابل اعمال',9:impl[4],10:'مبنای جدید',11:'  سند <&> _x0041_\nخط دوم فارسی\nخط سوم  ',12:'مشاهده اصلاح‌شده',13:'',14:'مالک ۰۰۰۷',15:datetime(2026,11,29),16:'اصلاح ممیزی قبل',17:names[0]}
 # openpyxl does not escape literal OOXML _xHHHH_ sequences in inline strings.
 for c,v in values.items():s.cell(r,c,v.replace('_x0041_','_x005F_x0041_') if isinstance(v,str) else v)
 # Modify the old description cell only; the separate fields still contain baseline values.
 r=row['4.2'];s.cell(r,7,s.cell(r,7).value.replace('شاهد 4.2','شاهد ویرایش در شرح').replace('2026-11-27','2026-12-01'))
 # Clear all audit fields; preserve the catalog row and the default applicability.
 r=row['A.5.6']
 for c in [5,6,*range(9,18)]:s.cell(r,c).value=None
 # A new audit, including compliance code zero and a Jalali date.
 r=row['A.5.7']
 for c,v in {5:'ممیز جدید',6:names[0],8:'قابل اعمال',9:impl[0],11:'سند جدید',15:'١٤٠٥/٠٩/٠٨'}.items():s.cell(r,c,v)
 for cells in w['اطلاعات گزارش'].iter_rows(min_row=2):
  if cells[1].value=='سازمان آزمون':cells[1].value='سازمان پس از اکسل'
 # Reverse rows, then exchange whole columns, including their headers.
 data=list(s.values)[1:][::-1]
 for i,vals in enumerate(data,2):
  for j,v in enumerate(vals,1):s.cell(i,j).value=v
 for cells in s.iter_rows():cells[4].value,cells[10].value=cells[10].value,cells[4].value
 edited=out/'edited.xlsx';w.save(edited);upload(edited);expect(preview()).to_be_visible();assert preview().locator('.v21-excel-counts strong').all_text_contents()==['۱','۲','۱'];page.get_by_role('button',name='اعمال اطلاعات اکسل',exact=True).click();expect(preview()).to_have_count(0)
 actual=json.loads(raw('didban-isms-offline-v1'));assert len(actual)==8;assert 'A.5.6' not in actual
 a=actual['4.1'];assert a['reviewer']=='۰۰۱۲۳ ممیز';assert a['status']==4 and a['compliance']==4;assert a['documents']==values[11];assert a['action']=='';assert a['due']=='2026-11-29';assert a['owner']=='مالک ۰۰۰۷';assert a['previousCompliance']=='0';assert actual['4.2']['due']=='2026-12-01';assert actual['4.2']['documents'].startswith('شاهد ویرایش در شرح');assert actual['A.5.7']['compliance']==0 and actual['A.5.7']['status']==0 and actual['A.5.7']['due']=='2026-11-29';assert actual['A.5.5']==audit['A.5.5'];m=json.loads(raw('didban-report-meta'));assert m['organization']=='سازمان پس از اکسل' and m['participants']==meta['participants'];assert all(raw(k)==before[next(key for key in before if key.endswith(':'+k))] for k in other);assert snapshot()['didban-project:default:other-project:didban-isms-offline-v1']=='OTHER_PROJECT_UNCHANGED'
 expected={**audit['4.1'],'reviewer':values[5],'compliance':4,'applicable':True,'status':4,'reason':values[10],'documents':values[11],'observations':values[12],'action':'','owner':values[14],'due':'2026-11-29','correctiveAction':values[16],'previousCompliance':'0'}
 for key,value in expected.items():
  if key!='updated':assert actual['4.1'][key]==value,(key,actual['4.1'][key],value)
 for code in ['A.5.1','A.5.2','A.5.3','A.5.4']:assert actual[code]==audit[code]
 (out/'imported-audit.json').write_text(json.dumps(actual,ensure_ascii=False,indent=2))
 page.reload();assert json.loads(raw('didban-isms-offline-v1'))==actual;report();roundtrip=export('roundtrip.xlsx');upload(roundtrip);expect(preview()).to_be_visible();assert preview().locator('.v21-excel-counts strong').all_text_contents()==['۰','۰','۰'];assert 'مشخصات گزارش تغییری نکرده' in preview().inner_text();cancel()
 print('PASS real XLSX export → openpyxl edit/reorder → preview → import → reload → re-export; all audit fields, six findings, zero/blank, metadata and module isolation',flush=True)
 # Invalid files never change any storage. Formula cached values are never trusted.
 baseline=snapshot()
 def invalid(name,mutate,message):
  wb=load_workbook(roundtrip);mutate(wb);path=out/name;wb.save(path);upload(path);expect(page.locator('.v21-excel-error')).to_contain_text(message);assert snapshot()==baseline;assert preview().count()==0
 invalid('duplicate.xlsx',lambda w:setattr(w['ممیزی استاندارد']['B3'],'value',w['ممیزی استاندارد']['B2'].value),'تکراری')
 invalid('formula.xlsx',lambda w:setattr(w['ممیزی استاندارد']['K2'],'value','=1+1'),'Paste Values')
 invalid('invalid-date.xlsx',lambda w:setattr(w['ممیزی استاندارد']['O2'],'value','۱۴۰۵/۱۳/۰۱'),'تاریخ')
 invalid('missing-row.xlsx',lambda w:w['ممیزی استاندارد'].delete_rows(2),'حذف شده')
 invalid('missing-metadata.xlsx',lambda w:w.remove(w['__Didban_Audit']),'فراداده')
 def conflict(w):
  s=w['ممیزی استاندارد'];s['K2']='سند مستقل متناقض';s['G2']=s['G2'].value.replace('سند <&>','شرح متفاوت <&>')
 invalid('conflict.xlsx',conflict,'تعارض')
 print('PASS invalid IDs, formula, date, missing row/metadata and contradictory fields leave all stored data untouched',flush=True)
 # A storage failure on the second write rolls the first one back.
 upload(edited);expect(preview()).to_be_visible();old=snapshot();page.evaluate("()=>{window._v21Set=Storage.prototype.setItem;window._v21Fail=true;Storage.prototype.setItem=function(k,v){if(window._v21Fail&&k.endsWith(':didban-report-meta')){window._v21Fail=false;throw new DOMException('quota','QuotaExceededError')}return window._v21Set.call(this,k,v)}}");page.get_by_role('button',name='اعمال اطلاعات اکسل',exact=True).click();expect(preview().get_by_role('alert')).to_contain_text('برگردانده شد');assert snapshot()==old;page.evaluate('()=>{Storage.prototype.setItem=window._v21Set}');cancel()
 # Another tab/edit between preview and commit must abort the import.
 upload(edited);expect(preview()).to_be_visible();page.evaluate("()=>{const r=JSON.parse(localStorage.getItem('didban-security-workspaces-v1:default'));const k='didban-project:default:'+r.activeId+':didban-isms-offline-v1';localStorage.setItem(k,localStorage.getItem(k)+' ')}");old=snapshot();page.get_by_role('button',name='اعمال اطلاعات اکسل',exact=True).click();expect(preview().get_by_role('alert')).to_contain_text('تغییر کرده');assert snapshot()==old;cancel();page.reload()
 # Excel's 1904 epoch, used by some Mac workbooks, is read correctly.
 wb=load_workbook(roundtrip);wb.epoch=CALENDAR_MAC_1904;wb['ممیزی استاندارد']['O2']=datetime(2027,1,1);annex_row=next(i for i in range(2,125) if wb['ممیزی استاندارد'].cell(i,2).value=='A.5.1');wb['ممیزی استاندارد'].cell(annex_row,15,datetime(2027,1,1));path=out/'mac1904.xlsx';wb.save(path);upload(path);expect(preview()).to_be_visible();page.get_by_role('button',name='اعمال اطلاعات اکسل',exact=True).click();assert json.loads(raw('didban-isms-offline-v1'))['4.1']['due']=='2027-01-01'
 # Date label in the real audit form, retaining the same old ISO `due` storage key.
 page.locator('[data-standard-dot="A.5.1"]').focus();page.keyboard.press('Enter');expect(page.get_by_label('تاریخ ممیزی',exact=True)).to_have_value('۱۴۰۵/۱۰/۱۱');assert page.get_by_label('مهلت اقدام',exact=True).count()==0;page.get_by_label('تاریخ ممیزی',exact=True).fill('۱۴۰۵/۱۰/۱۲');page.get_by_role('button',name='ذخیره ارزیابی',exact=True).click();assert json.loads(raw('didban-isms-offline-v1'))['A.5.1']['due']=='2027-01-02'
 print('PASS transaction rollback, concurrent-edit protection, Excel 1904 dates, native audit-date label and unchanged due storage key',flush=True)
 report();page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(out/'excel-import-mobile.png'));assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
 # Simulate Excel's shared-string serialization, including a rich-text run.
 page.set_viewport_size({'width':1536,'height':1050});final=export('final.xlsx');ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main';rel='http://schemas.openxmlformats.org/package/2006/relationships';types='http://schemas.openxmlformats.org/package/2006/content-types';shared=ET.Element('{'+ns+'}sst');count=0
 with ZipFile(final) as z:parts={n:z.read(n) for n in z.namelist()}
 for name in list(parts):
  if not name.startswith('xl/worksheets/') or not name.endswith('.xml'):continue
  root=ET.fromstring(parts[name])
  for cell in root.iter('{'+ns+'}c'):
   if cell.get('t')!='inlineStr':continue
   isnode=cell.find('{'+ns+'}is');isnode.tag='{'+ns+'}si';cell.remove(isnode);shared.append(isnode);cell.set('t','s');ET.SubElement(cell,'{'+ns+'}v').text=str(count);count+=1
  parts[name]=ET.tostring(root,encoding='utf-8')
 # One inline text is represented as rich text without changing its value.
 node=shared[0];text=node[0].text or '';node.remove(node[0])
 for piece in [text[:2],text[2:]]:ET.SubElement(ET.SubElement(node,'{'+ns+'}r'),'{'+ns+'}t').text=piece
 shared.set('count',str(count));shared.set('uniqueCount',str(count));parts['xl/sharedStrings.xml']=ET.tostring(shared,encoding='utf-8');root=ET.fromstring(parts['xl/_rels/workbook.xml.rels']);ET.SubElement(root,'{'+rel+'}Relationship',{'Id':'rShared','Type':'http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings','Target':'sharedStrings.xml'});parts['xl/_rels/workbook.xml.rels']=ET.tostring(root,encoding='utf-8');root=ET.fromstring(parts['[Content_Types].xml']);ET.SubElement(root,'{'+types+'}Override',{'PartName':'/xl/sharedStrings.xml','ContentType':'application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml'});parts['[Content_Types].xml']=ET.tostring(root,encoding='utf-8');path=out/'shared-strings.xlsx'
 with ZipFile(path,'w',ZIP_DEFLATED) as z:
  for name,data in parts.items():z.writestr(name,data)
 upload(path);expect(preview()).to_be_visible();assert preview().locator('.v21-excel-counts strong').all_text_contents()==['۰','۰','۰'];cancel()
 # Seven-column v20 layout: decode the old description labels and default auditor.
 wb=load_workbook(original);s=wb['ممیزی استاندارد'];s.delete_cols(8,11);wb.remove(wb['__Didban_Audit'])
 for row in s.iter_rows(min_row=2):
  if row[6].value:row[6].value=row[6].value.replace('تاریخ ممیزی','مهلت اقدام').replace('2026-11-27','۱۴۰۵/۰۹/۰۶')
  else:row[4].value=meta['auditor']
 legacy=out/'legacy-v20.xlsx';wb.save(legacy);upload(legacy);expect(preview()).to_be_visible();assert 'نسخهٔ ۲۰' in preview().inner_text();page.get_by_role('button',name='اعمال اطلاعات اکسل',exact=True).click();records=json.loads(raw('didban-isms-offline-v1'));assert set(records)==set(audit);assert records['4.1']['due']=='2026-11-27';assert records['A.5.5']['applicable']==False
 print('PASS shared strings/rich text and actual v20 seven-column XLSX imports without phantom assessments',flush=True)
 # Cloud Chromium blocks file:// by managed policy. Fulfill the exact local HTML
 # bytes inside Playwright while offline, without a network/server response.
 offline=ctx.new_page();offline.on('pageerror',lambda e:errors.append(str(e)));offline.route('**/offline-fresh.html',lambda route:route.fulfill(content_type='text/html',body=(Path(__file__).resolve().parents[1]/'Didban_Amniat_Offline_Fresh.html').read_bytes()));ctx.set_offline(True);offline.goto(args.url.rsplit('/',1)[0]+'/offline-fresh.html');offline.get_by_role('button',name='گزارش Word و Excel',exact=True).click();offline.get_by_label('بارگذاری اکسل ممیزی',exact=True).set_input_files(str(legacy));expect(offline.get_by_role('dialog',name='پیش‌نمایش ورود اکسل')).to_be_visible();offline.get_by_role('button',name='اعمال اطلاعات اکسل',exact=True).click();offline.reload();stored=offline.evaluate("()=>{const r=JSON.parse(localStorage.getItem('didban-security-workspaces-v1:fresh-v8'));return JSON.parse(localStorage.getItem('didban-project:fresh-v8:'+r.activeId+':didban-isms-offline-v1'))}");assert set(stored)==set(audit);assert stored['4.1']['due']=='2026-11-27';assert not errors,errors;assert not external,external
 print('PASS offline Fresh HTML bytes import and persist with no network/server response',flush=True)
 b.close()
print('PASS browser has no JavaScript errors, no external requests and responsive Excel import',flush=True)
