from copy import deepcopy
BASE={
 'horizon':16,'nodeLimit':12000,
 'crews':[{'id':'Cedar','skills':['joinery','finish'],'windows':[[0,8],[10,16]]},{'id':'Birch','skills':['mount','finish'],'windows':[[0,16]]}],
 'stock':{'kit':3,'finish':2},'deliveries':[{'at':6,'material':'kit','quantity':2}],
 'travel':{'North':{'South':2,'East':1},'South':{'North':2,'East':2},'East':{'North':1,'South':2}},
 'jobs':[
 {'id':'A-frame','location':'North','skills':['joinery'],'duration':3,'earliest':0,'latest':6,'priority':8,'materials':{'kit':1}},
 {'id':'B-mount','location':'North','skills':['mount'],'duration':2,'earliest':0,'latest':10,'priority':8,'after':['A-frame'],'materials':{'kit':1}},
 {'id':'C-finish','location':'North','skills':['finish'],'duration':2,'earliest':0,'latest':14,'priority':6,'after':['B-mount'],'materials':{'finish':1}},
 {'id':'D-east','location':'East','skills':['mount'],'duration':3,'earliest':2,'latest':12,'priority':5,'materials':{'kit':1}},
 {'id':'E-south','location':'South','skills':['joinery'],'duration':3,'earliest':8,'latest':16,'priority':7,'materials':{'kit':1}},
 {'id':'F-touchup','location':'South','skills':['finish'],'duration':1,'earliest':8,'latest':16,'priority':2,'after':['E-south'],'materials':{'finish':1}}
 ]}
def presets():
 late=deepcopy(BASE); late['deliveries'][0]['at']=15; late['stock']['kit']=1
 missing=deepcopy(BASE); missing['travel']={}
 skill=deepcopy(BASE); skill['jobs'][0]['skills']=['stone']
 return {'Workshop day':BASE,'Late kits':late,'Unknown travel':missing,'Missing skill':skill}
