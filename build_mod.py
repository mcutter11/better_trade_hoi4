"""Generate HOI4 politics controls and a native companion for the supplied cd8b build."""
from pathlib import Path
import re, subprocess, zipfile, os, hashlib, itertools, sys

here=Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from ai import review
from politics import make_ui
import argparse
parser=argparse.ArgumentParser(description='Build Resource Trade independently using the public plugin header.')
parser.add_argument('--game-dir', type=Path, default=here.parent/'Hearts of Iron IV')
parser.add_argument('--toolchain', type=Path, default=here/'build/w64devkit')
args=parser.parse_args()
build=here/'build'
build.mkdir(exist_ok=True)
game=args.game_dir.resolve()

out=build/'ResourceTrade.zip'
resources = 'oil aluminium rubber tungsten steel chromium coal'.split()
laws = dict(free_trade=80, export_focus=50, limited_exports=25, closed_economy=0)
text=(game/'common/ideas/_economic.txt').read_text(encoding='utf-8-sig')
specials=dict(uncontrolled_exports=25, autarkic_economy=15, autarkic_economy_improved=15)
all_laws={**laws,**specials}
data={}
for law,pct in laws.items():
    section=re.split(r'^\s*'+law+r'\s*=\s*\{', text, flags=re.M)[1]
    block=re.search(r'^\s*modifier\s*=\s*\{([^}]*)\}',section,re.M)[1]
    stats={k:float(v) for k,v in re.findall(r'^\s*(\w+)\s*=\s*([-0-9.]+)',block,re.M)}
    assert round(stats.pop('min_export')*100)==pct
    assert re.search(r'^\s*cost\s*=\s*150\b',section[:section.index(block)],re.M)
    data[pct]=stats
keys=sorted(set().union(*data.values()))
assert len(keys)==9,keys
assert re.findall(r'^\s*(\w+)\s*=\s*\{',(game/'common/resources/00_resources.txt').read_text(),re.M)[1:]==resources
files={}
def put(path,s):
    assert s.count('{')==s.count('}'),path
    files['ui/'+path]=(s.strip()+'\n').encode('utf-8-sig' if path.endswith('.yml') else 'utf-8')
def setvar(k,v):return f'set_variable = {{ {k} = {v} }}\n'
def check(k,v):return f'check_variable = {{ {k} = {v} }}'
def choice(cond,body):return 'if = { limit = { '+cond+' }\n'+body+'}\n'
def effect(k,b):return k+' = {\n'+b+'}\n'
def pretty(s):
    lines=[]
    depth=0
    for line in s.splitlines():
        line=line.strip()
        if not line: continue
        lines.append('    '*max(0,depth-int(line.startswith('}')))+line)
        depth+=line.count('{')-line.count('}')
        assert depth>=0
    assert depth==0
    return '\n'.join(lines)
# Keep the required politics slot occupied without providing any national
# modifiers, export share, market rules or AI incentive to buy another law.
neutral='blt_resource_policy'
idea='''ideas = {
    trade_laws = {
        law = yes
        use_list_view = yes
        blt_resource_policy = {
            picture = free_trade
            cost = 0
            removal_cost = -1
            allowed_to_remove = { always = no }
            cancel_if_invalid = no
            ai_will_do = { factor = 0 }
        }
    }
}'''
put('common/ideas/ResourceTrade_policy.txt',idea)
supported='OR = { '+' '.join('has_idea = '+law for law in [neutral,*all_laws])+' }'
signals=['blt_marker']+['blt_signal_'+r for r in resources]
put('common/modifier_definitions/ResourceTrade_definitions.txt','\n'.join(k+' = { color_type = neutral value_type = number precision = 0 category = country }' for k in signals))
put('common/dynamic_modifiers/ResourceTrade_bonuses.txt',pretty(effect('blt_distribution',
    'enable = { always = yes }\n'+'\n'.join(k+' = '+k+'_value' for k in signals)+'\n'+'\n'.join(k+' = blt_'+k for k in keys))))

# One fixed charge for both human and AI policies, independent of the national law.
effects=effect('resource_trade_charge','add_political_power = -20\n')
# The seven selections now supply the entire modifier. No national offset.
calc=setvar('blt_marker_value',18273)+''.join(setvar('blt_'+key,0) for key in keys)
for i,r in enumerate(resources):
    signal='blt_signal_'+r+'_value'
    calc+=setvar(signal,14100+200*i)
    calc+=f'add_to_variable = {{ {signal} = blt_share_{r} }}\n'
    for pct,stats in data.items():
        if stats:
            changes=''.join(f'add_to_variable = {{ blt_{k} = {v:g} }}\n' for k,v in stats.items())
            calc+=choice(check('blt_share_'+r,pct),changes)
