"""Generate a monthly, country-scoped HOI4 policy review."""

TIERS=(0,25,50,80)
CURRENT=TIERS

def review(resources, effect, choice, check):
    def assign(name,value):
        return f'set_temp_variable = {{ {name} = {value} }}\n'
    def test(name,op,value):
        return f'check_variable = {{ {name} {op} {value} }}'
    def operation(kind,name,value):
        return f'{kind}_temp_variable = {{ {name} = {value} }}\n'

    # Evaluate all seven against the same economic snapshot. Do not count
    # imports as domestic output, or the current policy's exports as demand.
    plan=assign('blt_target',0)
    for rate in TIERS[1:]:
        plan+=assign('blt_remaining',(100-rate)/100)
        plan+=operation('subtract_from','blt_remaining','blt_external')
        plan+='clamp_temp_variable = { var = blt_remaining min = 0 max = 1 }\n'
        plan+=operation('multiply','blt_remaining','blt_output')
        plan+=operation('subtract_from','blt_remaining','blt_demand')
        # One unit of spare capacity to open. Keep an existing share at parity.
        viable='OR = { '+test('blt_remaining','>',0.999)+' AND = { NOT = { '+test('resource_trade_current','<',rate)+' } NOT = { '+test('blt_remaining','<',0)+' } } }'
        plan+=choice(test('blt_output','>',0)+' '+viable,assign('blt_target',rate))
    for rate in CURRENT[:-1]:
        step=next(x for x in TIERS if x>rate)
        plan+=choice(check('resource_trade_current',rate)+' '+test('blt_target','>',step),assign('blt_target',step))
    # Prioritize threatened industries over liberalization and idle resources.
    plan+=assign('blt_priority',0)
    plan+=choice(test('blt_target','<','resource_trade_current'),assign('blt_priority',1)+
                 choice(check('blt_output',0)+' '+check('blt_demand',0),assign('blt_priority',3)))
    plan+=choice(test('blt_target','>','resource_trade_current'),assign('blt_priority',2))
    script=effect('resource_trade_plan_resource',plan)
    body='resource_trade_sync = yes\n'+assign('blt_changed',0)
    body+=assign('blt_external','modifier@min_export')
    for r in resources:
        body+=assign('blt_output','resource_produced@'+r)
        body+=assign('blt_demand','resource_consumed@'+r)
        body+=assign('resource_trade_current','blt_share_'+r)
        body+='resource_trade_plan_resource = yes\n'
        body+=assign('blt_goal_'+r,'blt_target')+assign('blt_rank_'+r,'blt_priority')
    for priority in (1,2,3):
        for r in resources:
            can_pay='NOT = { has_political_power < 20 }'
            body+=choice(check('blt_rank_'+r,priority)+' '+can_pay,
                         'resource_trade_charge = yes\n'+f'set_variable = {{ blt_share_{r} = blt_goal_{r} }}\n'+assign('blt_changed',1))
    body+=choice(check('blt_changed',1),'resource_trade_apply = yes\n')
    return script+effect('resource_trade_monthly_trade',body)

