import json
from nicegui import app, ui

all_data = []

X_OPTIONS = {
    'TargetBoard': 'Board',
    'Security_Level': 'Security Level',
    'Operation': 'Operations',
    'OPT_LVL': 'Optimization Level',
    'POWER_MODE': 'Power Mode',
}

# Stores the sets parsed from your JSON files
available_sets = {
    'TargetBoard': set(),
    'Security_Level': set(),
    'Operation': set(),
    'OPT_LVL': set(),
    'POWER_MODE': set(),
}

# Tracks checked X-axis variables (max 3) and their chosen values (max 3 each)
selected_x_vars = ['Security_Level', 'Operation', 'OPT_LVL']
selected_x_values = {k: [] for k in X_OPTIONS}

def reset_chart():
    chart.options['xAxis']['data'] = []
    chart.options['series'] = []
    chart.update()
    ui.notify('Chart cleared')

import itertools

import itertools

import itertools

import itertools

COLORS = ['#2563eb', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#06b6d4']
OP_LABELS = {'gen': 'KEYGEN', 'enc': 'ENCAP', 'dec': 'DECAP'}


def get_board(result: dict) -> str:
    return str(result.get('board') or result.get('BOARD') or 'PicoW')


def format_label(var_key: str, val) -> str:
    if var_key == 'Operation':
        return OP_LABELS.get(val, str(val))
    if var_key == 'POWER_MODE':
        return f'PM {val}'
    if var_key == 'OPT_LVL':
        return f'Opt {val}'
    return str(val)


def createChart(x_vars, x_values):
    metric_key = yOption.value  # 'avg_cycles' or 'Energy'

    # 1. Decide X-Axis Groups vs. Colored Series
    active_vars = [
        v for v in ['TargetBoard', 'Operation', 'Security_Level', 'OPT_LVL', 'POWER_MODE']
        if v in x_vars and x_values.get(v)
    ]

    if 'OPT_LVL' in active_vars and 'POWER_MODE' in active_vars:
        series_vars = ['POWER_MODE']
        group_vars = [v for v in ['TargetBoard', 'Operation', 'Security_Level', 'OPT_LVL'] if v in active_vars]
    else:
        series_vars = [v for v in ['OPT_LVL', 'POWER_MODE'] if v in active_vars]
        group_vars = [v for v in ['TargetBoard', 'Operation', 'Security_Level'] if v in active_vars]

    # 2. Build X-Axis combinations & multi-line labels
    x_combos = list(itertools.product(*(x_values[v] for v in group_vars))) if group_vars else [()]
    x_labels = [
        '\n'.join(format_label(v, val) for v, val in zip(group_vars, combo))
        for combo in x_combos
    ]

    # 3. Build Series combinations
    s_combos = list(itertools.product(*(x_values[v] for v in series_vars))) if series_vars else [()]
    series = []

    for idx, s_combo in enumerate(s_combos):
        series_name = (
            format_label(series_vars[0], s_combo[0])
            if series_vars
            else ('Clock Cycles' if metric_key == 'avg_cycles' else 'Energy (µJ)')
        )

        vals = []
        for x_combo in x_combos:
            active_filters = dict(zip(group_vars, x_combo))
            active_filters.update(zip(series_vars, s_combo))

            total_val = 0
            seen_algorithms = set()

            for result in all_data:
                if 'TargetBoard' in active_filters and get_board(result) != active_filters['TargetBoard']:
                    continue
                if 'Security_Level' in active_filters and result.get('algorithm') != active_filters['Security_Level']:
                    continue
                if 'OPT_LVL' in active_filters and result.get('OPT_LVL') != active_filters['OPT_LVL']:
                    continue
                if 'POWER_MODE' in active_filters and result.get('POWER_MODE') != active_filters['POWER_MODE']:
                    continue

                # Avoid double-counting if duplicate files exist for the same security level
                alg = result.get('algorithm')
                if 'Security_Level' not in active_filters and alg in seen_algorithms:
                    continue
                seen_algorithms.add(alg)

                if 'Operation' in active_filters:
                    # Sums across all security levels if Security_Level is NOT in active_filters
                    op = active_filters['Operation']
                    if op in result:
                        total_val += result[op].get(metric_key, 0)
                else:
                    # Sums across gen + enc + dec (and across security levels if Security_Level is NOT chosen)
                    for op in ('gen', 'enc', 'dec'):
                        if op in result:
                            total_val += result[op].get(metric_key, 0)

                # Stop early if both Security_Level and Operation are pinned to single values
                if 'Security_Level' in active_filters and 'Operation' in active_filters:
                    break

            vals.append(round(total_val, 2))

        series.append({
            'name': series_name,
            'type': 'bar',
            'barMaxWidth': 36,
            'itemStyle': {'color': COLORS[idx % len(COLORS)], 'borderRadius': [4, 4, 0, 0]},
            'data': vals,
        })

    # 4. Update the chart
    chart.options['xAxis']['data'] = x_labels
    chart.options['xAxis']['axisLabel'] = {'interval': 0, 'lineHeight': 16, 'fontWeight': 'bold'}
    chart.options['yAxis']['name'] = 'Clock Cycles' if metric_key == 'avg_cycles' else 'Energy (µJ)'
    chart.options['legend'] = {'show': len(series_vars) > 0, 'top': '2%'}
    chart.options['series'] = series
    chart.update()






def on_val_check(var_key: str, val, cb: ui.checkbox):
    print("VAL CHANGED")
    chosen = selected_x_values[var_key]
    if cb.value:
        if len(chosen) >= 3:
            cb.value = False
            ui.notify(f'Max 3 values allowed for {X_OPTIONS[var_key]}!', type='warning')
            return
        if val not in chosen:
            chosen.append(val)
    else:
        if val in chosen:
            chosen.remove(val)
    createChart(selected_x_vars,selected_x_values)

def update_value_boxes():
    print('bruh')
    values_box.clear()
    with values_box:
        for var_key in selected_x_vars:
            vals = sorted(available_sets[var_key], key=str)
            # Keep only still-valid selections, defaulting to up to 3 values
            selected_x_values[var_key] = [v for v in selected_x_values[var_key] if v in vals] or vals[:3]

            with ui.column().classes('gap-1 border rounded p-3 bg-white'):
                ui.label(f'{X_OPTIONS[var_key]} Values (Max 3)').classes('text-xs font-bold text-gray-600')
                if not vals:
                    ui.label('No values found').classes('text-xs text-gray-400')
                for v in vals:
                    cb = ui.checkbox(text=str(v), value=(v in selected_x_values[var_key]))
                    cb.on_value_change(lambda e, k=var_key, val=v, box=cb: on_val_check(k, val, box))


def on_x_check(key: str, cb: ui.checkbox):
    
    if cb.value:
        if len(selected_x_vars) >= 3:
            cb.value = False
            ui.notify('Max 3 X-Axis variables allowed!', type='warning')
            return
        if key not in selected_x_vars:
            selected_x_vars.append(key)
    else:
        if key in selected_x_vars:
            selected_x_vars.remove(key)

    update_value_boxes()


yOption = None

def build_controls():
    global yOption
    dropdown_box.clear()
    with dropdown_box:
        yOption = ui.select(
            options={'avg_cycles': 'Clock Cycles', 'Energy': 'Energy (µJ)'},
            value='avg_cycles',
            label='Select Y-Axis',
        ).classes('w-52')

        with ui.column().classes('gap-0 border rounded p-3 bg-white'):
            ui.label('Select X-Axis Variables (Max 3)').classes('text-xs font-bold text-gray-600 mb-1')
            with ui.row().classes('gap-4'):
                for key, label in X_OPTIONS.items():
                    cb = ui.checkbox(text=label, value=(key in selected_x_vars))
                    cb.on_value_change(lambda e, k=key, box=cb: on_x_check(k, box))

    update_value_boxes()


async def pick_files():
    paths = await app.native.main_window.create_file_dialog(
        allow_multiple=True,
        file_types=('JSON Files (*.json)',),
    )
    if not paths:
        return

    all_data.clear()
    for s in available_sets.values():
        s.clear()
    available_sets['TargetBoard'].add('PicoW')

    for path in paths:
        with open(path, 'r') as f:
            data = json.load(f)
            all_data.append(data)
            if 'board' in data:
                available_sets['TargetBoard'].add(data['board'])
            if 'algorithm' in data:
                available_sets['Security_Level'].add(data['algorithm'])
            if 'POWER_MODE' in data:
                available_sets['POWER_MODE'].add(data['POWER_MODE'])
            if 'OPT_LVL' in data:
                available_sets['OPT_LVL'].add(data['OPT_LVL'])
            for op in ('gen', 'enc', 'dec'):
                if op in data:
                    available_sets['Operation'].add(op)

    ui.notify(f'Parsed {len(all_data)} files!')
    build_controls()


# --- MAIN LAYOUT ---
with ui.row().classes('items-start gap-4 p-4'):
    ui.button('Upload JSON Files', icon='upload_file', on_click=pick_files)
    dropdown_box = ui.row().classes('items-start gap-4')

# Row where the dynamic value boxes appear for each checked X-Axis variable
values_box = ui.row().classes('items-start gap-4 px-4 pb-4')

chart = ui.echart({
    'tooltip': {'trigger': 'axis', 'axisPointer': {'type': 'shadow'}},
    'xAxis': {'type': 'category', 'data': ['ML-KEM-512\nKEYGEN', 'ML-KEM-768\nKEYGEN']},
    'yAxis': {'type': 'value', 'name': 'Clock Cycles'},
    'series': [{'name': 'Sample', 'type': 'bar', 'data': [100, 200]}],
}).classes('w-full h-[460px]')


ui.run(native=True, window_size=(1300, 820))
