"""Run the generated AI effects on small domestic economies without starting HOI4."""
import re
from decimal import Decimal as D

def parse(source):
    tokens=iter(re.findall(r'[{}=<>]|[^\s{}=<>]+',source))
    def block():
        result=[]
        for key in tokens:
            if key=='}': break
            op,value=next(tokens),next(tokens)
            result.append((key,op,block() if value=='{' else value))
        return result
    return {key:value for key,_,value in block()}

def verify(script,resources):
    functions=parse(script)
    def run(v):
        def read(x):
            return v[x] if x in v else D(x)
        def condition(t):
            key,op,arg=t
            if key=='check_variable':return condition(arg[0])
            if key=='AND':return all(map(condition,arg))
            if key=='OR':return any(map(condition,arg))
            if key=='NOT':return not any(map(condition,arg))
            a,b=read(key),read(arg)
            return {'=':a==b,'<':a<b,'>':a>b}[op]
        def execute(body):
            for key,op,arg in body:
                assert op=='='
                if key=='if':
                    assert arg[0][0]=='limit'
                    if all(map(condition,arg[0][2])):execute(arg[1:])
                elif key=='resource_trade_sync':pass
                elif key=='add_political_power':
                    assert arg=='-20' and v['has_political_power']>=20
                    v['has_political_power']+=int(arg)
                elif key=='resource_trade_apply':v['updates']+=1
                elif key in functions:execute(functions[key])
                elif key=='clamp_temp_variable':
                    name=arg[0][2]
                    v[name]=min(read(arg[2][2]),max(read(arg[1][2]),v[name]))
                else:
                    name,_,value=arg[0]
                    x=read(value)
                    if key in ('set_temp_variable','set_variable'):v[name]=x
                    elif key=='subtract_from_temp_variable':v[name]-=x
                    elif key=='divide_temp_variable':v[name]/=x
                    elif key=='multiply_temp_variable':v[name]*=x
                    else:raise AssertionError(key)
        v['updates']=0
        execute(functions['resource_trade_monthly_trade'])
        assert v['updates'] in (0,1)
    def economy(pp):
        v=dict(has_political_power=pp)
        v['modifier@min_export']=D('0')
        for r in resources:
            v['blt_share_'+r]=D(50)
            v['resource_produced@'+r]=D(100)
            v['resource_consumed@'+r]=D(50)
        return v

    for pp in (0,19,20,39,150):
        v=economy(pp)
        v['resource_produced@rubber']=D(0)
        v['resource_consumed@steel']=D(10)
        run(v)
        assert v['blt_share_rubber']==(0 if pp>=20 else 50)
        assert v['blt_share_steel']==(80 if pp==150 else 50)
        assert v['has_political_power']=={0:0,19:19,20:0,39:19,150:110}[pp]
    v['resource_produced@rubber']=D(80)
    run(v)
    assert v['blt_share_rubber']==25
    run(v)
    assert v['updates']==0
    v['resource_produced@rubber']=D(300)
    run(v)
    assert v['blt_share_rubber']==50
    run(v)
    assert v['blt_share_rubber']==80
    v['resource_consumed@rubber']=D(260)
    run(v)
    assert v['blt_share_rubber']==0
    for current in (0,25,50,80):
        for demand in (0,19,20,21,49,50,51,74,75,76,125):
            v=economy(150)
            for r in resources:
                v['blt_share_'+r]=D(current)
                v['resource_consumed@'+r]=D(demand)
            run(v)
            target=max([0]+[x for x in (25,50,80) if 100-x>=demand+(x>current)])
            if target>current:target=next(x for x in (25,50,80) if x>current)
            assert all(v['blt_share_'+r]==target for r in resources)
            assert v['has_political_power']==(150 if current==target else 10)
    v=economy(150)
    v['modifier@min_export']=D('0.1')
    run(v)
    assert v['blt_share_oil']==25
    print('PASS: monthly AI script, PP priority, refinery growth, shortages, parity and external export modifiers')

def verify_germany(script,resources,data):
    """Run the generated modifier arithmetic for the real resource choices."""
    functions=parse(script)
    for shares,expected in [([25]*7,'5.00'),([25]*6+[50],'5.71'),([0]*7,'0.00'),([80]*7,'15.00'),
                            ([80,0,50,50,50,50,50],'9.29')]:
        v={'blt_share_'+r:D(x) for r,x in zip(resources,shares)}
        def apply(body):
            for command,_,args in body:
                if command=='if':
                    test,_,cond=args[0][2][0]
                    if test=='has_idea' or test=='NOT':continue
                    assert test=='check_variable'
                    name,_,value=cond[0]
                    if v[name]==D(value):apply(args[1:])
                elif command=='force_update_dynamic_modifier':continue
                else:
                    name,_,value=args[0]
                    num=v[value] if value in v else D(value)
                    if command=='set_variable':v[name]=num
                    elif command=='add_to_variable':v[name]+=num
                    elif command=='subtract_from_variable':v[name]-=num
                    elif command=='divide_variable':v[name]/=num
                    else:raise AssertionError(command)
        apply(functions['resource_trade_apply'])
        for i,r in enumerate(resources):
            assert v['blt_signal_'+r+'_value']==14100+200*i+shares[i]
        for stat in set().union(*data.values()):
            net=v['blt_'+stat]
            target=sum(D(str(data[x].get(stat,0))) for x in shares)/7
            assert abs(net-target)<D('0.00000001'),(stat,shares,net,target)
        assert f"{v['blt_production_speed_buildings_factor']*100:.2f}"==expected
    print('PASS: no national bonus, all nine effects, combined construction and research totals')

def verify_migration(script,resources,laws):
    sync=parse(script)['resource_trade_sync']
    for original,rate in laws.items():
        for previous in (None,[80,50,0,25,80,0,50]):
            shares=dict(zip(('blt_share_'+r for r in resources),previous or []))
            flags={'blt_ready'} if previous else set()
            ideas={original}
            calls=[]
            def test(item):
                key,_,value=item
                if key=='OR':return any(map(test,value))
                if key=='NOT':return not any(map(test,value))
                if key=='has_idea':return value in ideas
                if key=='has_country_flag':return value in flags
                if key=='has_dynamic_modifier':return previous is not None or bool(calls)
                if key=='check_variable':return shares[value[0][0]]==int(value[0][2])
                raise AssertionError(key)
            def run(block):
                for key,_,v in block:
                    if key=='if':
                        if all(map(test,v[0][2])):run(v[1:])
                    elif key=='set_variable':shares[v[0][0]]=int(v[0][2])
                    elif key=='swap_ideas':
                        ideas.remove(v[0][2])
                        ideas.add(v[1][2])
                    elif key=='set_country_flag':flags.add(v)
                    elif key=='resource_trade_apply':calls.append(key)
                    else:raise AssertionError(key)
            run(sync)
            run(sync)
            assert calls==['resource_trade_apply'] and ideas=={'blt_resource_policy'}
            assert [shares['blt_share_'+r] for r in resources]==(previous or [25 if rate==15 else rate]*7)
    print('PASS: seven starting laws, saved shares, no PP charge or repeated migration')
