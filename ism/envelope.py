"""Inventory selected AST regions while hashing the larger execution source envelope."""
from .model import digest,safe_path
from .static import inventory,sha
from pathlib import Path


def source_envelope(root,mapped_files,envelope_folders):
    root=Path(root).resolve()
    snapshot=inventory(root,mapped_files)
    mapped=set(snapshot['files'])
    for folder in envelope_folders:
        base=safe_path(root,folder)
        for path in sorted(base.rglob('*.py')):
            if path.is_symlink() or '__pycache__' in path.parts:continue
            snapshot['files'][path.relative_to(root).as_posix()]=sha(path)
    snapshot['source_digest']=digest(snapshot['files'])
    snapshot['mapped_ast_files']=sorted(mapped)
    snapshot['scope']='AST symbols only in mapped_ast_files; all files are content-bound execution-envelope Python source. Imports and dynamic data flow are not resolved.'
    return snapshot
