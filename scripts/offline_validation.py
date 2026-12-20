"""Relocated checkout tests; no network, installation or chemical calculations."""
from pathlib import Path
import builtins,io,json,os,socket,sys,tempfile,unittest,importlib.metadata

def child(output,word=False):
    root=Path(__file__).resolve().parents[1]
    allowed=[root.resolve(),Path(sys.prefix).resolve(),Path(sys.base_prefix).resolve()]
    events={'outside_project_reads_blocked':[],'network_attempts_blocked':0}
    orig_builtin,orig_io,orig_connect=builtins.open,io.open,socket.socket.connect
    def guarded(original):
        def open_file(file,*args,**kwargs):
            if isinstance(file,(str,os.PathLike)):
                path=Path(file).resolve()
                if not any(path.is_relative_to(p) for p in allowed):
                    events['outside_project_reads_blocked'].append(path.name)
                    raise PermissionError('Outside checkout/interpreter data read blocked: '+path.name)
            return original(file,*args,**kwargs)
        return open_file
    def no_network(*args,**kwargs):
        events['network_attempts_blocked']+=1
        raise RuntimeError('Offline validation forbids network')
    result={}
    builtins.open,io.open,socket.socket.connect=guarded(orig_builtin),guarded(orig_io),no_network
    try:
        sys.path[:0]=[str(root/'authoring'),str(root/'authoring/writer')]
        import pipeline as p
        import report_pipeline as w
        import render_fresh as r
        costs=[]
        for n in ['offline-A','offline-B']:
            run=root/'validation'/n
            costs.append(p.prepare(root/'inputs/benzocaine.json',run))
            p.verify_prepared(run)
        a,b=[root/'validation'/n for n in ['offline-A','offline-B']]
        hashes=lambda run:{x.name:w.digest(x) for x in (run/'requests').glob('*.json')}
        same=hashes(a)==hashes(b) and p.load(a/'input.json')==p.load(b/'input.json') and p.load(a/'bundle.json')==p.load(b/'bundle.json')
        log=io.StringIO();suite=unittest.defaultTestLoader.discover(str(root/'tests'))
        tests=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
        name='20251312_리야마_벤조카인_최종보고서';source=root/'report/manuscript.Solar-reviewed.md'
        fig=p.load(root/'report/records/render-figures.json')
        docx=r.check_docx(source,root/'report'/(name+'.docx'),root/'report',fig)
        pdf=r.check_pdf(source,root/'report'/(name+'.pdf'),fig,page_limit=None)
        result.update(unit_tests=tests.testsRun,unit_failures=len(tests.failures),unit_errors=len(tests.errors),unit_log=log.getvalue(),DOCX=docx,PDF=pdf,
          prepared_runs=2,prepared_requests_per_run=6,identical_request_bytes=same,new_Solar_calls=0,actual_independent_complete_generations=0,new_model_inferences=0,new_scientific_calculations=0,
          per_generation_upper_USD_VAT=costs[0]['all_six_upper_USD_VAT'],two_generation_upper_USD_VAT=2*costs[0]['all_six_upper_USD_VAT'],project_remaining_USD=costs[0]['project_remaining_USD'],current_full_run_budget_allowed=costs[0]['fits_project_cap'],
          Python_version=sys.version.split()[0],dependencies={n:importlib.metadata.version(n) for n in ['python-docx','markdown-it-py','PyMuPDF','Pillow']},
          Word_scope='Existing final DOCX/PDF were previously exported with Word16. Relocation validates their bytes/content; does not rerun Word or claim a new document generation.',
          original_project_data_dependency=False)
        result['pass']=tests.wasSuccessful() and same and docx['pass'] and pdf['pass'] and not events['outside_project_reads_blocked'] and not events['network_attempts_blocked']
    except Exception as e:
        result.update({'pass':False,'error_type':type(e).__name__,'error':str(e)})
    finally:
        builtins.open,io.open,socket.socket.connect=orig_builtin,orig_io,orig_connect
    result.update(events)
    text=json.dumps(result,ensure_ascii=False,indent=2).replace(str(root),'${CHECKOUT}').replace(str(root).replace('\\','/'),'${CHECKOUT}')
    Path(output).write_text(text,encoding='utf-8')
    return result['pass']
