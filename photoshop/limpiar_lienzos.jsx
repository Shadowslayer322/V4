#target photoshop
#include "leer_json.jsxinc"

(function () {
    if (parseInt(app.version, 10) !== 26) throw new Error('Usa Adobe Photoshop 2025.');
    var job = $.global.TRADUTOTAL_JOB;
    var selectedPlan = job ? File(job.clean) : File.openDialog('Selecciona plan_limpieza.json', '*.json');
    if (!selectedPlan) return;
    var plan = job && job.cleanPlan ? job.cleanPlan : readJSON(selectedPlan);
    if (plan.photoshop_major !== 26 || !plan.pages) throw new Error('Plan de limpieza inválido.');
    if (!plan.pages.length) {
        alert('No hay páginas con revisión aprobada en este plan.');
        return;
    }

    function selectMask(doc, filename, feather) {
        var maskDoc = app.open(File(filename));
        try {
            if (maskDoc.width.as('px') !== doc.width.as('px') ||
                    maskDoc.height.as('px') !== doc.height.as('px')) {
                throw new Error('La máscara no coincide con la RAW.');
            }
            maskDoc.selection.selectAll();
            maskDoc.selection.copy();
        } finally {
            maskDoc.close(SaveOptions.DONOTSAVECHANGES);
        }
        app.activeDocument = doc;
        var componentChannels = doc.componentChannels;
        var alpha = doc.channels.add();
        try {
            doc.selection.deselect();
            doc.activeChannels = [alpha];
            doc.paste();
            doc.selection.load(alpha, SelectionType.REPLACE);
            // Feather the exterior inward only, keeping neighboring art protected.
            if (feather > 0) {
                doc.selection.feather(feather);
                doc.selection.load(alpha, SelectionType.INTERSECT);
            }
        } finally {
            doc.activeChannels = componentChannels;
            alpha.remove();
        }
        var bounds = doc.selection.bounds;
        if (bounds.length !== 4) throw new Error('No se pudo cargar la selección.');
    }

    function solidFill(doc, filename, name, value) {
        if (!filename) return;
        var layer = doc.artLayers.add();
        layer.name = name;
        doc.activeLayer = layer;
        selectMask(doc, filename, 0);
        var color = new SolidColor();
        color.rgb.hexValue = value;
        doc.selection.fill(color, ColorBlendMode.NORMAL, 100, false);
        doc.selection.deselect();
    }

    function layerCount(container) {
        var total = container.layers.length;
        for (var i = 0; i < container.layers.length; i++) {
            if (container.layers[i].typename === 'LayerSet') total += layerCount(container.layers[i]);
        }
        return total;
    }

    function activateVisibleLayer(doc) {
        for (var i = 0; i < doc.layers.length; i++) {
            if (doc.layers[i].visible) {
                doc.activeLayer = doc.layers[i];
                return;
            }
        }
    }

    function resolveGenerativeAction() {
        if (job && job.generativeAction) return job.generativeAction;
        var requested = {group:plan.action_set, name:plan.action};
        var useAlternate = requested.group === 'MANGAIA' && requested.name === 'RELLENO';
        var cid = charIDToTypeID, alternate = null;
        for (var i = 1; ; i++) {
            var setRef = new ActionReference();
            setRef.putIndex(cid('ASet'), i);
            var set;
            try { set = executeActionGet(setRef); }
            catch (endOfSets) { break; }
            var group = set.getString(cid('Nm  '));
            if (group !== requested.group && !(useAlternate && group === 'MangaAuto')) continue;
            var count = set.getInteger(cid('NmbC'));
            for (var j = 1; j <= count; j++) {
                var actionRef = new ActionReference();
                actionRef.putIndex(cid('Actn'), j);
                actionRef.putIndex(cid('ASet'), i);
                var name = executeActionGet(actionRef).getString(cid('Nm  '));
                if (group === requested.group && name === requested.name) {
                    if (job) job.generativeAction = requested;
                    return requested;
                }
                if (useAlternate && group === 'MangaAuto' && name === 'GenFillAuto') {
                    alternate = {group:group, name:name};
                }
            }
        }
        if (alternate) {
            if (job) job.generativeAction = alternate;
            if (job && job.reportStep) job.reportStep('acción de relleno disponible: ' + alternate.group + ' > ' + alternate.name);
            return alternate;
        }
        throw new Error('Acción de relleno no cargada en Photoshop 2025: ' +
                        requested.group + ' > ' + requested.name +
                        (useAlternate ? ' o MangaAuto > GenFillAuto' : '') + '.');
    }

    function applyCleaning(doc, page, start, checkpoint) {
        app.activeDocument = doc;
        if (doc.width.as('px') !== page.width || doc.height.as('px') !== page.height) {
            throw new Error('Las dimensiones del plan y de la RAW difieren.');
        }
        if (doc.mode !== DocumentMode.RGB) doc.changeMode(ChangeMode.RGB);
        activateVisibleLayer(doc);
        var step = 0;
        var solids = [
            {mask:page.solid.white, color:'blanco', hex:'FFFFFF'},
            {mask:page.solid.black, color:'negro', hex:'000000'}
        ];
        var shades = [];
        for (var key in page.solid) {
            if (page.solid.hasOwnProperty(key) && /^(gray_[0-9A-F]{2}|rgb_[0-9A-F]{6})$/.test(key)) shades.push(key);
        }
        shades.sort();
        for (var g=0;g<shades.length;g++) {
            var shade=shades[g];
            if (shade.substr(0,4) === 'rgb_') {
                var hex=shade.substr(4);
                solids.push({mask:page.solid[shade], color:'color '+hex, hex:hex});
            } else {
                var channel=shade.substr(5);
                solids.push({mask:page.solid[shade], color:'gris '+channel, hex:channel+channel+channel});
            }
        }
        // Retain the step number when a reviewed mask is repaired in a saved batch.
        var repair = job && job.cleaning_repair;
        var repairIndex = -1;
        if (repair && repair.page === page.page) {
            for (var r = 0; r < page.generative.length; r++) {
                if (page.generative[r].unit === repair.unit) repairIndex = r;
            }
            if (repair.resumeKey !== job.resumeKey || repairIndex < 0 ||
                    !/^[0-9A-F]{6}$/.test(repair.hex) || !File(repair.mask).exists) {
                throw new Error('La corrección de limpieza no coincide con el plan guardado: ' + page.page);
            }
        }
        var generative = null;
        for (var s = 0; s < solids.length; s++) {
            var solid = solids[s];
            if (!solid.mask) continue;
            step++;
            if (step <= start) continue;
            solidFill(doc, solid.mask, 'Limpieza ' + solid.color, solid.hex);
            checkpoint(step, solid.color);
        }
        for (var i = 0; i < page.generative.length; i++) {
            step++;
            if (step <= start) continue;
            var region = page.generative[i];
            if (i === repairIndex) {
                solidFill(doc, repair.mask, 'Limpieza sólida ' + region.unit, repair.hex);
                checkpoint(step, 'relleno sólido ' + region.unit);
                continue;
            }
            if (!generative) generative = resolveGenerativeAction();
            if (job && job.reportStep) job.reportStep('relleno generativo en curso | ' + region.unit);
            selectMask(doc, region.mask, region.feather);
            activateVisibleLayer(doc);
            var before = layerCount(doc);
            try {
                app.doAction(generative.name, generative.group);
            } catch (error) {
                throw new Error('Relleno generativo en ' + region.unit + ' (' +
                                generative.group + ' > ' + generative.name + '): ' + error.message);
            }
            if (layerCount(doc) <= before) throw new Error('El relleno no creó una capa en ' + region.unit);
            doc.selection.deselect();
            checkpoint(step, 'relleno generativo ' + region.unit);
        }
    }

    function cleanPage(page) {
        var output = File(page.output);
        if (output.exists) return 'omitida (PSD existente)';
        var sourceFile = File(page.source);
        if (!sourceFile.exists) throw new Error('No se encontró la RAW.');
        var source = null;
        for (var i = 0; i < app.documents.length; i++) {
            try {
                if (app.documents[i].fullName.fsName === sourceFile.fsName) {
                    source = app.documents[i];
                    break;
                }
            } catch (ignore) {}
        }
        var openedHere = !source;
        if (openedHere) source = app.open(sourceFile);
        var doc;
        try {
            doc = source.duplicate('Limpieza - ' + page.page);
        } finally {
            if (openedHere) source.close(SaveOptions.DONOTSAVECHANGES);
        }
        app.activeDocument = doc;
        try {
            applyCleaning(doc, page, 0, function () {});
            var options = new PhotoshopSaveOptions();
            options.layers = true;
            var temporary = File(output.parent.fsName + '/.limpieza_' + new Date().getTime() + '_' + output.name);
            try {
                doc.saveAs(temporary, options, true, Extension.LOWERCASE);
                if (output.exists || !temporary.rename(output.name)) {
                    throw new Error('No se pudo publicar el PSD. Revisa la carpeta de salida.');
                }
            } catch (error) {
                if (temporary.exists) temporary.remove();
                throw error;
            }
            return 'limpia';
        } finally {
            doc.close(SaveOptions.DONOTSAVECHANGES);
        }
    }

    var previousUnits = app.preferences.rulerUnits;
    var previousDialogs = app.displayDialogs;
    var log = File(selectedPlan.parent.fsName + '/resultado_limpieza.txt');
    log.encoding = 'UTF8';
    var pageIndex = job && typeof job.cleanIndex === 'number' ? job.cleanIndex : null;
    if (!log.open(pageIndex === null ? 'w' : 'a')) throw new Error('No se pudo abrir el registro de limpieza.');
    var ok = 0, errors = 0, skipped = 0;
    try {
        app.preferences.rulerUnits = Units.PIXELS;
        app.displayDialogs = DialogModes.NO;
        var end = pageIndex === null ? plan.pages.length : pageIndex + 1;
        for (var index = pageIndex === null ? 0 : pageIndex; index < end; index++) {
            var page = plan.pages[index];
            try {
                var status;
                if (job && job.pageDocument) {
                    applyCleaning(job.pageDocument, page, job.cleanDone, job.markClean);
                    status = 'limpia';
                } else {
                    status = cleanPage(page);
                }
                if (status === 'limpia') ok++; else skipped++;
                log.writeln(page.page + ' | ' + status);
            } catch (error) {
                errors++;
                log.writeln(page.page + ' | ERROR | ' + error.message);
                if (pageIndex !== null) throw new Error(page.page + ': ' + error.message);
            }
        }
    } finally {
        app.preferences.rulerUnits = previousUnits;
        app.displayDialogs = previousDialogs;
        log.close();
    }
    if (job && errors) throw new Error('Fallos en limpieza: ' + errors + ' - ' + log.fsName);
    if (!job) alert('Limpias: ' + ok + '\nPSD existentes: ' + skipped + '\nErrores: ' + errors +
          '\nPendientes de revisión: ' + plan.pending.length + '\n' + log.fsName);
})();