for k in keys:calc+=f'divide_variable = {{ blt_{k} = 7 }}\n'
calc+='''if = {
limit = { NOT = { has_dynamic_modifier = { modifier = blt_distribution } } }
add_dynamic_modifier = { modifier = blt_distribution }
}
force_update_dynamic_modifier = yes
'''
effects+=effect('resource_trade_apply',calc)
# Import each starting law once. Existing custom shares survive an upgrade
# and a later scripted law swap. 15% Autarky uses the nearest available tier.
sync=''
for law,pct in all_laws.items():
    initial=25 if pct==15 else pct
    seed=''.join(setvar('blt_share_'+r,initial) for r in resources)
    swap=f'swap_ideas = {{ remove_idea = {law} add_idea = {neutral} }}\n'
    sync+=choice('has_idea = '+law,choice('NOT = { has_country_flag = blt_ready }',seed)+swap)
for r in resources:
    sync+=choice(check('blt_share_'+r,15),setvar('blt_share_'+r,25))
sync+=choice('has_idea = '+neutral,'set_country_flag = blt_ready\nset_country_flag = blt_direct_shares\nresource_trade_apply = yes\n')
needs_sync='OR = { NOT = { has_idea = '+neutral+' } NOT = { has_country_flag = blt_direct_shares } NOT = { has_dynamic_modifier = { modifier = blt_distribution } } }'
effects+=effect('resource_trade_sync',choice(needs_sync,sync))
ai_script=review(resources,effect,choice,check)
from test_ai import verify, verify_germany, verify_migration
verify_migration(effects,resources,all_laws)
verify_germany(effects,resources,data)
verify(effects+ai_script,resources)
effects+=ai_script
put('common/scripted_effects/ResourceTrade_effects.txt',pretty(effects))
daily=choice(supported+' '+needs_sync,'resource_trade_sync = yes\n')
daily+=choice('is_ai = yes has_country_flag = blt_menu_open','clr_country_flag = blt_menu_open\n')
monthly=choice('is_ai = yes '+supported,'resource_trade_monthly_trade = yes\n')
actions=effect('on_daily',effect('effect',daily))+effect('on_startup',effect('effect',effect('every_country',daily)))
actions+=effect('on_monthly',effect('effect',monthly))
put('common/on_actions/ResourceTrade_schedule.txt',pretty(effect('on_actions',actions)))
loc={'blt_distribution':'Resource Trade','blt_resource_policy':'Resource Trade',
     'blt_resource_policy_desc':'Export shares and their effects are set separately for each resource.'}
for k in signals:loc[k]='Resource trade settings'
gui,scripts=make_ui(resources,laws,supported,loc,effect,check,choice,setvar,data)
put('interface/ResourceTrade_panel.gui',pretty(gui))
put('common/scripted_guis/ResourceTrade_controls.txt',pretty(scripts))
# HOI4 stops reading the file at the first malformed key. Even multiline
# tooltips must occupy exactly one physical line in its localisation format.
def localize(key,value):
    value=value.replace('\r\n','\n').replace('\r','\n').replace('\n',r'\n')
    assert re.fullmatch(r'\w+',key) and '"' not in value
    return f' {key}:0 "{value}"'
localisation='l_english:\n'+'\n'.join(localize(k,v) for k,v in loc.items())
put('localisation/english/ResourceTrade_labels_l_english.yml',localisation)
encoded=next(v for k,v in files.items() if k.endswith('.yml'))
assert encoded.startswith(b'\xef\xbb\xbf')
lines=encoded.decode('utf-8-sig').splitlines()
assert lines[0]=='l_english:' and len(lines)==len(loc)+1
for line,key in zip(lines[1:],loc):
    assert re.fullmatch(r' '+key+r':0 "[^"]+"',line),line
assert loc['resource_trade_open'].startswith('§YResource Trade§!') and loc['resource_trade_title']=='§YResource Trade§!'
print(f'PASS: {len(loc)} localisation entries including the button title, single-line encoding and BOM')
compiler=args.toolchain.resolve()/'bin/g++.exe'
if not compiler.is_file(): parser.error('Provide --toolchain pointing at the w64devkit folder.')
env=dict(os.environ,PATH=os.pathsep.join([str(compiler.parent),str(Path(os.environ['SystemRoot'])/'System32')]))
def compile_cpp(src,target,*extra):
    subprocess.run([compiler,'-std=c++20','-Wall','-Wextra','-Werror','-O2','-static','-s','-Wl,--no-insert-timestamp',*extra,here/src,'-o',build/target],env=env,check=True)
