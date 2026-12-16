import itertools
import json
from collections import defaultdict
from pathlib import Path
from nicegui import app, ui



BOARD_COLORS = {
    'PicoW': '#3b82f6',           # Blue
    'Pico 2W': '#10b981',         # Emerald
    'Beetle ESP32-C6': '#f59e0b', # Amber
}

OP_COLORS = {
    'KEYGEN': '#3b82f6',  # Blue
    'ENCAP': '#10b981',   # Emerald
    'DECAP': '#f59e0b',   # Amber
}


varOptions = {
    'BOARD': {'label': 'Target Board', 'order': ['PicoW', 'Pico2W','Beetle ESP32-C6']},
    'SECURITY_LVL': {'label': 'Security Level', 'order': ['ML-KEM-512', 'ML-KEM-768', 'ML-KEM-1024']},
    'OPERATIONS': {'label': 'Operation', 'order': ['KEYGEN', 'ENCAP', 'DECAP']},
    'POWER_MODE': {'label': 'Power Mode', 'order': [0, 1,2]},
    'OPT_LVL': {'label': 'Optimization Level', 'order': ['O1', 'O2', 'O3']},
    'FREQ_MHZ': {'label': 'Frequency (Mhz)', 'order': ['125','120','96','72','48','24'],'Unit':'Mhz'},
    'DISABLE_CLOCKS': {'label': 'Disable Clocks', 'order': ['Clocks On (0)', 'Clocks Off (1)']}
}

OP_DISPLAY = {'gen': 'KEYGEN', 'enc': 'ENCAP', 'dec': 'DECAP'}

selectVar_checkboxes = {}
selectValue_checkboxes = {}
forcedVar_checkboxes = {}
all_results = []



def parseResult(data):
    
    return {
        'BOARD': data.get('target_board'),
        'SECURITY_LVL': data.get('algorithm'),
        'OPT_LVL': data.get('OPT_LVL'),
        'POWER_MODE': data.get('POWER_MODE'),
        'DISABLE_CLOCKS': data.get('DISABLE_CLOCKS'),
        'FREQ_MHZ':int(data.get('POWER_MODE'))/1000,
        'OPERATIONS': {op: data[op] for op in ('gen', 'enc', 'dec') if op in data},
    }
    

async def select_files():
    file_paths = await app.native.main_window.create_file_dialog(
        allow_multiple=True,
        file_types=('JSON Files (*.json)', 'All Files (*.*)'),
    )
    if not file_paths:
        return

    for p in file_paths:
        path = Path(p)
        all_results.append(parseResult(json.loads(path.read_text())))

    file_count_label.set_text(f'Loaded {len(all_results)} file(s)')
    createValueCheckboxes()

    ui.notify(f'Loaded {len(all_results)} result file(s)', type='positive')


def get_selected_vars():
    return [var for var, checkbox in selectVar_checkboxes.items() if checkbox.value]

def get_available_values(var):
    """Returns available values taken from uploaded .json files"""
    if not all_results:
        print("ALL RESULTS EMPTY")
        #Returns default vals if no files selected
        return varOptions[var]['order']

    print("LEN OF RESULTS =",len(all_results))
    if var != 'OPERATIONS':
        #Gets unique vals for the var across all results
        available = {result[var] for result in all_results if var in result}
        #print(available)
        preferredOrder = varOptions[var]['order']
        #print(preferredOrder)
        #Orders the available values
        ordered = [v for v in preferredOrder if v in available]
        #print(ordered)
        return ordered
    else:
        available = []

        for op in ['gen','enc','dec']:
            for result in all_results:
                if op in result['OPERATIONS']:
                    available.append(OP_DISPLAY[op])
                    break
            #available.append(OP_DISPLAY[op] for result in all_results if op in result['OPERATIONS'])
        print("OPERATION: AVIALBEL LEN:",len(available))
        for x in available:
            print(x)
        preferredOrder = varOptions[var]['order']
        print(preferredOrder)

        ordered = [v for v in preferredOrder if v in available]
        print(ordered)
        return ordered

def get_selected_values(var):
    print("Getting selected vals for",var)
    return [val for val in selectValue_checkboxes[var] if selectValue_checkboxes[var][val].value]

