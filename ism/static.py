"""Python syntax inventory and exact source binding; no inferred semantic truth."""
import ast
import hashlib
from pathlib import Path
import subprocess
from .model import digest, safe_path


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(root, folders=('core','houses','tools')):
    root=Path(root).resolve(); files={}; symbols={}; unresolved=[]; parse_errors=[]
    for folder in folders:
        base=safe_path(root,folder)
        if not base.exists():continue
        for path in ([base] if base.is_file() else sorted(base.rglob('*.py'))):
            if '__pycache__' in path.parts or path.is_symlink():continue
            relative=path.relative_to(root).as_posix();files[relative]=sha(path)
            try:tree=ast.parse(path.read_text(encoding='utf-8-sig'))
            except (SyntaxError,UnicodeError) as error:
                parse_errors.append({'file':relative,'error':type(error).__name__});continue
            class Visitor(ast.NodeVisitor):
                def __init__(self):self.stack=[];self.function_stack=[]
                def visit_ClassDef(self,node):
                    self.stack.append(node.name);self.generic_visit(node);self.stack.pop()
                def visit_FunctionDef(self,node):
                    name='.'.join(self.stack+[node.name]); key=relative+'::'+name
                    params=[a.arg for a in node.args.posonlyargs+node.args.args+node.args.kwonlyargs]
                    calls=[];state_reads=[];state_writes=[]
                    class Body(ast.NodeVisitor):
                        def visit_FunctionDef(self,n):
                            if n is node:
                                for child in n.body:self.visit(child)
                        visit_AsyncFunctionDef=visit_FunctionDef
                        def visit_Call(self,n):calls.append({'expression':ast.unparse(n.func),'line':n.lineno});self.generic_visit(n)
                        def visit_Attribute(self,n):
                            (state_writes if isinstance(n.ctx,ast.Store) else state_reads).append(ast.unparse(n));self.generic_visit(n)
                    Body().visit(node)
                    symbols[key]={'id':key,'file':relative,'symbol':name,'start':node.lineno,'end':node.end_lineno,
                                  'parameters':params,'calls':calls,'attribute_reads':sorted(set(state_reads)),
                                  'attribute_writes':sorted(set(state_writes)),'ast_sha256':digest(ast.dump(node,include_attributes=False))}
                    for call in calls:unresolved.append({'caller':key,**call,'status':'SYNTACTIC_CALL_NOT_RESOLVED'})
                    self.stack.extend([node.name,'<locals>']);self.generic_visit(node);del self.stack[-2:]
                visit_AsyncFunctionDef=visit_FunctionDef
            Visitor().visit(tree)
    try:commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,stderr=subprocess.DEVNULL,text=True).strip()
    except subprocess.CalledProcessError:commit=None
    return {'schema':'ism-static/1','commit':commit,'files':files,'symbols':symbols,'unresolved_calls':unresolved,
            'parse_errors':parse_errors,'source_digest':digest(files),
            'scope':'AST symbols/call expressions; dynamic dispatch, aliasing and semantic data flow are unresolved.'}


def bind_ref(snapshot, file, symbol, *, start=None, end=None):
    s=snapshot['symbols'][file+'::'+symbol]
    start=s['start'] if start is None else start;end=s['end'] if end is None else end
    if not s['start']<=start<=end<=s['end']:raise ValueError('region outside symbol')
    return {'file':file,'symbol':symbol,'start':start,'end':end,'sha256':snapshot['files'][file],
            'ast_sha256':s['ast_sha256'],'commit':snapshot['commit']}


def binding_status(architecture,snapshot):
    result={}
    for p in architecture.processes.values():
        refs=[]
        for r in p['sources']:
            s=snapshot['symbols'].get(r['file']+'::'+r['symbol'])
            status=('MISSING' if s is None else 'STALE' if snapshot['files'].get(r['file'])!=r['sha256'] or
                    s['ast_sha256']!=r['ast_sha256'] else 'INVALID_REGION' if not s['start']<=r['start']<=r['end']<=s['end'] else 'BOUND')
            refs.append({'source':r,'status':status})
        result[p['id']]={'status':'UNBOUND' if not refs else 'BOUND' if all(r['status']=='BOUND' for r in refs) else 'STALE','refs':refs}
    return result
