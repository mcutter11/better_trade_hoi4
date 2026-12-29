"""Politics-tab controls for the stock 1.20.2.1 government grid."""
def make_ui(resources, laws, standard, loc, effect, check, choice, setvar, data):
    loc.update({
        'resource_trade_open':r'§YResource Trade§!\n£resources_to_market_icon  Set export laws for individual resources.\n--------------\n§GClick§! to change §YTrade Laws§!',
        'resource_trade_title':'§YResource Trade§!',
        'resource_trade_hint':'£resources_to_market_icon  Resources to Market      £pol_power  Cost per change  §Y20§!',
        'resource_trade_current':'Current',
        'resource_trade_resource':'Resource',
    })
    def container(name,x,y,w,h,body):
        return effect('containerWindowType',f'''name = "{name}"
position = {{ x = {x} y = {y} }}
size = {{ width = {w} height = {h} }}
'''+body)
    def text(key,x,y,width,font='hoi_16mbs',align='left'):
        return effect('instantTextboxType',f'''name = "{key}_text"
position = {{ x = {x} y = {y} }}
font = "{font}"
text = "{key}"
maxWidth = {width}
maxHeight = 24
format = {align}
alwaystransparent = yes
''')
    def button(key,x,y,sprite,tooltip,label=None):
        body=f'''name = "{key}"
position = {{ x = {x} y = {y} }}
quadTextureSprite = "{sprite}"
clicksound = click_default
pdx_tooltip = "{tooltip}"
'''
        if label:
            body+=f'buttonFont = "hoi_16mbs"\nbuttonText = "{label}"\n'
        return effect('buttonType',body)
    def script(name,visible,actions,triggers=''):
        return effect(name,f'''context_type = player_context
parent_window_token = politics_tab
window_name = "{name}"
ai_enabled = {{ always = no }}
visible = {{ {visible} }}
'''+effect('effects',actions)+effect('triggers',triggers))
    # ideas (0,425), top margin 14, categories (17,0), government
    # ideas grid (17,46), slot 2 at an 80-unit stride. All units scale with HOI4.
    slot=button('resource_trade_open',0,0,'GFX_add_pol_idea_button','resource_trade_open')
    slot+=effect('iconType','''name = "resource_trade_icon"
position = { x = 1 y = 1 }
spriteType = "GFX_idea_free_trade"
alwaystransparent = yes
''')
    gui=container('resource_trade_slot',114,485,63,63,slot)
    toggle=choice('has_country_flag = blt_menu_open','clr_country_flag = blt_menu_open\n')
    toggle+='else = { resource_trade_sync = yes set_country_flag = blt_menu_open }\n'
    scripts=script('resource_trade_slot','is_ai = no '+standard,effect('resource_trade_open_click',toggle))
    panel='background = { name = "Background" quadTextureSprite = "GFX_tiled_plain_bg" }\n'
    panel+=text('resource_trade_title',18,13,405,'hoi_20b')
    panel+=button('resource_trade_close',472,8,'GFX_closebutton','CLOSE')
    panel+=text('resource_trade_hint',18,39,483)
    panel+=text('resource_trade_resource',18,88,108)+text('resource_trade_current',121,88,68,align='center')
    # Use the same source values as the actual country modifiers. Intelligence
    # is expressed in points already. All remaining ratios are percentages.
    rows=[
        ('industrial_capacity_factory','mil_factory','Factory Output',1),
        ('industrial_capacity_dockyard','nav_dockyard_texticon','Dockyard Output',1),
        ('production_speed_buildings_factor','industry_texticon','Construction Speed',1),
        ('research_speed_factor','research_icon','Research Speed',1),
        ('civilian_intel_to_others','text_infiltrate_civilian_token','Civilian intelligence to others',-1),
        ('navy_intel_to_others','text_infiltrate_navy_token','Navy intelligence to others',-1),
        ('lend_lease_tension','convoy_texticon','Lend-lease tension limit',-1),
        ('cic_construction_boost','civ_factory_output','Base construction line speed boost',1),
        ('cic_construction_boost_factor','market_subsidy_small_texticon','Market construction boost multiplier',1)]
    def tooltip(i,r,law,pct):
        lines=[f'§Y{law.replace("_"," ").title()}§!   £resources_strip|{i+1}  {r.title()}',
               f'£resources_to_market_icon  Resources to Market: §Y{pct}%§!',
               '--------------','§YContribution to national modifiers§!']
        for stat,icon,label,benefit in rows:
            value=data[pct].get(stat,0)
            if not value: continue
            color='G' if value*benefit>0 else 'R'
            weighted=value*(1 if stat.endswith('_intel_to_others') else 100)/7
            lines.append(f'£{icon}  {label}: §{color}{weighted:+.2f}%§!')
        lines.extend(['--------------','£pol_power  Political Power Cost: §Y20§!',
                      f'§GClick§! to change the §Y{r.title()}§! trade law.'])
        return r'\n'.join(lines)
    actions=effect('resource_trade_close_click','clr_country_flag = blt_menu_open\n')
    triggers=''
    for col,(law,pct) in enumerate(laws.items()):
        loc['resource_trade_col_'+law]=['Free','Focus','Limited','Closed'][col]
        loc['resource_trade_pct_'+law]=str(pct)+'%'
        panel+=effect('iconType',f'name = "resource_trade_law_{law}"\nposition = {{ x = {215+col*76} y = 61 }}\nspriteType = "GFX_idea_{law}"\nscale = 0.42\nalwaystransparent = yes\n')
        panel+=text('resource_trade_col_'+law,192+col*76,88,71,align='center')
    for i,r in enumerate(resources):
        y=117+38*i
        panel+=effect('iconType',f'''name = "resource_trade_icon_{r}"
position = {{ x = 15 y = {y} }}
spriteType = "GFX_resources_strip"
frame = {i+1}
alwaystransparent = yes
''')
        loc['resource_trade_label_'+r]=r.title()
        loc['resource_trade_current_'+r]='§Y[?blt_share_'+r+'|0]%§!'
        panel+=text('resource_trade_label_'+r,46,y+4,88)
        panel+=text('resource_trade_current_'+r,125,y+4,57,align='center')
        for col,(law,pct) in enumerate(laws.items()):
            key='resource_trade_'+r+'_'+law
            loc[key+'_tip']=tooltip(i,r,law,pct)
            panel+=button(key,192+col*76,y,'GFX_small_button_71x26',key+'_tip','resource_trade_pct_'+law)
            valid='has_country_flag = blt_ready NOT = { '+check('blt_share_'+r,pct)+' } NOT = { has_political_power < 20 }'
            triggers+=effect(key+'_click_enabled',valid+'\n')
            body='resource_trade_charge = yes\n'+setvar('blt_share_'+r,pct)+'resource_trade_apply = yes\n'
            actions+=effect(key+'_click','resource_trade_sync = yes\n'+choice(valid,body))
    gui+=container('resource_trade_panel',15,35,515,390,panel)
    scripts+=script('resource_trade_panel','is_ai = no has_country_flag = blt_menu_open '+standard,actions,triggers)
    assert actions.count('resource_trade_charge = yes')==28 and triggers.count('_click_enabled')==28
    return effect('guiTypes',gui),effect('scripted_gui',scripts)