def parse_data(group,subgroup,bars,SL=None,OP=None):

    yMetric = yMetricDropdown.value

    selectedVars = get_selected_vars()

    totals = defaultdict(float)
    counts = defaultdict(int)

    selectedVars = [group,subgroup,bars]
    print("PARSE_DATA")
    print("GROUPVALS:",selectValue_checkboxes[group].keys())
    print("SUBGROUPVALS:",selectValue_checkboxes[subgroup].keys())
    print("BARVALS:",selectValue_checkboxes[bars].keys())

    print("OP:",OP)
    print("SL",SL)

    if OP:
        validOps = OP
    else:
        validOps = group if group == 'OPERATIONS' else subgroup if subgroup == 'OPERATIONS' else bars if bars == 'OPERATIONS' else None
        validOps = get_selected_values(validOps)

    def getOpName(op):
        for opName in OP_DISPLAY:
            if OP_DISPLAY[opName] == op:
                return opName
    print("VALID OPS:",validOps)
    for i, op in enumerate(validOps):    
        validOps[i] = getOpName(op)
    
    

    for result in all_results:
        if (group != 'OPERATIONS' and result[group] in selectValue_checkboxes[group]) or group == 'OPERATIONS':
            if (subgroup != 'OPERATIONS' and result[subgroup] in selectValue_checkboxes[subgroup]) or subgroup == 'OPERATIONS':
                if (bars != 'OPERATIONS' and result[bars] in selectValue_checkboxes[bars]) or bars == "OPERATIONS":
                    #print("ITERATING...")
                    for op_name, op_metrics in result['OPERATIONS'].items():
                        if op_name in validOps:
                            if OP:
                                if yMetric not in op_metrics:
                                    print(f"yMetric {yMetric} not found")
                                    continue
                                key = tuple(result[var] for var in selectedVars)
                                print(f"parseData - Adding {op_name} Clock Cycles:{op_metrics[yMetric]}")
                                totals[key] += op_metrics[yMetric]
                                counts[key] += 1
                            else:
                                if SL:
                                    if result['SECURITY_LVL'] in SL:
                                        pass
                                #print(op_name)
                                if yMetric not in op_metrics:
                                    print(f"yMetric {yMetric} not found")
                                    continue
                                key = tuple(OP_DISPLAY[op_name] if var == 'OPERATIONS' else result[var] for var in selectedVars)
                                totals[key] += op_metrics[yMetric]
                                counts[key] += 1
                        else:
                            print("EXCLUDING",op_name)

    print("LEN TOTALS:",len(totals))
    if OP:
        for key in counts:
            counts[key] = len(all_results)
    
    return {key: round(totals[key] / counts[key], 4) for key in totals}

def forceVarLimit():
    selectedVars = get_selected_vars()
    for var, checkbox in selectVar_checkboxes.items():
        if var == 'DISABLE_CLOCKS' and yMetricDropdown.value != 'Energy':
            checkbox.disable()
        elif var not in selectedVars and len(selectedVars) >= 3:
            checkbox.disable()
        else:
            checkbox.enable()
    addForcedOptions()


def addForcedOptions():
    selectedVars = get_selected_vars()
    forcedVars = []
    if len(selectedVars) == 3:
        if 'OPERATIONS' not in selectedVars: 
            forcedVars.append('OPERATIONS')
        if 'SECURITY_LVL' not in selectedVars:
            forcedVars.append('SECURITY_LVL')
    if len(forcedVars):
        forcedOptionsSection.clear()
        forcedVar_checkboxes.clear()
        with forcedOptionsSection:
            with ui.card().classes('w-full p-4'):
                for var in forcedVars:
                    forcedVar_checkboxes[var] = {}
                    ui.label(var).classes('text-subtitle1 font-bold mb-2')
                    with ui.row().classes('gap-4'):
                        for item in get_available_values(var):
                            cb = ui.checkbox(item, value=True, on_change=refresh_chart).props('dense')
                            forcedVar_checkboxes[var][item] = cb


def on_y_change():
    #Refresh X-Axis Variable Checkbox
    forceVarLimit()
    #Update Chart to use new Y-Axis
    refresh_chart()
    pass

def on_var_change(x):
    forceVarLimit()
    createValueCheckboxes()
    refresh_chart()
    pass


def createValueCheckboxes():
    
    print("Creating value checkboxes")
    #Clear the checkbox container and checkboxes
    selectValue_checkboxContainer.clear()
    selectValue_checkboxes.clear()
    

    selectedVars = get_selected_vars()
    print("SELECTED VARS:",selectedVars)
    with selectValue_checkboxContainer:
        if not selectedVars:
            ui.label('Select up to 3 X-Axis variables to filter their values.').classes('text-grey-6 text-sm italic')
        else:
            with ui.row().classes('w-full gap-4 wrap'):
                for var in selectedVars:
                    vals = get_available_values(var)
                    print(var,vals)
                    selectValue_checkboxes[var] = {}
                    with ui.card().classes('p-3 bg-slate-50 border min-w-44'):
                        ui.label(f"{varOptions[var]['label']}").classes('text-subtitle2 font-bold mb-1')
                        with ui.column().classes('gap-1'):
                            for val in vals:
                                #is_checked = (var not in prev_selections) or (v in prev_selections[var])
                                checkBox = ui.checkbox(val, value=True, on_change=lambda _: refresh_chart()).props('dense')
                                selectValue_checkboxes[var][val] = checkBox
                            



