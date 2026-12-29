"""Build version-pinned focus overrides from the supplied game copy."""
import hashlib
from pathlib import Path
import re

# Inclusive lines in cd8b. Replace complete law-specific alternatives once.
BRANCHES = {
    'baltic_shared': [(1072,1098)], 'belgium': [(7892,7900)],
    'china_communist_sea': [(9831,9839)], 'germany': [(1775,1776),(2452,2463)],
    'iraq': [(109,126)], 'latvia': [(526,529)],
    'paraguay_uruguay_shared_branch': [(1711,1724)],
    'poland': [(15551,15559),(15606,15614)], 'romania_ttbe': [(11727,11734)],
    'spain': [(3452,3457),(8138,8143)], 'turkey': [(764,769),(4277,4316)],
    'uk': [(12032,12038)], 'usa': [(3181,3186)]
}
REWARD = b'add_political_power = 140 # Resource Trade'
def active(data):
    return re.sub(rb'#[^\r\n]*',b'',data)

def overrides(game,laws):
    folder=game/'common/national_focus'
    law=rb'\b(?:'+b'|'.join(k.encode() for k in laws)+rb')\b'
    assignment=re.compile(rb'\b(?:add|remove)_ideas?\s*=\s*(?:\{\s*)?'+law)
    result={}
    counts={}
    trees=sorted(folder.glob('*.txt'))
    for path in trees:
        original=path.read_bytes()
        name=path.stem
        lines=original.splitlines(keepends=True)
        def replace(start,end,value):
            block=active(b''.join(lines[start-1:end]))
            assert re.search(law,block) and block.count(b'{')==block.count(b'}'),(name,start)
            first=lines[start-1]
            lines[start-1]=re.match(rb'[ \t]*',first)[0]+value+(b'\r\n' if first.endswith(b'\r\n') else b'\n')
            for i in range(start,end): lines[i]=b''
        for start,end in BRANCHES.get(name,()):
            assert assignment.search(active(b''.join(lines[start-1:end])))
            replace(start,end,REWARD)
        if name=='netherlands':
            for i,resource in [(147,b'oil'),(221,b'aluminium'),(1443,b'oil'),(1540,b'aluminium')]:
                replace(i-1,i+2,b'check_variable = { blt_share_'+resource+b' > 25 }')
        if name=='poland':
            # The neutral slot must not automatically bypass both Danzig routes.
            for i in (15248,15427):
                replace(i,i,b'OR = { has_idea = uncontrolled_exports has_idea = blt_resource_policy }')
        if name=='persia':
            replace(9949,9949,b'always = no')
        for i,line in enumerate(lines,1):
            if re.fullmatch(rb'\s*add_ideas\s*=\s*'+law+rb'\s*',active(line)):
                replace(i,i,REWARD)
        data=b''.join(lines)
        assert not assignment.search(active(data)),name
        if data==original: continue
        assert re.findall(rb'\bid\s*=\s*\w+',data)==re.findall(rb'\bid\s*=\s*\w+',original)
        counts[path.name]=data.count(REWARD)
        result['data/common/national_focus/'+path.name]=data
    pinned=Path(__file__).with_name('focus_hashes.txt')
    hashes=''.join(hashlib.sha256((folder/n).read_bytes()).hexdigest()+'  '+n+'\n' for n in sorted(counts))
    assert hashes==pinned.read_text(), 'Focus source changed. Review overrides against cd8b.'
    print('Scanned',len(trees),'focus files, overrode',len(counts),'files with',sum(counts.values()),'payments')
    result['data/descriptor.mod']=b'name="Resource Trade"\nsupported_version="1.20.*"\n'
    return result
