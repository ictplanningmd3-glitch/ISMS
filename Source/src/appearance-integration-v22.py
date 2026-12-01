"""Appearance routing and display-only palette hooks; storage models stay intact."""
def integrate(base):
 def replace(old,new):
  nonlocal base
  if base.count(old)!=1:raise RuntimeError('v22 integration anchor: '+old[:100]+' count='+str(base.count(old)))
  base=base.replace(old,new,1)
 replace('[v21Excel,setV21Excel]=Ia.useState(null);','[v21Excel,setV21Excel]=Ia.useState(null);Ia.useEffect(()=>{document.documentElement.dataset.v22Module=a;},[a]);')
 replace('["risk","support","rtp","bcms"].includes(a)?"none":undefined','["risk","support","rtp","bcms","settings"].includes(a)?"none":undefined')
 replace(':a==="support"?(0,i.jsx)(DSSupport,',':a==="settings"?DH(V22Settings,{}):a==="support"?(0,i.jsx)(DSSupport,')
 return base