compile_cpp('test.cpp','trade-test.exe')
subprocess.run([build/'trade-test.exe'],check=True)
compile_cpp('resource_trade.cpp','ResourceTrade.dll','-shared')
files['native.plugin']=b'ResourceTrade.dll\n'
files['ResourceTrade.dll']=(build/'ResourceTrade.dll').read_bytes()
binary=(game/'hoi4.exe').read_bytes()
assert hashlib.sha256(binary).hexdigest()=='d4584fdaf6593ca08696715c8fb773a87bde28727c92b6b7f796c9b01aab16fe'
original=bytes.fromhex(''.join(re.findall(r'0x([a-f0-9]{2})',(here/'resource_trade.cpp').read_text().split('original[]={')[1].split('};')[0])))
assert len(original)==35 and binary[0xd21538-0xc00:0xd2155b-0xc00]==original
assert 'slot = trade_laws' in (game/'common/idea_tags/00_idea.txt').read_text()
assert 'politics_tab' in (game/'common/scripted_guis/_documentation.md').read_text()
assert all((game / Path(name).relative_to('ui').parent).is_dir()
           for name in files if name.startswith('ui/'))
assert 'add_political_power = -20' in effects
assert not any(name in effects+scripts+localisation for name in ('blt_price','blt_remainder','blt_threshold','blt_quote'))
assert scripts.count('NOT = { has_political_power < 20 }')==56
assert ai_script.count('NOT = { has_political_power < 20 }')==21
assert 'modifier =' not in idea and 'min_export' not in idea and 'rule =' not in idea
assert 'blt_base' not in effects and 'blt_base' not in scripts
assert sync.count('swap_ideas')==len(all_laws)
assert 'resource_trade_charge' not in sync and 'add_political_power' not in sync
blocks=re.findall(r'if = \{ limit = \{ check_variable = \{ (blt_\w+) = (\d+) \} \}\n(.*?)\n\}\n',calc,re.S)
assert len(blocks)==28
table={}
for field,pct,body in blocks:
    table[field,int(pct)]={k:round(float(v)*1000) for k,v in re.findall(r'add_to_variable = \{ blt_(\w+) = ([-0-9.]+)',body)}
for mix in itertools.combinations_with_replacement(data,7):
    for key in keys:
        actual=sum(table['blt_share_'+r,pct].get(key,0) for r,pct in zip(resources,mix))
        expected=sum(round(1000*data[pct].get(key,0)) for pct in mix)
        assert actual==expected
# Each rendered button must have exactly one script binding. Check that
# percentage controls, tooltip keys and generated resource positions agree.
buttons=set(re.findall(r'buttonType = \{\s*name = "([^"]+)"',gui))
bindings=re.findall(r'\b(\w+)_click = \{',scripts)
assert len(buttons)==len(bindings)==30 and buttons==set(bindings)
assert 'shortcut' not in gui.lower()
assert scripts.count('set_country_flag = blt_menu_open')==1
for token in re.findall(r'(?:pdx_tooltip|buttonText|text) = "([^"]+)"',gui):
    assert token in loc or token=='CLOSE',token
for resource,law in itertools.product(resources,laws):
    assert f'resource_trade_{resource}_{law}_click_enabled' in scripts
assert not any('/decisions/' in path for path in files)
icons=(game/'interface/texticons.gfx').read_text(encoding='utf-8-sig',errors='replace')+(game/'interface/general_stuff.gfx').read_text(encoding='utf-8-sig',errors='replace')
for icon in set(re.findall(r'£(\w+)', ' '.join(loc.values()))):
    assert '"GFX_'+icon+'"' in icons,icon
assert sum(k.endswith('_tip') for k in loc)==28
assert '§G+2.14%§!' in loc['resource_trade_steel_free_trade_tip']
assert '§R+5.71%§!' in loc['resource_trade_rubber_closed_economy_tip']
assert 'resource_trade_monthly_trade = yes' in monthly and 'is_ai = yes' in monthly
assert all('resource_produced@'+r in ai_script and 'resource_consumed@'+r in ai_script for r in resources)
print('PASS: all 28 localized tooltips, referenced icons and AI monthly inputs')
assert not any('blitzlink' in name.lower() for name in files)
assert 'Trade totals' not in localisation and 'blt_summary' not in effects+scripts
assert '£resources_to_market_icon  Set' in loc['resource_trade_open']
from focuses import overrides
files.update(overrides(game,all_laws))
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
    for name,blob in files.items():z.writestr(zipfile.ZipInfo(name),blob,compress_type=zipfile.ZIP_DEFLATED)
print('PASS: cd8b code match, seven resources, neutral slot and direct resource modifiers, 28 choices, fixed 20 PP for player and AI')
print(out)



