"""Re-typeset reviewed stored Solar prose. This is NOT fresh report generation."""
from pathlib import Path
import argparse,json,shutil,sys,subprocess
import render_fresh as r
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--pdf',action='store_true');a=p.parse_args()
    if a.out.exists():raise FileExistsError('Preserve existing output')
    a.out.mkdir(parents=True)
    source=ROOT/'report/manuscript.Solar-reviewed.md';fig=json.loads((ROOT/'report/records/render-figures.json').read_text(encoding='utf-8'))
    r.render(source,a.out/'report.docx',ROOT/'report',fig,identity={'name_ko':'벤조카인'},page_limit=None,layout_root=ROOT/'authoring')
    check=r.check_docx(source,a.out/'report.docx',ROOT/'report',fig)
    if not check['pass']:raise ValueError(check)
    record={'mode':'STORED_SOLAR_MANUSCRIPT_LAYOUT_ONLY','new_Solar_calls':0,'DOCX':check,'science_prose_rewritten':False}
    if a.pdf:
        subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'authoring/word_export.ps1'),'-DocxPath',str((a.out/'report.docx').resolve()),'-PdfPath',str((a.out/'report.pdf').resolve()),'-RecordFolder',str((a.out/'word-record').resolve())],check=True)
        record['PDF']=r.check_pdf(source,a.out/'report.pdf',fig,page_limit=None)
        if not record['PDF']['pass']:raise ValueError(record['PDF'])
    (a.out/'layout-only.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main()