def on_op_change():
    pass

def update_chart():  

    yAxis = yMetricDropdown.value

    selected_vars = get_selected_vars()

    #Has selected vars and vals
    PM = None
    OPT = None
    SL = None
    OP = None
    BOARD = None
    FREQ = None


    def refesh(options):
        global PM,OPT,SL,OP,FREQ,BOARD
        PM = 'POWER_MODE' in selected_vars
        OPT = 'OPT_LVL' in selected_vars
        SL = 'SECURITY_LVL' in selected_vars
        OP = 'OPERATIONS' in selected_vars
        BOARD = 'BOARD' in selected_vars
        FREQ = 'FREQ_MHZ' in selected_vars

    refesh(selected_vars)

    # if not SL and not OP:
    #     raise KeyError("OPERATION or SECURITY_LVL must be chosen!")
    
    if not SL:
        #Add checklist for security_lvl
        # with ui.column().classes('gap-1'):
        #     for securityLVL in get_available_values('SECURITY_LVL'):
        #         checkBox = ui.checkbox(securityLVL, value=True, on_change=lambda _: refresh_chart()).props('dense')
        pass

    elif not OP:
        #Add Checklist for operations
        # with ui.column().classes('gap-1'):
        #     for op in get_available_values('OPERATIONS'):
        #         checkBox = ui.checkbox(op, value=True, on_change=lambda _: refresh_chart()).props('dense')
        pass
    
    if PM and OPT:
        group = 'SECURITY_LVL'
        subGroup = 'POWER_MODE'
        bars = 'OPT_LVL'

    if len(selected_vars) == 3:
        options = selected_vars

        print("OPTIONS:",options)
        group = None
        subgroup = None
        bars = None

        if not BOARD:
            #Add dropdown for Board
            pass
        if not SL:
            #Add checkbox for SL
            pass
        if not OP:
            #Add checkbox for OP
            pass

        if BOARD:
            group = 'BOARD'
        elif SL:
            group = 'SECURITY_LVL'
        elif OP:
            group = 'OPERATIONS'

        if group:
            options.remove(group)
            refesh(options)
            if SL:
                subgroup = 'SECURITY_LVL'
            elif OP:
                subgroup = 'OPERATIONS'
            elif PM:
                subgroup = 'POWER_MODE'
            elif OPT:
                subgroup = 'OPT_LVL'

            if subgroup:
                options.remove(subgroup)
                refesh(options)
                bars = options[0]
            else:
                subgroup = options[0]
                bars = options[1]
        else:
            group = options[0]
            subgroup = options[1]
            bars = options[2]


        print("GROUP:",group)
        print("SUBGROUP:",subgroup)
        print("BARS:",bars)

        groupVals = get_selected_values(group)
        subgroupVals = get_selected_values(subgroup)
        barVals = get_selected_values(bars)

        # print(f"OUTER_VAL:{groupVals}")
        # print(f"SUBGROUP_VALS:{subgroupVals}")
        # print(f"BARS:{barVals}")

        # print("GROUP:",group)
        # print("SUBGROUP:",subgroup)
        # print("BARS:",bars)

        if not(len(groupVals)) or not(len(subgroupVals)) or not(len(barVals)):
            pass
        
        group_labels = []
        subgroup_labels = []
        for groupVal in groupVals:
            for i, subgroupVal in enumerate(subgroupVals):
                subgroup_labels.append(subgroupVal)
                mid_idx = len(subgroupVals) // 2
                group_labels.append(groupVal if i == mid_idx else '')

        if len(forcedVar_checkboxes):
            print("updateChart() - FORCED_CHECKBOXES:",forcedVar_checkboxes)
            if 'SECURITY_LVL' in forcedVar_checkboxes and 'OPERATIONS' not in forcedVar_checkboxes:
                checkedSL = [k for k, cb in forcedVar_checkboxes.get('SECURITY_LVL', {}).items() if cb.value]
                all_data = parse_data(group,subgroup,bars,SL=checkedSL)
            elif not 'SECURITY_LVL' in forcedVar_checkboxes and 'OPERATIONS' in forcedVar_checkboxes:
                checked_op = [k for k, cb in forcedVar_checkboxes.get('OPERATIONS', {}).items() if cb.value]

                all_data = parse_data(group,subgroup,bars,OP=checked_op)
            else:
                checkedSL = [k for k, cb in forcedVar_checkboxes.get('SECURITY_LVL', {}).items() if cb.value]
                checked_op = [k for k, cb in forcedVar_checkboxes.get('OPERATIONS', {}).items() if cb.value]

                all_data = parse_data(group,subgroup,bars,SL=checkedSL,OP=checked_op)

        else:
            all_data = parse_data(group,subgroup,bars)



        print("ALL DATA:")
        print(all_data)
        
        series = [
            {
                'name': b_val,
                'type': 'bar',
                'barGap': '10%',
                'barCategoryGap': '25%',
                'itemStyle': {'color': OP_COLORS.get(b_val)},
                'data': [all_data.get((g, sub, b_val), 0) for g in groupVals for sub in subgroupVals],
            }
            for b_val in barVals
        ]
        x_axes = [
            {
                'type': 'category',
                'data': subgroup_labels,
                'axisTick': {'alignWithLabel': True},
                'axisLabel': {'interval': 0, 'fontSize': 12},
            },
            {
                'type': 'category',
                'position': 'bottom',
                'offset': 28,
                'data': group_labels,
                'axisLine': {'show': False},
                'axisTick': {'show': True, 'length': 35, 'interval': len(subgroupVals)-1},
                'axisLabel': {'interval': 0, 'fontWeight': 'bold', 'fontSize': 13},
            },
        ]
        return {
            'tooltip': {'trigger': 'axis', 'axisPointer': {'type': 'shadow'}},
            'legend': {'top': 10},
            'grid': {'left': '8%', 'right': '4%', 'bottom': '18%', 'containLabel': True},
            'xAxis': x_axes,
            'yAxis': {'type': 'value', 'name': yAxis, 'nameLocation': 'middle', 'nameGap': 60},
            'series': series,
        }

    return None

