"""Расставляет ударения в сценарии: .stress/bin/python stress.py 0017-id
Пишет поле say со знаком ударения после гласной. Реплики, где say уже размечен, не трогает.
Омографы (за́мок/замо́к, все/всё) программа путает: результат обязательно прочитать глазами и поправить say."""
import json,re,sys
from silero_stress import load_accentor
A='\u0301';V='аеёиоуыэюя';acc=load_accentor()
def mark(x):
    def w(m):
        s=m[0];p=s.replace('+','')
        if sum(c in V for c in p.lower())<2 or 'ё' in p.lower():return p   # один слог или ё: знак не нужен
        return re.sub(r'\+(.)',lambda k:k[1]+A,s)
    return re.sub(r'[а-яё+]+',w,acc(x),flags=re.I)
f=f'episodes/{sys.argv[1]}.json';e=json.load(open(f))
for i,l in enumerate(e['lines']):
    s=l.get('say') or l['text'].replace('*','')
    if A not in s:l['say']=mark(s)
    print(i,l['who'],l['say'])
def row(l):return '  '+json.dumps(l,ensure_ascii=False,separators=(',',':'))
h={k:v for k,v in e.items() if k!='lines'}
open(f,'w').write('{\n'+''.join(f' {json.dumps(k,ensure_ascii=False)}: {json.dumps(v,ensure_ascii=False)},\n' for k,v in h.items())+' "lines": [\n'+',\n'.join(map(row,e['lines']))+'\n ]\n}\n')
