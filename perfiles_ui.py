"""Tk editor for the local manga profile catalog."""
import copy
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from perfiles_manga import SHAPES, validate_profile
from revision_lote import atomic_json


def edit_profile(parent, current, on_save):
    profile = current or {}
    dialog = tk.Toplevel(parent)
    dialog.title('Perfil de manga')
    dialog.geometry('740x650')
    dialog.transient(parent)
    dialog.grab_set()
    panel = ttk.Frame(dialog, padding=12)
    panel.pack(fill='both', expand=True)
    panel.columnconfigure(1, weight=1)
    name = tk.StringVar(value=profile.get('name', ''))
    language = tk.StringVar(value=profile.get('language', 'ja'))
    style = profile.get('default_style', {})
    font = tk.StringVar(value=style.get('font', ''))
    size = tk.StringVar(value=str(style.get('size', '')))
    for row, (label, value) in enumerate((('Manga', name), ('Idioma OCR', language),
                                         ('Fuente PostScript general', font), ('Tamaño general (px)', size))):
        ttk.Label(panel, text=label).grid(row=row, column=0, sticky='w', padx=(0, 8), pady=3)
        if value is language:
            widget = ttk.Combobox(panel, textvariable=value, values=('ja', 'en', 'es'), state='readonly')
        else:
            widget = ttk.Entry(panel, textvariable=value)
        widget.grid(row=row, column=1, sticky='ew', pady=3)

    tabs = ttk.Notebook(panel)
    tabs.grid(row=4, column=0, columnspan=2, sticky='nsew', pady=10)
    panel.rowconfigure(4, weight=1)

    def tab(title, help_text, initial):
        frame = ttk.Frame(tabs, padding=8)
        tabs.add(frame, text=title)
        ttk.Label(frame, text=help_text, wraplength=660).pack(anchor='w', pady=(0, 6))
        field = tk.Text(frame, wrap='word', height=11, undo=True)
        field.pack(fill='both', expand=True)
        field.insert('1.0', initial)
        return field

    types = tab('Tipos de globo',
                'Una línea por tipo presente. Formato tipo | nombre | fuente PostScript | tamaño px | pista visual. '
                'Tipos disponibles: ' + ', '.join(SHAPES) + '. Los campos de estilo son opcionales.',
                '\n'.join(' | '.join((shape, settings.get('label', ''), settings.get('font', ''),
                                     str(settings.get('size', '')), settings.get('notes', '')))
                          for shape, settings in profile.get('balloons', {}).items()))
    glossary = tab('Glosario', 'Una equivalencia por línea con el formato original | traducción preferida.',
                   '\n'.join(f'{key} | {value}' for key, value in profile.get('glossary', {}).items()))
    notes = tab('Notas', 'Guarda convenciones de traducción, voz de personajes, excepciones y referencias de revisión.',
                profile.get('notes', ''))

    def collect():
        balloons = {}
        for line in types.get('1.0', 'end-1c').splitlines():
            if not line.strip():
                continue
            fields = [field.strip() for field in line.split('|', 4)]
            fields += [''] * (5 - len(fields))
            shape, label, type_font, type_size, hint = fields
            if shape in balloons:
                raise ValueError(f'Tipo repetido: {shape}')
            balloons[shape] = dict(label=label, font=type_font,
                                   size=float(type_size) if type_size else None, notes=hint)
        terms = {}
        for line in glossary.get('1.0', 'end-1c').splitlines():
            if not line.strip():
                continue
            key, separator, value = line.partition('|')
            key, value = key.strip(), value.strip()
            if not separator or key in terms:
                raise ValueError(f'Revisa la entrada del glosario: {line}')
            terms[key] = value
        data = copy.deepcopy(profile)
        data.update(name=name.get(), language=language.get(), balloons=balloons,
                    default_style=dict(font=font.get().strip(),
                                       size=float(size.get()) if size.get().strip() else None),
                    glossary=terms, notes=notes.get('1.0', 'end-1c').strip())
        return validate_profile(data)

    def save():
        try:
            data = collect()
            on_save(data)
            dialog.destroy()
        except (ValueError, OSError) as error:
            messagebox.showerror('Perfil de manga', str(error), parent=dialog)

    def export():
        try:
            data = collect()
            destination = filedialog.asksaveasfilename(parent=dialog, defaultextension='.json',
                                                       filetypes=[('Perfil JSON', '*.json')])
            if destination:
                atomic_json(destination, data)
        except (ValueError, OSError) as error:
            messagebox.showerror('Perfil de manga', str(error), parent=dialog)

    actions = ttk.Frame(panel)
    actions.grid(row=5, column=0, columnspan=2, sticky='e')
    ttk.Button(actions, text='Exportar JSON', command=export).pack(side='left', padx=4)
    ttk.Button(actions, text='Guardar y seleccionar', command=save).pack(side='left', padx=4)
