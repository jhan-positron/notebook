import re,base64,sys,os
p='/home/jhan/tmp/beyond-standard-llms-2-5-and-2-6.html'
out=sys.argv[1]
s=open(p,encoding='utf-8',errors='replace').read()
for i,m in enumerate(re.finditer(r'data:([a-zA-Z0-9/+.-]+);base64,([A-Za-z0-9+/=]+)',s),1):
    ext=m.group(1).split('/')[-1]
    fn=os.path.join(out,'img%02d.%s'%(i,ext))
    open(fn,'wb').write(base64.b64decode(m.group(2)))
    print(fn,os.path.getsize(fn))
