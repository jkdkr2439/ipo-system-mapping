"""Reviewed mechanism profiles for public evaluation. Never infer meaning from AST."""
from ism.model import Architecture
from ism.static import bind_ref


def pair(snapshot, *, name, frame, first, second, meaning, data_type, projection):
    processes=[]
    for i,(title,source) in enumerate([first,second],1):
        processes.append({'id':f'P{i:04d}','name':title,'operation':title,
            'goal':'Check the declared producer-to-consumer argument handoff','frame':frame,
            'authorship':'Reviewed experiment profile supplied by the authors; semantics not inferred',
            'invariants':['Source revision and data projection remain fixed','Observed delivery does not imply semantic use'],
            'level':1,'parent':None,'inputs':[] if i==1 else ['D0001'],
            'outputs':['D0001'] if i==1 else ['D0002'],'sources':[bind_ref(snapshot,*source)]})
    data=[{'id':'D0001','meaning':meaning,'origin':name+' producer invocation','version':'1',
           'frame':frame,'type':data_type,'projection':projection},
          {'id':'D0002','meaning':'Consumer return value','origin':name+' consumer invocation','version':'1',
           'frame':frame,'type':'JSON'}]
    return Architecture({'schema':'ism/1','project':name,'source_digest':snapshot['source_digest'],
        'processes':processes,'data':data,'edges':[{'id':'E0001','source':'P0001','target':'P0002','kind':'data',
            'data':'D0001','condition':'Producer return value bound to the declared consumer argument in this scenario',
            'claim':'DECLARED'}], 'history':[]})
