"""Tk desktop workspace for inspecting, correcting and exporting local OCR."""
from pathlib import Path
import json
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import numpy as np
from PIL import Image, ImageTk

from motor import Engine, ROOT, export_result, load_image, regions_from_prob, selection_mask
from perfiles_manga import load_catalog, load_profile, save_catalog


class App:
    def __init__(self, root):
        self.root = root
        root.title('TRADUTOTAL | Lienzos, revisión y typeo')
        root.geometry('1280x860')
        self.engine = Engine()
        self.events = queue.Queue()
        self.rgb = self.labels = self.prob = None
        self.regions, self.path = [], None
        self.balloon_units, self.geometry_signature = [], None
        self.busy = False
        self.active = None
        self.scale = 1.0
        self.padding = tk.IntVar(value=3)
        self.threshold = tk.DoubleVar(value=.5)
        self.language = tk.StringVar(value='ja')
        self.manual = tk.BooleanVar(value=False)
        self.giant = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value='Abre una página para empezar. Los modelos se ejecutan en este PC.')
        bar = ttk.Frame(root, padding=8)
        bar.pack(fill='x')
        self.buttons = []
        for title, command in [('Abrir imagen', self.open_image), ('Detectar texto y globos', self.detect),
                               ('Leer seleccionados', self.read), ('Exportar', self.export), ('Cargar revisión', self.restore),
                               ('Lotes masivos', self.batch_dialog)]:
            button = ttk.Button(bar, text=title, command=command)
            button.pack(side='left', padx=3)
            self.buttons.append(button)
        ttk.Button(bar, text='Detener lote', command=self.cancel_batch).pack(side='left', padx=3)
        ttk.Label(bar, text='Idioma:').pack(side='left', padx=(14, 3))
        ttk.Combobox(bar, values=['ja', 'en', 'es'], textvariable=self.language, state='readonly', width=4).pack(side='left')
        options = ttk.Frame(root, padding=(10, 0, 10, 8))
        options.pack(fill='x')
        ttk.Label(options, text='Umbral:').pack(side='left')
        ttk.Spinbox(options, from_=.1, to=.9, increment=.05, textvariable=self.threshold, width=5).pack(side='left', padx=5)
        ttk.Label(options, text='Margen de máscara (px):').pack(side='left', padx=(14, 0))
        ttk.Spinbox(options, from_=0, to=32, textvariable=self.padding, width=4).pack(side='left', padx=5)
        ttk.Checkbutton(options, text='Pasada extra para letras grandes', variable=self.giant).pack(side='left', padx=10)
        ttk.Checkbutton(options, text='Añadir rectángulo al arrastrar', variable=self.manual).pack(side='left', padx=10)
        qa = ttk.Frame(root, padding=(10, 0, 10, 8))
        qa.pack(fill='x')
        profiles = ttk.Frame(root, padding=(10, 0, 10, 8))
        profiles.pack(fill='x')
        self.profile_file = ROOT / 'perfiles_manga_local.json'
        self.profile_name = tk.StringVar()
        self.profile_menu = ttk.Combobox(profiles, textvariable=self.profile_name, state='readonly', width=30)
        ttk.Label(profiles, text='Perfil de manga').pack(side='left', padx=(0, 6))
        self.profile_menu.pack(side='left')
        self.profile_menu.bind('<<ComboboxSelected>>', self.select_manga_profile)
        for label, handler in [('Nuevo', lambda: self.edit_manga_profile(True)),
                               ('Editar', self.edit_manga_profile), ('Importar', self.import_manga_profile)]:
            button = ttk.Button(profiles, text=label, command=handler)
            button.pack(side='left', padx=4)
            self.buttons.append(button)
        try:
            self.manga_profiles, active = load_catalog(self.profile_file)
            self.show_manga_profile(active)
        except (OSError, ValueError, KeyError) as error:
            self.manga_profiles = {}
            self.show_manga_profile('')
            self.profile_catalog_error = str(error)
            self.status.set(f'No se pudo leer el catálogo de perfiles: {error}')
        ttk.Label(qa, text='Revisión visual / Photoshop 2025:').pack(side='left')
        for title, command in [('Aplicar corrección IA', self.apply_ai_review), ('Exportar plan PS', self.make_ps_plan)]:
            button = ttk.Button(qa, text=title, command=command)
            button.pack(side='left', padx=5)
            self.buttons.append(button)
        pane = ttk.Panedwindow(root, orient='horizontal')
        pane.pack(fill='both', expand=True)
        canvas_frame = ttk.Frame(pane)
        self.canvas = tk.Canvas(canvas_frame, background='#20252d', highlightthickness=0)
        sy = ttk.Scrollbar(canvas_frame, orient='vertical', command=self.canvas.yview)
        sx = ttk.Scrollbar(canvas_frame, orient='horizontal', command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.canvas.grid(row=0, column=0, sticky='nsew')
        sy.grid(row=0, column=1, sticky='ns')
        sx.grid(row=1, column=0, sticky='ew')
        canvas_frame.rowconfigure(0, weight=1)
        canvas_frame.columnconfigure(0, weight=1)
        pane.add(canvas_frame, weight=4)
        side = ttk.Frame(pane, padding=10, width=340)
        pane.add(side, weight=1)
        ttk.Label(side, text='Bloques detectados · clic para elegir').pack(anchor='w')
        self.list = tk.Listbox(side, exportselection=False, width=38, height=18)
        self.list.pack(fill='both', expand=True, pady=6)
        self.list.bind('<<ListboxSelect>>', self.pick)
        for title, command in [('Activar / excluir bloque', self.toggle), ('Seleccionar todos', lambda: self.choose_all(True)),
                               ('Excluir todos', lambda: self.choose_all(False))]:
            ttk.Button(side, text=title, command=command).pack(fill='x', pady=2)
        ttk.Label(side, text='Texto del bloque (editable):').pack(anchor='w', pady=(12, 3))
        self.text = tk.Text(side, width=36, height=9, wrap='word')
        self.text.pack(fill='x')
        ttk.Button(side, text='Guardar corrección de texto', command=self.commit_text).pack(fill='x', pady=5)
        ttk.Label(side, text='Verde: incluido · naranja: excluido\nClic en imagen: activar/excluir\nRueda: desplazar · Ctrl+rueda: zoom\nMáscara: blanco = selección', justify='left').pack(anchor='w', pady=8)
        ttk.Label(root, textvariable=self.status, padding=8).pack(fill='x')
        self.canvas.bind('<ButtonPress-1>', self.down)
        self.canvas.bind('<B1-Motion>', self.drag)
        self.canvas.bind('<ButtonRelease-1>', self.up)
        self.canvas.bind('<MouseWheel>', self.wheel)
        root.after(100, self.poll)

    def manga_profile(self):
        return self.manga_profiles.get(self.profile_name.get())

    def show_manga_profile(self, name):
        self.profile_menu.configure(values=('', *sorted(self.manga_profiles, key=str.casefold)))
        self.profile_name.set(name if name in self.manga_profiles else '')
        profile = self.manga_profile()
        if profile:
            self.language.set(profile.get('language', 'ja'))

    def select_manga_profile(self, event=None):
        self.show_manga_profile(self.profile_name.get())
        try:
            if not getattr(self, 'profile_catalog_error', None):
                save_catalog(self.profile_file, self.manga_profiles, self.profile_name.get())
        except OSError as error:
            messagebox.showerror('Perfil de manga', str(error), parent=self.root)

    def save_manga_profile(self, data, previous=''):
        if getattr(self, 'profile_catalog_error', None):
            raise ValueError('El catálogo local no se pudo leer. Revísalo antes de guardar perfiles.')
        name = data['name']
        if name != previous and name in self.manga_profiles:
            raise ValueError('Ya existe un perfil con ese nombre. Edítalo o elige otro nombre.')
        catalog = dict(self.manga_profiles)
        if previous and previous != name:
            catalog.pop(previous, None)
        catalog[name] = data
        save_catalog(self.profile_file, catalog, name)
        self.manga_profiles = catalog
        self.show_manga_profile(name)

    def edit_manga_profile(self, new=False):
        from perfiles_ui import edit_profile
        current = None if new else self.manga_profile()
        if not new and not current:
            return
        edit_profile(self.root, current, lambda data: self.save_manga_profile(data, current['name'] if current else ''))

    def import_manga_profile(self):
        source = filedialog.askopenfilename(parent=self.root, filetypes=[('Perfil JSON', '*.json')])
        if source:
            try:
                data = json.loads(Path(source).read_text(encoding='utf-8-sig'))
                if isinstance(data, dict) and 'profiles' in data:
                    if getattr(self, 'profile_catalog_error', None):
                        raise ValueError('Revisa el catálogo local antes de importar.')
                    imported, active = load_catalog(source)
                    catalog = dict(self.manga_profiles)
                    added = {name: profile for name, profile in imported.items() if name not in catalog}
                    catalog.update(added)
                    selected = self.profile_name.get() or (active if active in catalog else next(iter(added), ''))
                    save_catalog(self.profile_file, catalog, selected)
                    self.manga_profiles = catalog
                    self.show_manga_profile(selected)
                    self.status.set(f'Perfiles importados: {len(added)}. Ya existentes: {len(imported)-len(added)}.')
                else:
                    self.save_manga_profile(load_profile(source))
            except (OSError, ValueError, KeyError, TypeError) as error:
                messagebox.showerror('Perfil de manga', str(error), parent=self.root)

    def open_image(self):
        path = filedialog.askopenfilename(filetypes=[('Imágenes', '*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff')])
        if path:
            try:
                rgb = load_image(path)
            except Exception as error:
                return messagebox.showerror('No se pudo abrir', str(error))
            self.path, self.rgb = Path(path), rgb
            self.labels = np.zeros(rgb.shape[:2], np.int32)
            self.regions, self.prob, self.active = [], None, None
            self.balloon_units, self.geometry_signature = [], None
            self.scale = min(1, max(100, self.canvas.winfo_width()) / rgb.shape[1], max(100, self.canvas.winfo_height()) / rgb.shape[0])
            self.text.delete('1.0', 'end')
            self.refresh()
            self.status.set(f'{self.path.name} · {rgb.shape[1]} × {rgb.shape[0]} px')

    def run(self, work, done, require_image=True):
        if self.busy or (require_image and self.rgb is None):
            return
        self.commit_text()
        self.busy = True
        for button in self.buttons:
            button.configure(state='disabled')
        def worker():
            try:
                self.events.put(('done', (done, work())))
            except Exception as error:
                self.events.put(('error', str(error)))
        threading.Thread(target=worker, daemon=True).start()

    def cancel_batch(self):
        if hasattr(self, 'batch_cancel') and self.busy:
            self.batch_cancel.set()
            self.status.set('Deteniendo lote al terminar la operación actual. Se conservarán las páginas completas.')

    def apply_ai_review(self):
        project = filedialog.askopenfilename(title='Proyecto de la página', filetypes=[('Proyecto PS', 'proyecto_ps.json')])
        if not project:
            return
        correction = filedialog.askopenfilename(title='Archivo de correcciones de la revisión visual', filetypes=[('Corrección', '*.json')])
        if not correction:
            return
        from preparacion import apply_review
        self.run(lambda: apply_review(Path(project).parent, correction),
                 lambda p: self.status.set(f"Correcciones aplicadas: {len(p['units'])} zonas. Reabre la revisión de esa página."), require_image=False)

    def make_ps_plan(self):
        folder = filedialog.askdirectory(title='Carpeta del lote (contiene paginas)')
        if not folder:
            return
        from preparacion import export_plan
        self.run(lambda: export_plan(folder), lambda p: messagebox.showinfo('Plan Photoshop',
                 f"{len(p['pages'])} páginas; {len(p['pending'])} pendientes de revisión.\n"
                 'Guardado plan_photoshop.json y revision_capitulo.html.'), require_image=False)

    def batch_dialog(self):
        window = tk.Toplevel(self.root)
        window.title('Crear lienzos en lote')
        window.geometry('650x390')
        frame = ttk.Frame(window, padding=16)
        frame.pack(fill='both', expand=True)
        source = tk.StringVar()
        output = tk.StringVar()
        ocr = tk.BooleanVar(value=False)
        recursive = tk.BooleanVar(value=True)
        individual = tk.BooleanVar(value=True)
        review = tk.BooleanVar(value=True)
        minimal = tk.BooleanVar(value=True)
        for title, variable in [('Carpeta de páginas', source), ('Carpeta de salida', output)]:
            ttk.Label(frame, text=title).pack(anchor='w', pady=(6, 2))
            row = ttk.Frame(frame)
            row.pack(fill='x')
            ttk.Entry(row, textvariable=variable).pack(side='left', fill='x', expand=True)
            def choose(value=variable):
                folder = filedialog.askdirectory(parent=window)
                if folder:
                    value.set(folder)
            ttk.Button(row, text='Elegir', command=choose).pack(side='left', padx=(6, 0))
        for title, variable in [('Incluir subcarpetas y conservar capítulos', recursive),
                                ('Solo paquete nativo para revision IA (recomendado)', minimal),
                                ('Leer también el texto con OCR (más lento)', ocr)]:
            ttk.Checkbutton(frame, text=title, variable=variable).pack(anchor='w', pady=3)
        ttk.Label(frame, text='Reanuda automáticamente. Usa el idioma, margen y umbral de la ventana principal.\n'
                             'Siempre detecta texto y globos juntos. OCR añade la lectura de los textos.', wraplength=600).pack(anchor='w', pady=10)
        def begin():
            try:
                if not source.get().strip() or not output.get().strip():
                    raise ValueError('Elige las carpetas de entrada y salida.')
                options = dict(recursive=recursive.get(), ocr=ocr.get(), individual=individual.get(),
                               review=review.get(), padding=self.padding.get(), threshold=self.threshold.get(),
                               lang=self.language.get(), giant=self.giant.get(),minimal=minimal.get(),
                               manga_profile=self.manga_profile())
                origin, destination = source.get(), output.get()
            except (ValueError, tk.TclError) as error:
                return messagebox.showerror('Lote', str(error), parent=window)
            from lotes import run_batch
            self.batch_cancel = threading.Event()
            def notify(event):
                prefix = f"[{event['index']}/{event['total']}] {event['page']}"
                self.progress(prefix + ' · ' + event.get('message', event['status']) +
                              (': ' + event['error'] if 'error' in event else ''))
            window.destroy()
            self.status.set('Preparando lote y verificando modelos…')
            self.run(lambda: run_batch(origin, destination, **options, cancel=self.batch_cancel,
                                     progress=notify, engine=self.engine), self.batch_done, require_image=False)
        ttk.Button(frame, text='Iniciar / reanudar lote', command=begin).pack(fill='x', pady=5)

    def batch_done(self, result):
        message = (f"{'Lote detenido' if result['cancelled'] else 'Lote terminado'}: "
                   f"{result['done']} páginas creadas, {result['skipped']} ya completas, "
                   f"{result['failed']} errores. {result['canvases']} lienzos nuevos.")
        self.status.set(message)
        messagebox.showinfo('Lienzos masivos', message + '\n\nSalida: ' + result['output'])

    def progress(self, message):
        self.events.put(('status', message))

    def poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == 'status':
                    self.status.set(value)
                    continue
                self.busy = False
                for button in self.buttons:
                    button.configure(state='normal')
                if kind == 'error':
                    self.status.set('Error; puedes corregirlo y volver a intentar.')
                    messagebox.showerror('OCR local', value)
                else:
                    done, result = value
                    done(result)
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def detect(self):
        if self.regions and not messagebox.askyesno('Repetir detección', 'La nueva detección sustituirá las selecciones y textos actuales. ¿Continuar?'):
            return
        try:
            threshold = float(self.threshold.get())
            if not .1 <= threshold <= .9:
                raise ValueError('El umbral debe estar entre 0.1 y 0.9.')
        except (ValueError, tk.TclError) as error:
            return messagebox.showerror('Umbral', str(error))
        giant = self.giant.get()
        from flujo import detect_all
        profile = self.manga_profile()
        self.run(lambda: detect_all(self.engine, self.rgb, threshold, giant, self.progress,
                                    manga_profile=profile), self.detected)

    def detected(self, result):
        self.prob, self.labels, self.regions, self.balloon_units, self.geometry_signature = result
        self.active = None
        self.text.delete('1.0', 'end')
        self.refresh()
        globes = len(getattr(self.balloon_units, 'balloon_instances', []))
        pending = sum(bool(u.get('typeo_reconstruction_pending')) for u in self.balloon_units if u['selected'])
        self.status.set(f'{len(self.regions)} bloques de texto y {globes} globos. Exportar guarda ambos juntos.'+
                        (f' {pending} zonas de typeo requieren revision.' if pending else ''))

    def read(self):
        self.commit_text()
        chosen = [dict(r) for r in self.regions if r['selected']]
        lang = self.language.get()
        if not chosen:
            return self.status.set('Selecciona al menos un bloque.')
        self.run(lambda: self.engine.read(self.rgb, chosen, lang, self.progress), self.read_done)

    def read_done(self, result):
        updates = {r['id']: r for r in result}
        self.regions = [updates.get(r['id'], r) for r in self.regions]
        self.refresh()
        self.show_text()
        self.status.set(f'OCR terminado: {len(result)} bloques. [?] indica que falta una lectura fiable.')

    def refresh(self):
        self.list.delete(0, 'end')
        for region in self.regions:
            self.list.insert('end', f"{'✓' if region['selected'] else '○'} {region['id']:03}  {region.get('score', 1):.2f}  {region.get('text', '')[:30]}")
        if self.active is not None and self.active < len(self.regions):
            self.list.selection_set(self.active)
        self.draw()

    def draw(self):
        if self.rgb is None:
            return
        preview = self.rgb.copy()
        mask = selection_mask(self.labels, self.regions, 0) > 0
        excluded_sfx = getattr(self.balloon_units, 'excluded_sfx_mask', None)
        if excluded_sfx is not None:
            mask &= ~excluded_sfx
        preview[mask] = (preview[mask] * .5 + np.array([0, 230, 150]) * .5).astype(np.uint8)
        size = (max(1, round(preview.shape[1] * self.scale)), max(1, round(preview.shape[0] * self.scale)))
        self.photo = ImageTk.PhotoImage(Image.fromarray(preview).resize(size))
        self.canvas.delete('all')
        self.canvas.create_image(0, 0, image=self.photo, anchor='nw')
        instances = getattr(self.balloon_units, 'balloon_instances', [])
        for instance in instances:
            if not instance['matched_text_ids']:
                points = instance['polygon']
                self.canvas.create_line(*[v*self.scale for p in points+points[:1] for v in p],
                                        fill='#ffb000', width=2)
        selected = {r['id'] for r in self.regions if r['selected']}
        for unit in self.balloon_units:
            points = unit.get('balloon_polygon')
            if points and selected.intersection(unit['source_ids']):
                coordinates = [v * self.scale for point in points + points[:1] for v in point]
                self.canvas.create_line(*coordinates, fill='#ad00ed', width=2)
            virtual = unit.get('typeo_polygon')
            if virtual and selected.intersection(unit['source_ids']):
                self.canvas.create_line(*[v*self.scale for p in virtual+virtual[:1] for v in p],
                                        fill='#00a6f5',width=2,dash=(8,4))
            frame = unit.get('typeo_frame')
            if frame and selected.intersection(unit['source_ids']):
                self.canvas.create_line(*[v*self.scale for p in frame+frame[:1] for v in p],
                                        fill='#ff3838' if unit.get('typeo_reconstruction_pending') else '#00b8bc',width=2)
        for n, region in enumerate(self.regions):
            if region.get('auto_excluded_reason') == 'external_sfx' and not region['selected']:
                continue
            color = '#42e4a1' if region['selected'] else '#ffac54'
            self.canvas.create_rectangle(*(v * self.scale for v in region.get('display_bbox',region['bbox'])), outline=color, width=3 if n == self.active else 1)
        self.canvas.configure(scrollregion=(0, 0, *size))

    def commit_text(self):
        if self.active is not None and self.active < len(self.regions):
            self.regions[self.active]['text'] = self.text.get('1.0', 'end-1c')

    def show_text(self):
        self.text.delete('1.0', 'end')
        if self.active is not None:
            self.text.insert('1.0', self.regions[self.active].get('text', ''))

    def pick(self, event=None):
        if self.busy or not self.list.curselection():
            return
        self.commit_text()
        self.active = self.list.curselection()[0]
        self.show_text()
        self.draw()

    def toggle(self):
        if not self.busy and self.active is not None:
            if self.regions[self.active].get('auto_excluded_reason') == 'external_sfx':
                self.status.set('Onomatopeya exterior excluida de la deteccion y la limpieza.')
                return
            self.commit_text()
            self.regions[self.active]['selected'] = not self.regions[self.active]['selected']
            self.refresh()

    def choose_all(self, chosen):
        if self.busy:
            return
        self.commit_text()
        for region in self.regions:
            region['selected'] = chosen and region.get('auto_excluded_reason') != 'external_sfx'
        self.refresh()

    def position(self, event):
        h, w = self.rgb.shape[:2]
        return (int(np.clip(self.canvas.canvasx(event.x) / self.scale, 0, w)),
                int(np.clip(self.canvas.canvasy(event.y) / self.scale, 0, h)))

    def down(self, event):
        if self.rgb is None or self.busy:
            return
        self.begin = self.position(event)
        if self.manual.get():
            return
        x, y = self.begin
        label = int(self.labels[min(y, self.labels.shape[0] - 1), min(x, self.labels.shape[1] - 1)])
        hits = [i for i, r in enumerate(self.regions) if r['id'] == label] if label else []
        if not hits:
            hits = [i for i, r in enumerate(self.regions) if r['bbox'][0] <= x < r['bbox'][2] and r['bbox'][1] <= y < r['bbox'][3]]
        if hits:
            self.commit_text()
            self.active = min(hits, key=lambda i: self.regions[i]['area'])
            self.show_text()
            self.toggle()

    def drag(self, event):
        if self.rgb is None or self.busy or not self.manual.get() or not hasattr(self, 'begin'):
            return
        x, y = self.position(event)
        self.canvas.delete('drag')
        self.canvas.create_rectangle(self.begin[0] * self.scale, self.begin[1] * self.scale, x * self.scale, y * self.scale, outline='white', tags='drag')

    def up(self, event):
        if self.rgb is None or self.busy or not self.manual.get() or not hasattr(self, 'begin'):
            return
        x, y = self.position(event)
        a, b = self.begin
        rect = [min(a, x), min(b, y), max(a, x), max(b, y)]
        if rect[2] - rect[0] > 2 and rect[3] - rect[1] > 2:
            self.commit_text()
            self.regions.append({'id': max([r['id'] for r in self.regions], default=0) + 1, 'bbox': rect,
                                 'area': (rect[2] - rect[0]) * (rect[3] - rect[1]), 'score': 1.,
                                 'selected': True, 'source': 'manual', 'text': ''})
            self.active = len(self.regions) - 1
            self.show_text()
            self.refresh()
        del self.begin

    def wheel(self, event):
        if event.state & 4:
            self.scale = min(4, max(.08, self.scale * (1.15 if event.delta > 0 else 1 / 1.15)))
            self.draw()
        else:
            self.canvas.yview_scroll(-int(event.delta / 120), 'units')

    def export(self):
        if self.rgb is None:
            return
        self.commit_text()
        try:
            padding = self.padding.get()
            if not 0 <= padding <= 32:
                raise ValueError('El margen debe estar entre 0 y 32 px.')
            folder = filedialog.askdirectory(title='Carpeta de salida')
            if folder:
                target = Path(folder) / self.path.stem
                if (target / 'textos.json').exists() and not messagebox.askyesno('Sustituir revisión', f'Ya existe una revisión en {target}. ¿Sustituirla?'):
                    return
                from flujo import export_all
                profile = self.manga_profile()
                self.run(lambda: export_all(target, self.path, self.rgb, self.labels, self.regions, padding,
                                             self.balloon_units, self.geometry_signature, manga_profile=profile),
                         lambda project: self.status.set(f'Texto y globos guardados juntos: {target}'))
        except Exception as error:
            messagebox.showerror('Exportación', str(error))

    def restore(self):
        if self.rgb is None:
            return self.status.set('Abre primero la imagen correspondiente.')
        file = filedialog.askopenfilename(filetypes=[('Revisión OCR', 'textos.json')])
        if not file:
            return
        try:
            payload = json.loads(Path(file).read_text(encoding='utf-8'))
            if (payload['width'], payload['height']) != (self.rgb.shape[1], self.rgb.shape[0]):
                raise ValueError('Las dimensiones no corresponden con la imagen abierta.')
            if Path(payload['image']).name != self.path.name:
                raise ValueError('El nombre de la imagen no corresponde con la revisión.')
            with np.load(Path(file).with_name('seleccion.npz'), allow_pickle=False) as data:
                labels = data['labels']
            if labels.shape != self.rgb.shape[:2]:
                raise ValueError('El mapa de selección tiene dimensiones incorrectas.')
            for r in payload['regions']:
                x0, y0, x1, y1 = r['bbox']
                if not (0 <= x0 < x1 <= labels.shape[1] and 0 <= y0 < y1 <= labels.shape[0]):
                    raise ValueError('Hay un bloque fuera de la imagen.')
            self.labels, self.regions, self.active = labels, payload['regions'], None
            self.balloon_units, self.geometry_signature = [], None
            project_file = Path(file).with_name('proyecto_ps.json')
            if project_file.exists():
                self.balloon_units = json.loads(project_file.read_text(encoding='utf-8'))['units']
                from typeo_geometria import configure_page_typeo
                configure_page_typeo(self.balloon_units,self.rgb.shape[1],self.rgb.shape[0])
            self.padding.set(payload.get('padding', 3))
            self.text.delete('1.0', 'end')
            self.refresh()
            self.status.set('Revisión cargada con selecciones y correcciones.')
        except Exception as error:
            messagebox.showerror('Cargar revisión', str(error))


if __name__ == '__main__':
    root = tk.Tk()
    App(root)
    root.mainloop()
