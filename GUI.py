import itertools
import json
from collections import defaultdict
from pathlib import Path
from nicegui import app, run, ui
from board import Board
from entropyEvaluator import entropyEvaluator
from mlkem_evaluator import mlkemEvaluator
import time
import random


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
    'BOARD': {'label': 'Target Board', 'order': ['PicoW', 'Pico2W','Beetle ESP32-C6'],'yVal':["Energy","Time_ms","avg_cycles","stackUsage"],'Default':[1,0,0]},
    'SECURITY_LVL': {'label': 'Security Level', 'order': ['ML-KEM-512', 'ML-KEM-768', 'ML-KEM-1024'],'yVal':["Energy","Time_ms","avg_cycles","stackUsage"],'Default':[1,1,1]},
    'OPERATIONS': {'label': 'Operation', 'order': ['KEYGEN', 'ENCAP', 'DECAP'],'yVal':["Energy","Time_ms","avg_cycles","stackUsage"],'Default':[1,1,1]},
    'POWER_MODE': {'label': 'Power Mode', 'order': [0, 1, 2],'yVal':["Energy"],'Default':[0,1,0]},
    'OPT_LVL': {'label': 'Optimization Level', 'order': ['O1', 'O2', 'O3'],'yVal':["Energy","Time_ms","avg_cycles"],'Default':[0,1,0]},
    'FREQ_MHZ': {'label': 'Frequency (Mhz)', 'order': [125,120,96,72,48,24],'Unit':'Mhz','yVal':["Energy","Time_ms"],'Default':[1,0,0,0,0,0]},
    'DISABLE_CLOCKS': {'label': 'Disable Clocks', 'order': [0, 1],'yVal':["Energy"],'Default':[0,1]},
    'WAIT_CYCLES':{'label': 'Wait Cycles','yVal':["Energy","Entropy","Time_ms"],'Default':[1]},
}



testOptions = {
    'BOARD': {'label': 'Target Board', 'order': ['PicoW', 'Pico2W','Beetle ESP32-C6'],'yVal':["Energy","Time_ms","avg_cycles","stackUsage"],'Default':[1,0,0]},
    'SECURITY_LVL': {'label': 'Security Level', 'order': ['ML-KEM-512', 'ML-KEM-768', 'ML-KEM-1024'],'yVal':["Energy","Time_ms","avg_cycles","stackUsage"],'Default':[1,1,1]},
    'OPERATIONS': {'label': 'Operation', 'order': ['KEYGEN', 'ENCAP', 'DECAP'],'yVal':["Energy","Time_ms","avg_cycles","stackUsage"],'Default':[1,1,1]},
    'POWER_MODE': {'label': 'Power Mode', 'order': [0, 1, 2],'yVal':["Energy"],'Default':[0,1,0]},
    'OPT_LVL': {'label': 'Optimization Level', 'order': ['O1', 'O2', 'O3'],'yVal':["Energy","Time_ms","avg_cycles"],'Default':[0,1,0]},
    'FREQ_MHZ': {'label': 'Frequency (Mhz)', 'order': [125,120,96,72,48,24],'Unit':'Mhz','yVal':["Energy","Time_ms"],'Default':[1,0,0,0,0,0]},
    'DISABLE_CLOCKS': {'label': 'Disable Clocks', 'order': [0, 1],'yVal':["Energy"],'Default':[0,1]},
    'WAIT_CYCLES':{'label': 'Wait Cycles','yVal':["Energy","Entropy","Time_ms"],'Default':[1]},
    'ENERGY_BASELINES':{'label': 'Energy Baselines','order': ['Active', 'Sleep','Static'],'Default':[0,1,0]},
    'ITERATION_COUNT':{'label': 'Iteration Count','Default':[100]},
    'BASELINE_FREQ':{'label': 'Baseline Freq','Default':[25]},
    'BASELINE_WAIT_MS':{'label': 'Baseline Time (ms)','Default':[25]},
    'UART_PORT':{'label': 'UART Baud Rate','Default':['COM16']},
}

displayVals = {
    'DISABLE_CLOCKS':{
        'values':[0,1],
        'labels':['Clocks On','Clocks Off']
    },
    'POWER_MODE':{
        'values':[0,1,2],
        'labels':['PM0','PM1','PM2']
    },
    'FREQ_MHZ':{
        'values':[125,120,96,72,48,24],
        'labels':['125MHz','120MHz','96MHz','72MHz','48MHz','24MHz']
    }
}

targetBoardOptions = {
    'PicoW':'Pico W',
    'Pico2W':'Pico 2W',
    'ESP32-C6':'Beetle ESP32-C6'
}

OP_DISPLAY = {'gen': 'KEYGEN', 'enc': 'ENCAP', 'dec': 'DECAP'}

selectVar_checkboxes = {}
selectValue_checkboxes = {}
chartOptions = {}
chartOptionsSections = {}
all_results = []

chartGroupingDropdowns = {}

chart = None
file_count_label = None
yMetric = None
yMetricDropdown = None
selectValue_checkboxContainer = None
chartOptionSection = None
selectionCheckBoxesSection = None

testConfigSection = None
testConfiguration = {}

boardConfiguration = {}

test_status_widgets = {}
    
def getOp(opName):
    for k,val in OP_DISPLAY.items():
        if k == opName:
            return val
        if val == opName:
            return k
    return None