def reset_files():
    all_results.clear()
    file_count_label.set_text(f' No files loaded')
    createValueCheckboxes()
   
def refresh_chart():
    print("REFRESHING CHART\n")
    selected = [k for k, cb in selectVar_checkboxes.items() if cb.value]
    metric_key = yMetricDropdown.value
    metric_label = yMetricDropdown.options[metric_key]

    chart.options.clear()
    chart.options.update(update_chart())
    chart.update()


def main():
    global chart,file_count_label,yMetric,selectValue_checkboxContainer,forcedOptionsSection,yMetricDropdown
    # --- UI LAYOUT ---
    with ui.row().classes('w-full max-w-7xl mx-auto p-6 gap-6 items-start no-wrap'):
        #-------------#
        # LEFT PANEL  #
        #-------------#
        with ui.card().classes('w-80 p-5 gap-4 shrink-0'):
            #-----------------#
            # UPLOAD RESULTS  #
            #-----------------#
            ui.label('1. Results Upload').classes('text-h6 font-bold')
            ui.button('Select Result Files', icon='folder_open', on_click=select_files).classes('w-full')
            ui.button('RESET FILES', icon='refresh', on_click=reset_files).classes('w-full')
            file_count_label = ui.label('No files loaded').classes('text-xs text-grey-7')

            ui.separator()

            #-----------------#
            # CHOOSE Y-AXIS   #
            #-----------------#
            ui.label('2. Y-Axis Metric').classes('text-subtitle1 font-bold')
            yMetricDropdown = ui.select(
                options={
                    'stackUsage': 'Stack_Usage',
                    'avg_cycles': 'Clock Cycles',
                    'Energy': 'Energy usage',
                },
                value='avg_cycles',
                label='Select Y-Axis',
                on_change=on_y_change,
            ).classes('w-full')

            ui.separator()

            #---------------------#
            # CHOOSE X-AXIS VARS  #
            #---------------------#

            ui.label('3. X-Axis Variables (Max 3)').classes('text-subtitle1 font-bold')
            with ui.column().classes('gap-1'):
                for var, cfg in varOptions.items():
                    default_checked = var in ('SECURITY_LVL', 'OPERATIONS')
                    checkBox = ui.checkbox(
                        cfg['label'],
                        value=default_checked,
                        on_change=lambda e, k=var: on_var_change(k),
                    )
                    if var == 'disable_clocks':
                        checkBox.disable()
                    selectVar_checkboxes[var] = checkBox
            

        #---------------------#
        # RIGHT PANEL         #
        #---------------------#
        with ui.column().classes('flex-1 gap-4'):
            #---------------------#
            # FILTER VARIABLES    #
            #---------------------# 
            with ui.card().classes('w-full p-4'):
                ui.label('4. Filter Selected X-Axis Values').classes('text-subtitle1 font-bold mb-2')
                selectValue_checkboxContainer = ui.column().classes('w-full')

            with ui.card().classes('w-full p-4'):
                forcedOptionsSection = ui.column().classes('w-full')
                chart = ui.echart({}).classes('w-full h-[540px]')

main()
forceVarLimit()
createValueCheckboxes()

ui.run(title='PQC Chart Maker', native=True, window_size=(1320, 780))