def parseResult(data):
    
    return {
        'BOARD': data.get('target_board'),
        'SECURITY_LVL': data.get('algorithm'),
        'OPT_LVL': data.get('OPT_LVL'),
        'POWER_MODE': data.get('POWER_MODE'),
        'DISABLE_CLOCKS': data.get('DISABLE_CLOCKS'),
        'FREQ_MHZ':int(data.get('CPU_FREQ_KHZ'))/1000,
        'OPERATIONS': {op: data[op] for op in ('gen', 'enc', 'dec') if op in data},
        'WAIT_CYCLES': data.get("ROSC_WAIT_CYCLES") if data.get('target_board') == 'PicoW' else data.get("TRNG_WAIT_CYCLES")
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
        rs = parseResult(json.loads(path.read_text()))
        all_results.append(rs)

    file_count_label.set_text(f'Loaded {len(all_results)} file(s)')

    forceVarLimit()
    #addChartOptions()
    ui.notify(f'Loaded {len(all_results)} result file(s)', type='positive')


def get_selected_vars():
    return [var for var, checkbox in selectVar_checkboxes.items() if checkbox.value]

def get_available_values(var):
    """Returns available values taken from uploaded .json files"""
    if not all_results:
        #print("ALL RESULTS EMPTY")
        #Returns default vals if no files selected
        return []

    #print("LEN OF RESULTS =",len(all_results))
    if var != 'OPERATIONS':
        available = {}
        #Gets unique vals for the var across all results
        available = {result[var] for result in all_results if var in result}
        ordered = []
        print(f"\nAvailable Results for {var}:{available}\n")
        if len(available):
            if 'order' in varOptions[var]:
                preferredOrder = varOptions[var]['order']
                #Orders the available values
                ordered = [v for v in preferredOrder if v in available]
            else:
                ordered = sorted(available)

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
    print(f"Getting selected vals for {var}\n")
    #print("selectValue_checkboxes:",selectValue_checkboxes)
    return [val for val in selectValue_checkboxes[var] if selectValue_checkboxes[var][val].value]

def parse_data(group,subgroup,bars,chartOptions_):

    yMetric = yMetricDropdown.value


    totals = defaultdict(float)
    counts = defaultdict(int)

    selectedVars = [group,subgroup,bars]

    groupVals = [val for val in selectValue_checkboxes[group] if selectValue_checkboxes[group][val].value]
    subgroupVals = [val for val in selectValue_checkboxes[subgroup] if selectValue_checkboxes[subgroup][val].value]
    barVals = [val for val in selectValue_checkboxes[bars] if selectValue_checkboxes[bars][val].value]
    
    # print("PARSE_DATA")
    # print("GROUPVALS:",groupVals)
    # print("SUBGROUPVALS:",subgroupVals)
    # print("BARVALS:",barVals)


    validBoards=[]
    validSLs = []
    validOps = []
    validOpts = []
    validPMs = []
    validFreqs = []
    validDC = []

    sumOperations = False
    sumDC = False
    sumFreq = False
    #print("CHART OPTIONS:",chartOptions_)

    if len(chartOptions_):
        if 'BOARD' in chartOptions_:
            validBoards.append(chartOptions_['BOARD'].value)
        else:
            validBoards = get_selected_values('BOARD')

        if 'SECURITY_LVL' in chartOptions_:
            validSLs.append(chartOptions_['SECURITY_LVL'].value)
        else:
            validSLs = get_selected_values('SECURITY_LVL')

        if 'OPERATIONS' in chartOptions_:
            validOps = [getOp(op) for op in chartOptions_['OPERATIONS'] if chartOptions_['OPERATIONS'][op].value]
            sumOperations = True
        else:
            validOps = [getOp(op) for op in get_selected_values('OPERATIONS')]

        if 'OPT_LVL' in chartOptions_:
            validOpts.append(chartOptions_['OPT_LVL'].value)
        else:
            validOpts = get_selected_values('OPT_LVL')

        if yMetric == 'Energy':
            if 'POWER_MODE' in chartOptions_:
                validPMs.append(chartOptions_['POWER_MODE'].value)
            else:
                validPMs = get_selected_values('POWER_MODE')
        else:
            if 'POWER_MODE' in chartOptions_:
                validPMs = [pm for pm in chartOptions_['POWER_MODE'] if chartOptions_['POWER_MODE'][pm].value]
                sumFreq = True
            else:
                validPMs = get_selected_values('POWER_MODE')



        if yMetric == 'Energy':
            #ONLY 1 FREQ
            if 'FREQ_MHZ' in chartOptions_:
                validFreqs.append(chartOptions_['FREQ_MHZ'].value)
            else:
                validFreqs = get_selected_values('FREQ_MHZ')
        else:
            #MULTIPLE
            if 'FREQ_MHZ' in chartOptions_:
                validFreqs = [freq for freq in chartOptions_['FREQ_MHZ'] if chartOptions_['FREQ_MHZ'][freq].value]
                sumFreq = True
            else:
                validFreqs = get_selected_values('FREQ_MHZ')


        if yMetric == 'Energy':
            #ONLY 1 FREQ
            if 'DISABLE_CLOCKS' in chartOptions_:
                validDC.append(chartOptions_['DISABLE_CLOCKS'].value)
            else:
                validDC = get_selected_values('DISABLE_CLOCKS')
        else:
            #MULTIPLE
            if 'DISABLE_CLOCKS' in chartOptions_:
                validDC = [dc for dc in chartOptions_['DISABLE_CLOCKS'] if chartOptions_['DISABLE_CLOCKS'][dc].value]
                sumDC = True
            else:
                validDC = get_selected_values('DISABLE_CLOCKS')
        
    else:
        if not len(validOps):
            validOps = [getOp(op) for op in get_selected_values('OPERATIONS')]
        if not len(validSLs):
            validSLs = get_selected_values('SECURITY_LVL')
        if not len(validBoards):
            validBoards = get_selected_values('BOARD')

    # print("\nParseData: Valid Params:")
    # print("OPERATIONS:",validOps)
    # print("SECURITY_LVLS:",validSLs)
    # print("POWER_MODES:",validPMs)
    # print("OPT_LVL:",validOpts)
    # print("FREQ:",validFreqs)
    # print("DISABLE_CLOCKS:",validDC)

    validCount = 0
    for result in all_results:
        if group != 'OPERATIONS' and result[group] not in groupVals:
            continue
        if subgroup != 'OPERATIONS' and result[subgroup] not in subgroupVals:
            continue
        if bars != 'OPERATIONS' and result[bars] not in barVals:
            continue

        if result['BOARD'] in validBoards:
            if result['SECURITY_LVL'] in validSLs:
                if result['OPT_LVL'] in validOpts:
                    if result['POWER_MODE'] in validPMs:
                        if result['FREQ_MHZ'] in validFreqs:
                            if result['DISABLE_CLOCKS'] in validDC:
                                validCount+=1
                                if sumOperations:
                                    key = tuple(result[var] for var in selectedVars)
                                    matched_op = False

                                    for op_name, op_metrics in result['OPERATIONS'].items():
                                        if op_name in validOps and yMetric in op_metrics:
                                            totals[key] += op_metrics[yMetric]
                                            matched_op = True

                                    # Divide only by the number of matching result files for THIS specific bar
                                    if matched_op:
                                        counts[key] += 1
                                else:
                                    for op_name, op_metrics in result['OPERATIONS'].items():
                                        if op_name in validOps:
                                            if yMetric not in op_metrics:
                                                print(f"yMetric {yMetric} not found in {op_metrics}")
                                                continue
                                            key = tuple(OP_DISPLAY[op_name] if var == 'OPERATIONS' else result[var] for var in selectedVars)
                                            totals[key] += op_metrics[yMetric]
                                            counts[key] += 1

    #print("Num valid results = ",validCount)
    #print("parseData - LEN TOTALS:",len(totals))
    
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
    createValueCheckboxes()
    if len(selectedVars)==3:
        addChartOptions()
    else:
        chartOptionSection.clear()
        chartOptions.clear()
        chart.options.clear()

def updateChartOptions(setOpt=False):
    if setOpt == False:
        addChartOptions() 
    else:
        setVar, dtype = setOpt
        
        chartOptions_ = []
        selectedVars = get_selected_vars()
        for var in varOptions:
                if var not in selectedVars:
                    chartOptions_.append(var)

        for opt in chartOptions:
            if opt != setVar:
                if len(chartOptions[setVar]):
                    print("Updating ChartOptions -",opt)
                    availableVals = {}
                    newOptions = {}
                    if dtype == 'dd':
                        # Dropdown: One Value
                        availableVals = {result[opt] for result in all_results if opt in result and setVar in result and result[setVar] == chartOptions[setVar].value}
                        newOptions={val:getDisplayVal(opt,val) for val in availableVals if len(availableVals)}
                   
                    else:
                        val_ = [v for v in chartOptions[setVar] if chartOptions[setVar][v].value]
                        availableVals = {result[opt] for result in all_results if opt in result and setVar in result and result[setVar] in val_}
                        newOptions={val:getDisplayVal(opt,val) for val in availableVals if len(availableVals)}
                        
                    if len(newOptions):
                        #Check if opt is checkbox -> has section 
                        if opt in chartOptionsSections:
                            prev_checked = {val for val, cb in chartOptions.get(var, {}).items() if cb.value}
                            chartOptions[opt] = {}
                            print("CHART SECTIONS:",chartOptionsSections.keys())
                            chartOptionsSections[opt].clear()
                            with chartOptionsSections[opt]:
                                for val in availableVals:
                                    label = getDisplayVal(opt, val) 
                                    is_checked = (val in prev_checked) if prev_checked else True
                                    cb = ui.checkbox(
                                        label,
                                        value=is_checked,
                                        on_change=lambda e, k=(opt,'cb'):on_chartOption_change(k),
                                    ).props('dense')
                                    chartOptions[opt][val] = cb
                        else:
                            chartOptions[opt].options = newOptions
                            if chartOptions[opt].value not in newOptions:
                                print("Old Val:",chartOptions[opt].value)
                                print("New Options:",newOptions)
                                print(type(chartOptions[opt].value),type(newOptions),chartOptions[opt].value in newOptions)
                                chartOptions[opt].value = next(iter(newOptions), None)




def addChartOptions():
    global checkBoxSection
    selectedVars = get_selected_vars()
    chartOptions_ = []
    
    for var in varOptions:
        if var not in selectedVars:
            chartOptions_.append(var)
    print("Adding chart options:",chartOptions_)
    
    if len(chartOptions_):
        print("Adding Chart Option")
        chartOptionSection.clear()
        chartOptions.clear()
        with chartOptionSection:
            with ui.card().classes('w-full p-4'): 
                with ui.row().classes('gap-4'):
                    for var in chartOptions_:
                        with ui.column().classes('gap-1'):
                            ui.label(var).classes('text-subtitle1 font-bold mb-2')
                            
                            #OPERATIONS = CHECKBOX 
                            
                            if var == 'OPERATIONS' or (var == 'DISABLE_CLOCKS' and yMetricDropdown.value != 'Energy') or (var == 'FREQ_MHZ' and yMetricDropdown.value != 'Energy')  or (var == 'POWER_MODE' and yMetricDropdown.value != 'Energy'):
                                print(var,'-CHECKBOX')
                                checkBoxSection = ui.column().classes('gap-4')
                                with checkBoxSection:
                                    available_vals = get_available_values(var)
                                    if len(available_vals):
                                        chartOptions[var] = {}
                                        chartOptionsSections[var] = checkBoxSection
                                    if var in displayVals:
                                        
                                        #CREATE CHECKBOX FOR EACH AVAILABLE OPERATION
                                        for val in available_vals:
                                            label = getDisplayVal(var,val)#displayVals[var]['labels'][displayVals[var]['values'].index(val)]
                                            cb = ui.checkbox(label, value=True, on_change=lambda e, k=(var,'cb'):on_chartOption_change(k)).props('dense')
                                            chartOptions[var][val] = cb
                                        

                                    else:
                                        #CREATE CHECKBOX FOR EACH AVAILABLE OPERATION
                                        for val in available_vals:
                                            cb = ui.checkbox(val, value=True, on_change=lambda e, k=(var,'cb'):on_chartOption_change(k)).props('dense')
                                            chartOptions[var][val] = cb
                                    
                            else:
                                available_vals = get_available_values(var)
                                
                                if len(available_vals):
                                    print(var,'-DROPDOWN')
                                    chartOptions[var] = {}
                                    with ui.row().classes('gap-4'):
                                        if var in displayVals:
                                            dropDown = ui.select(
                                                #displayVals[var]['labels'][displayVals[var]['values'].index(val)]
                                                options={val:getDisplayVal(var,val) for val in available_vals if available_vals},
                                                value=available_vals[0],
                                                label=f"Select {var}",
                                                on_change=lambda e, k=(var,'dd'):on_chartOption_change(k),
                                            ).classes('min-w-[150px]')
                                            chartOptions[var] = dropDown
                                        else:
                                            dropDown = ui.select(
                                                options={k:k for k in available_vals if available_vals},
                                                value=available_vals[0],
                                                label=f"Select {var}",
                                                on_change=lambda e, k=(var,'dd'):on_chartOption_change(k),
                                            ).classes('min-w-[150px]')
                                            chartOptions[var] = dropDown

    else:
        chartOptionSection.clear()
        chartOptions.clear()

    refresh_chart()

def on_y_change():
    createSelectionCheckBoxes()
    #Refresh X-Axis Variable Checkbox
    forceVarLimit()

    
def on_var_change(x):
    forceVarLimit()
    #createValueCheckboxes()


def on_chartOption_change(chartOpt):
    #get_available_values(var,chartOpt=chartOpt)
    updateChartOptions(setOpt=chartOpt)
    refresh_chart()
    

def on_grouping_change(changed_group):

    print(f"{changed_group} changed to {chartGroupingDropdowns[changed_group].value}")

    def getMissing():
        selectedVars = get_selected_vars()
        selectedGroupVars = [chartGroupingDropdowns[group].value for group in chartGroupingDropdowns]
        for var in selectedVars:
            if var not in selectedGroupVars:
                return var

    for group_ in chartGroupingDropdowns:
        if group_ != changed_group:
            if chartGroupingDropdowns[group_].value == chartGroupingDropdowns[changed_group].value:
                chartGroupingDropdowns[group_].value = getMissing()

    refresh_chart()

def createValueCheckboxes():
    
    print("Creating value checkboxes")

    #Clear the checkbox container and checkboxes
    selectValue_checkboxContainer.clear()
    selectValue_checkboxes.clear()

    selectedVars = get_selected_vars()
    #print("SELECTED VARS:",selectedVars)
    with selectValue_checkboxContainer:
        if not selectedVars:
            ui.label('Select up to 3 X-Axis variables to filter their values.').classes('text-grey-6 text-sm italic')
        else:
            with ui.row().classes('w-full gap-4 wrap'):
                for var in selectedVars:
                    vals = get_available_values(var)
                    selectValue_checkboxes[var] = {}
                    with ui.card().classes('p-3 bg-slate-50 border min-w-44'):
                        ui.label(f"{varOptions[var]['label']}").classes('text-subtitle2 font-bold mb-1')
                        with ui.column().classes('gap-1'):
                            if var in displayVals:
                                for val in vals:
                                    label = getDisplayVal(var,val)#displayVals[var]['labels'][displayVals[var]['values'].index(val)]
                                    checkBox = ui.checkbox(label, value=True, on_change=lambda _: refresh_chart()).props('dense')
                                    selectValue_checkboxes[var][val] = checkBox
                            else:
                                for val in vals:
                                    checkBox = ui.checkbox(val, value=True, on_change=lambda _: refresh_chart()).props('dense')
                                    selectValue_checkboxes[var][val] = checkBox
                if len(selectedVars) == 3:
                    createChartGroupSelection()
                            

def createChartGroupSelection():
    chartGroupingDropdowns.clear()

    selectedVars = get_selected_vars()
    if len(selectedVars) == 3:
        priority = ['BOARD', 'SECURITY_LVL', 'OPERATIONS', 'OPT_LVL', 'POWER_MODE', 'FREQ_MHZ', 'DISABLE_CLOCKS','WAIT_CYCLES']
        ordered = [var for var in priority if var in selectedVars]
        group, subgroup, bar = ordered[0], ordered[1], ordered[2]

        #CREATE DROPDOWNS FOR CHART GROUPING - Group,Subgroup,Bar
        with ui.card().classes('p-3 bg-slate-50 border min-w-44'):
            ui.label(f"Chart Grouping").classes('text-subtitle2 font-bold mb-1')
            with ui.column().classes('gap-1'):
                groupDropdown = ui.select(
                    options={var:var for var in selectedVars},
                    value=group,
                    label='Select Group',
                    on_change=lambda e, k='group': on_grouping_change(k),
                ).classes('w-full')
                subgroupDropdown = ui.select(
                    options={var:var for var in selectedVars},
                    value=subgroup,
                    label='Select Sub-Group',
                    on_change=lambda e, k='subgroup': on_grouping_change(k),
                ).classes('w-full')
                barDropdown = ui.select(
                    options={var:var for var in selectedVars},
                    value=bar,
                    label='Select Bars',
                    on_change=lambda e, k='bar': on_grouping_change(k),
                ).classes('w-full')
                chartGroupingDropdowns['group'] = groupDropdown
                chartGroupingDropdowns['subgroup'] = subgroupDropdown
                chartGroupingDropdowns['bar'] = barDropdown

    def getOptions():
        pass
    
    # yMetricDropdown = ui.select(
    #                 options={
    #                     'stackUsage': 'Stack_Usage',
    #                     'avg_cycles': 'Clock Cycles',
    #                     'Energy': 'Energy usage',
    #                 },
    #                 value='avg_cycles',
    #                 label='Select Y-Axis',
    #                 on_change=on_y_change,
    #             ).classes('w-full')

    # #CREATE DROPDOWNS FOR CHART GROUPING - Group,Subgroup,Bar
    # with ui.card().classes('p-3 bg-slate-50 border min-w-44'):
    #     ui.label(f"Chart Grouping").classes('text-subtitle2 font-bold mb-1')
    #     with ui.column().classes('gap-1'):
    #         groupDropdown = ui.select(
    #             options=getOptions(),
    #             value='avg_cycles',
    #             label='Select Y-Axis',
    #             on_change=on_y_change,
    #         ).classes('w-full')
    








def getDisplayVal(var,val):
    if var in displayVals:
        #print(var,val)
        return displayVals[var]['labels'][displayVals[var]['values'].index(val)]
    return val

def on_op_change():
    pass

def update_chart():  
    yAxis = yMetricDropdown.value
    selected_vars = get_selected_vars()
    chartVars = selected_vars

    if len(selected_vars):
        group = chartGroupingDropdowns['group'].value
        subgroup = chartGroupingDropdowns['subgroup'].value
        bar = chartGroupingDropdowns['bar'].value

        # print("GROUP:",group)
        # print("SUBGROUP:",subgroup)
        # print("BAR:",bar)

        groupVals = get_selected_values(group)
        subgroupVals = get_selected_values(subgroup)
        barVals = get_selected_values(bar)
        if not len(groupVals) or not len(subgroupVals) or not len(barVals):
            return
        group_labels = []
        subgroup_labels = []

        for groupVal in groupVals:
            for i, subgroupVal in enumerate(subgroupVals):
                if subgroup in displayVals:
                    
                    subgroup_labels.append(getDisplayVal(subgroup,subgroupVal))
                else:
                    subgroup_labels.append(subgroupVal)

                mid_idx = len(subgroupVals) // 2
                if group in displayVals:
                    group_labels.append(getDisplayVal(group,groupVal))
                else:
                    group_labels.append(groupVal if i == mid_idx else '')

        print("ChartOptions:",chartOptions)
        all_data = parse_data(group,subgroup,bar,chartOptions)
        # print("ALL DATA:")
        # print(all_data)

        series = [
            {
                'name': getDisplayVal(bar,b_val),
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
    addChartOptions()
    refresh_chart()

   
def refresh_chart():
    print("REFRESHING CHART\n")

    selected = get_selected_vars()
    chart.options.clear()
    if len(selected) == 3:
        d = update_chart()
        if d:
            chart.options.update(d)
            chart.update()



def createSelectionCheckBoxes():
    print("Creating selection checkboxes")
    selectionCheckBoxesSection.clear()
    selectVar_checkboxes.clear()
    with selectionCheckBoxesSection:
        ui.label('3. X-Axis Variables (Choose 3)').classes('text-subtitle1 font-bold')
        with ui.column().classes('gap-1'):
            for var, cfg in varOptions.items():
                print("Creating Selection Checkbox -",var)
                #print("Yval:",yMetricDropdown.value,cfg['yVal'])
                if yMetricDropdown.value in cfg['yVal']:
                    default_checked = var in ('SECURITY_LVL', 'OPERATIONS')
                    checkBox = ui.checkbox(
                        cfg['label'],
                        value=default_checked,
                        on_change=lambda e, k=var: on_var_change(k),
                    )
                    if yMetricDropdown.value != 'Energy' and var == 'DISABLE_CLOCKS':
                        checkBox.disable()
                    selectVar_checkboxes[var] = checkBox
    # print("SELECTION CHECKBOX")
    # print(selectVar_checkboxes)

def resetDefault():
    createTestPage()

def on_testConfig_change():
    pass

async def runTests():
    

    #HELPER FUNCTIONS
    def getVals(var):
        return [val for val in testConfiguration[var] if testConfiguration[var][val].value]
    def openOCD_cfg(board):
        if board == "PicoW":
            return "target/rp2040.cfg"
        elif board == "Pico2W":
            return "target/rp2350.cfg"
    
    def getGPIOConfig():
        gpio_config_def = {
            "gen":{
                "lPort":0,
                "gpio": 15
            },
            "enc":{
                "lPort":1,
                "gpio": 14
            },
            "dec":{
                "lPort":2,
                "gpio": 13
            },
            "baseline":{
                "lPort":3,
                "gpio": 12
            }
        }
        gpio_config_def['gen']['gpio'] = boardConfiguration['GPIO']['Key Generation']['GPIO'].value
        gpio_config_def['gen']['lPort'] = boardConfiguration['GPIO']['Key Generation']['LPORT'].value

        gpio_config_def['enc']['gpio'] = boardConfiguration['GPIO']['Encapsulation']['GPIO'].value
        gpio_config_def['enc']['lPort'] = boardConfiguration['GPIO']['Encapsulation']['LPORT'].value

        gpio_config_def['dec']['gpio'] = boardConfiguration['GPIO']['Decapsulation']['GPIO'].value
        gpio_config_def['dec']['lPort'] = boardConfiguration['GPIO']['Decapsulation']['LPORT'].value
        return gpio_config_def

    
    #BOARD CONFIG
    baud_rate = boardConfiguration['BAUD_RATE'].value
    voltage_mv = boardConfiguration['VOLTAGE'].value
    id = testConfiguration['BOARD'].value

    flashTool = "OpenOCD" if id in ['PicoW','Pico2W'] else 'ESPTool'
    cfg = openOCD_cfg(id)
    gpioConfig = getGPIOConfig()

    #TEST CONFIG
    baseline = 0
    if testConfiguration['ENERGY_BASELINES']['Sleep'].value:
        baseline += 1
    if testConfiguration['ENERGY_BASELINES']['Active'].value:
        baseline += 2
    if testConfiguration['ENERGY_BASELINES']['Static'].value:
        baseline += 4
    if baseline == 0:
        baseline = 8 #SET TO 8 for NONE


    mlkem_op = 0
    if testConfiguration['OPERATIONS']['KEYGEN'].value:
        mlkem_op += 1
    if testConfiguration['OPERATIONS']['ENCAP'].value:
        mlkem_op += 2
    if testConfiguration['OPERATIONS']['DECAP'].value:
        mlkem_op += 4

    if mlkem_op == 0:
        print("MLKEM OPERATION MUST BE CHOSEN")
        pass

    sls = getVals('SECURITY_LVL')
    freqs = getVals('FREQ_MHZ')
    pms = getVals('POWER_MODE')
    opts = getVals('OPT_LVL')
    dc = getVals('DISABLE_CLOCKS')
    ops = getVals('OPERATIONS')

    combinations = list(itertools.product(
        sls, ops, pms, opts, freqs, dc
    ))

    uart_port = testConfiguration['UART_PORT'].value

    rng_wait_cycles = testConfiguration['WAIT_CYCLES'].value
    baseline_time = testConfiguration['BASELINE_WAIT_MS'].value
    baseline_freq = testConfiguration['BASELINE_FREQ'].value
    iterations = testConfiguration['ITERATION_COUNT'].value

    targetBoard = Board(id,voltage_mv,baud_rate,flashTool,cfg,gpioConfig)

    mlkem_eval = mlkemEvaluator(targetBoard,uart_port)
    printTestStatus(combinations)

    for security_lvl in sls:
        for power_mode in pms:
            for cpu_freq in freqs:
                for clockDisabled in dc:
                    for opt_lvl in opts:
                        compileFlags = {
                            'CPU_FREQ_KHZ':cpu_freq,
                            'BASELINE_MODE':baseline,
                            'POWER_MODE':power_mode,
                            'ITERATION_COUNT':iterations,
                            'BASELINE_AVERAGE_FREQ':baseline_freq,
                            'BASELINE_WAIT_MS':baseline_time,
                            'OPT_LVL':opt_lvl,
                            'DISABLE_CLOCKS':clockDisabled,
                            'MLKEM_OP':mlkem_op
                        }
                        if id == 'PicoW':
                            compileFlags['ROSC_WAIT_CYCLES'] = rng_wait_cycles
                              
                        elif id == 'Pico2W':
                            compileFlags['TRNG_WAIT_CYCLES'] = rng_wait_cycles
                        

                        await run.io_bound(mlkem_eval.setCompileFlags, compileFlags)
                        #mlkem_eval.setCompileFlags(compileFlags)
                        #time.sleep(5)
                        if mlkem_op == 1:
                            await run.io_bound(time.sleep, random.random() * 1.15)
                            #mlkem_eval.evaluate(security_lvl,'gen')
                            test_status_widgets[(security_lvl,'KEYGEN',power_mode,opt_lvl,cpu_freq,clockDisabled)].value = True


                        elif mlkem_op == 2:
                            await run.io_bound(time.sleep, random.random() * 1.15)
                            #mlkem_eval.evaluate(security_lvl,'enc')
                            test_status_widgets[(security_lvl,'ENCAP',power_mode,opt_lvl,cpu_freq,clockDisabled)].value = True
                        elif mlkem_op == 3:
                            await run.io_bound(time.sleep, random.random() * 1.15)
                            #mlkem_eval.evaluate(security_lvl,'dec')
                            test_status_widgets[(security_lvl,'DECAP',power_mode,opt_lvl,cpu_freq,clockDisabled)].value = True
                        elif mlkem_op == 7:
                            await run.io_bound(time.sleep, random.random() * 1.15)
                            #mlkem_eval.evaluate(security_lvl,'All')
                            test_status_widgets[(security_lvl,'KEYGEN',power_mode,opt_lvl,cpu_freq,clockDisabled)].value = True
                            test_status_widgets[(security_lvl,'ENCAP',power_mode,opt_lvl,cpu_freq,clockDisabled)].value = True
                            test_status_widgets[(security_lvl,'DECAP',power_mode,opt_lvl,cpu_freq,clockDisabled)].value = True
    ui.notify('All tests completed!', type='positive')
def format_test_row(sl, op, pm, opt, freq, dc):
    """Creates a single status row and returns its status checkbox."""
    sl_str = getDisplayVal('SECURITY_LVL', sl).replace('-', '')  # e.g., 'MLKEM512'
    op_str = getDisplayVal('OPERATIONS', op)                     # e.g., 'All'
    pm_str = getDisplayVal('POWER_MODE', pm)                     # e.g., 'PM1'
    opt_str = getDisplayVal('OPT_LVL', opt)                      # e.g., 'O3'
    freq_str = f"{freq}MHz"

    with ui.row().classes('w-full items-center justify-between p-2 border rounded-lg'):
        with ui.row().classes('items-center gap-2'):
            # Status checkbox (disabled so user can't manually toggle, turns green when done)
            cb = ui.checkbox(value=False).props('dense disable color=green')
            ui.label(f"{sl_str}, {op_str}, {pm_str}, {opt_str} @ {freq_str}").classes('font-mono text-sm')

        # Color-coded clock icon
        if dc == 0:
            ui.icon('schedule', color='green', size='sm').tooltip('Clocks Enabled')
        else:
            ui.icon('timer_off', color='red', size='sm').tooltip('Clocks Disabled')

    return cb

def printTestStatus(combinations):
    statusSection.clear()
    with statusSection:
        if not combinations:
            ui.label('No test combinations selected.').classes('text-grey-6 italic')
            return

        for sl, op, pm, opt, freq, dc in combinations:
            cb = format_test_row(sl, op, pm, opt, freq, dc)
            test_status_widgets[sl,op,pm,opt,freq,dc] = cb


def on_boardConfig_change():
    pass

def updateBoardConfig():
    global boardDialog
    gpios = range(1,28)
    lports = range(0,8)
    default = {
        'Key Generation':{
            'GPIO':15,
            'LPORT':0
        },
        'Encapsulation':{
            'GPIO':14,
            'LPORT':1
        },
        'Decapsulation':{
            'GPIO':13,
            'LPORT':2
        },
        'Baseline':{
            'GPIO':12,
            'LPORT':3
        }
    }
    
    with ui.dialog() as boardDialog, ui.card().classes('w-96 p-4'):
        ui.label('Board Configuration').classes('text-h6 font-bold')
        
        ui.label('UART Buad Rate').classes('text-h8 font-bold')
        number_input = ui.number(
            label='Value',
            value=115200,
            min=1,
            max=(115200*9),
            step=10000,
            precision=0,
            on_change=on_boardConfig_change,
        )
        boardConfiguration['BAUD_RATE'] = number_input

        ui.separator()

        ui.label('Voltage (mV)').classes('text-h8 font-bold')
        number_input = ui.number(
            label='Value',
            value=3300,
            min=3000,
            max=5000,
            step=100,
            precision=0,
            on_change=on_boardConfig_change,
        )        
        boardConfiguration['VOLTAGE'] = number_input
        
        ui.separator()
        boardConfiguration['GPIO'] = {}
        for op in ['Key Generation','Encapsulation','Decapsulation','Baseline']:
            boardConfiguration['GPIO'][op] = {}
            with ui.expansion(op, icon='tune', value=False).classes('w-full border rounded-lg'):
                ui.label(op).classes('text-h6 font-bold')
                ui.label('GPIO Pin').classes('text-h8 font-bold')
                gpioDropdown = ui.select(
                    options={pin:pin for pin in gpios},
                    value=default[op]['GPIO'],
                    label='Select GPIO Pin',
                    on_change=on_boardConfig_change,
                ).classes('w-full')
                boardConfiguration['GPIO'][op]['GPIO'] = gpioDropdown
                ui.separator()
                ui.label('Logic Port').classes('text-h8 font-bold')
                lportDropdown = ui.select(
                    options={port:port for port in lports},
                    value=default[op]['LPORT'],
                    label='Select Logic Port',
                    on_change=on_boardConfig_change,
                ).classes('w-full')
                boardConfiguration['GPIO'][op]['LPORT'] = lportDropdown

        with ui.row().classes('w-full justify-end mt-4'):
            ui.button('Close', on_click=boardDialog.close)

def buildTestConfig():
    testConfigSection.clear()
    testConfiguration.clear()
    with testConfigSection:

        with ui.card().classes('w-96 p-5 gap-4 shrink-0'):
            ui.label('Test Configuration').classes('text-h6 font-bold')
            ui.separator()
            
            boardDropdown = ui.select(
                options=targetBoardOptions,
                value=list(targetBoardOptions.keys())[0],
                label='Select Target Board',
                on_change=on_testConfig_change,
            ).classes('w-full')
            testConfiguration['BOARD'] = boardDropdown
            updateBoardConfig()
            ui.button('Configure', icon='settings', on_click=boardDialog.open).classes('w-full')
            ui.separator()
            other = {}
            for var, cfg in testOptions.items():
                if var != 'BOARD':
                    if not 'order' in cfg:
                        other[var] = cfg
                    else:
                        with ui.expansion(cfg['label'], icon='tune', value=False).classes('w-full border rounded-lg'):
                            testConfiguration[var] = {}
                            with ui.row().classes('w-full gap-1'):
                                ui.label(var).classes('text-h8 font-bold')
                                ui.separator()
                                if 'order' in cfg:
                                    vals = cfg['order']
                                    for val in vals:
                                        
                                        checkBox = ui.checkbox(
                                            getDisplayVal(var,val),
                                            value=cfg['Default'][cfg['order'].index(val)] == 1,
                                            on_change=on_testConfig_change,
                                        )
                                        testConfiguration[var][val] = checkBox
                                         
            if len(other):
                with ui.expansion('Other', icon='tune', value=False).classes('w-full border rounded-lg'):
                    with ui.row().classes('w-full gap-1'):
                        for var, cfg in other.items():
                            if var != 'UART_PORT':
                                with ui.column().classes('w-full gap-1'):
                                    ui.label(cfg['label']).classes('text-h8 font-bold')
                                    number_input = ui.number(
                                        label='Value',
                                        value=cfg['Default'][0],
                                        min=1,
                                        max=10000,
                                        step=1,
                                        precision=0,
                                        on_change=on_testConfig_change,
                                    )
                                    testConfiguration[var] = number_input
                            else:
                                ports = [f'COM{num}' for num in range(1,20)]

                                uartPortDropdown = ui.select(
                                    options={port:port for port in ports},
                                    value='COM16',
                                    label='Select Uart Port',
                                    on_change=on_testConfig_change,
                                ).classes('w-full')
                                testConfiguration[var] = uartPortDropdown
            ui.separator()
            with ui.row().classes('w-full gap-1'):
                ui.button('Run Test', icon='checked', on_click=runTests).classes('w-full')
                ui.button('Reset to default', icon='cached', on_click=buildTestConfig).classes('w-full')
                

def createTestPage():
    global testConfigSection,testConfiguration,statusSection
    with ui.row().classes('w-full max-w-7xl mx-auto p-6 gap-6 items-start no-wrap'):
        testConfigSection = ui.column().classes('w-full max-w-7xl mx-auto p-6 gap-6 items-start no-wrap')
        buildTestConfig()
        with ui.card().classes('w-full p-5 gap-3'):
            ui.label('Test Execution Status').classes('text-h6 font-bold')
            ui.separator()
            statusSection = ui.column().classes('w-full gap-2 max-h-[70vh] overflow-y-auto')
            with statusSection:
                ui.label('Configure parameters and click Run Test to begin.').classes('text-grey-6')

    
def createResultsPage():
    global file_count_label, yMetricDropdown, selectionCheckBoxesSection
    global selectValue_checkboxContainer, chartOptionSection, chart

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
                    'stackUsage': 'Stack Usage',
                    'avg_cycles': 'Clock Cycles',
                    'Energy': 'Energy Usage',
                    'Time_ms':'Execution Time'
                },
                value='avg_cycles',
                label='Select Y-Axis',
                on_change=on_y_change,
            ).classes('w-full')

            ui.separator()

            #---------------------#
            # CHOOSE X-AXIS VARS  #
            #---------------------#
            selectionCheckBoxesSection = ui.card().classes('p-3 bg-slate-50 border min-w-44')
            createSelectionCheckBoxes()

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
            #---------------------#
            # CHART               #
            #---------------------#
            with ui.card().classes('w-full p-4'):
                chartOptionSection = ui.column().classes('w-full')
                chart = ui.echart({}).classes('w-full h-[540px]')

def main():
    
    with ui.tabs().classes('w-full') as tabs:
        test_tab = ui.tab('Testing')
        chart_tab = ui.tab('Results')
    with ui.tab_panels(tabs, value=chart_tab).classes('w-full'):
        with ui.tab_panel(test_tab):
            createTestPage()
        with ui.tab_panel(chart_tab):
            createResultsPage()
            
        

main()
forceVarLimit()

ui.run(title='PQC Chart Maker', native=True, window_size=(1320, 780))

