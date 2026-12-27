#target photoshop
#include "leer_json.jsxinc"
#include "medir_typeo.jsxinc"

(function () {
    var started = new Date().getTime();
    var job = $.global.TRADUTOTAL_JOB;
    var cleanFile = File(job.clean);
    job.cleanPlan = readJSON(cleanFile);
    var pages = job.typePlan.pages;
    var cleanIndex = {};
    var typeScript = File(job.scripts + '/importar_areas.jsx');
    var cleanScript = File(job.scripts + '/limpiar_lienzos.jsx');
    var chapterDocuments = [];
    var currentChapter = null;
    var progress = job.progress ? File(job.progress) : File(cleanFile.parent.fsName + '/avance_photoshop.txt');
    var markerPrefix = 'TRADUTOTAL avance ';
    var marker = /^TRADUTOTAL avance ([a-f0-9]+) (\d+) (\d+)(?: ([01]))?$/i;
    if (!job.resumeKey) {
        var legacyKey = 0;
        var planPath = File(job.type).fsName;
        for (var h = 0; h < planPath.length; h++) {
            legacyKey = ((legacyKey << 5) - legacyKey + planPath.charCodeAt(h)) >>> 0;
        }
        job.resumeKey = legacyKey.toString(16);
    }
    var cleanOnly = job.stage === 'limpieza';
    var typeOnly = job.stage === 'typeo';
    var gamma = typeOnly && job.pre_typeo_gamma;
    var timing = {opening:0, cleaning:0, typeo:0, saving:0, pages:0, texts:0, fallbacks:0};

    function seconds(milliseconds) {
        return (milliseconds / 1000).toFixed(1) + ' s';
    }

    function report(message) {
        progress.encoding = 'UTF8';
        if (!progress.open('a')) throw new Error('No se pudo abrir el registro de avance.');
        try { progress.writeln(message); }
        finally { progress.close(); }
    }

    function findOpen(file) {
        for (var i = 0; i < app.documents.length; i++) {
            try { if (app.documents[i].fullName.fsName === file.fsName) return app.documents[i]; }
            catch (unsavedDocument) {}
        }
        return null;
    }

    function closeChapter() {
        for (var i = 0; i < chapterDocuments.length; i++) {
            var state = chapterDocuments[i];
            if (state.owned && state.document) state.document.close(SaveOptions.DONOTSAVECHANGES);
        }
        chapterDocuments = [];
    }

    function pagePath(page) {
        return page.relative_project.split('/').slice(1, -1).join('/');
    }

    function chapterOf(page) {
        return pagePath(page).split('/').slice(0, -1).join('/');
    }

    function visibleImageLayers(container) {
        var count = 0;
        for (var i = 0; i < container.layers.length; i++) {
            var layer = container.layers[i];
            if (!layer.visible || layer.name === 'TYPEO' ||
                (layer.typename === 'ArtLayer' && layer.kind === LayerKind.TEXT)) continue;
            count += layer.typename === 'LayerSet' ? visibleImageLayers(layer) : 1;
        }
        return count;
    }

    function ungroupTypeo(doc) {
        var moved = false;
        for (var i = doc.layerSets.length - 1; i >= 0; i--) {
            var group = doc.layerSets[i];
            if (group.name !== 'TYPEO') continue;
            for (var j = group.artLayers.length - 1; j >= 0; j--) {
                var layer = group.artLayers[j];
                if (layer.kind !== LayerKind.TEXT) continue;
                layer.move(group, ElementPlacement.PLACEAFTER);
                moved = true;
            }
            if (group.layers.length === 0) {
                group.remove();
                moved = true;
            }
        }
        return moved;
    }

    function cleanSteps(plan) {
        var count = plan.generative.length;
        for (var key in plan.solid) {
            if (plan.solid.hasOwnProperty(key) && plan.solid[key]) count++;
        }
        return count;
    }

    function percent(pageIndex, done, total) {
        return Math.floor(100 * (pageIndex + (total ? done / total : 1)) / pages.length) + '%';
    }

    function confirmCleaning(page) {
        var receipt = File(page.clean_receipt);
        if (!receipt.open('w')) throw new Error('No se pudo registrar la limpieza de ' + page.relative_project);
        try { receipt.writeln(job.resumeKey); }
        finally { receipt.close(); }
    }

    function scaleTypeo(page, width, height) {
        var project = page.reviewedProject;
        var x = width / project.width, y = height / project.height;
        if (width === project.width && height === project.height) {
            throw new Error('La página escalada conserva las dimensiones de la RAW.');
        }
        if (Math.abs(height - project.height * x) > 1 && Math.abs(width - project.width * y) > 1) {
            throw new Error('La página escalada debe conservar la proporción de la RAW.');
        }
        var ratio = Math.min(x, y);
        if (page.cover_logo) {
            var logoBox = page.cover_logo.box;
            page.cover_logo.box = [logoBox[0]*x, logoBox[1]*y, logoBox[2]*x, logoBox[3]*y];
        }
        var polygons = ['balloon_polygon', 'typeo_polygon', 'typeo_frame'];
        var boxes = ['typeo_bbox', 'placement_bbox'];
        var stylePixels = ['size', 'stroke_white_px', 'stroke_black_px', 'outer_glow_px'];
        for (var i = 0; i < project.units.length; i++) {
            var unit = project.units[i];
            for (var p = 0; p < polygons.length; p++) {
                var points = unit[polygons[p]];
                if (!points) continue;
                for (var j = 0; j < points.length; j++) {
                    points[j] = [points[j][0] * x, points[j][1] * y];
                }
            }
            for (var b = 0; b < boxes.length; b++) {
                var box = unit[boxes[b]];
                if (box) unit[boxes[b]] = [box[0]*x, box[1]*y, (box[2]-1)*x+1, (box[3]-1)*y+1];
            }
            var prepared = page.typeo_previo && page.typeo_previo[unit.id];
            if (!page.typeo_already_scaled && prepared && prepared.size_px) prepared.size_px *= ratio;
            if (!page.typeo_already_scaled && prepared && prepared.minimum_size_px) prepared.minimum_size_px *= ratio;
            var typography = unit.manga_typography || {};
            for (var s = 0; s < stylePixels.length; s++) {
                var key = stylePixels[s];
                if (typography[key]) typography[key] = Math.max(1, typography[key] * ratio);
            }
            var stroke = unit.typeo_style && unit.typeo_style.stroke;
            if (stroke && stroke.enabled) stroke.width_px = Math.max(1, stroke.width_px * ratio);
        }
        project.width = width;
        project.height = height;
    }

    function placeCoverLogo(doc, spec) {
        app.activeDocument = doc;
        if (doc.mode === DocumentMode.GRAYSCALE) doc.changeMode(ChangeMode.RGB);
        var top = doc.layers[0];
        if (top.typename === 'LayerSet') doc.activeLayer = doc.artLayers[0];
        else doc.activeLayer = top;
        var place = new ActionDescriptor();
        place.putPath(charIDToTypeID('null'), File(spec.file));
        place.putEnumerated(charIDToTypeID('FTcs'), charIDToTypeID('QCSt'), charIDToTypeID('Qcsa'));
        executeAction(charIDToTypeID('Plc '), place, DialogModes.NO);
        var logo = doc.activeLayer;
        if (doc.layers[0].id !== logo.id) logo.move(doc.layers[0], ElementPlacement.PLACEBEFORE);
        logo.name = 'TITULO_PORTADA_LOGO';
        var b = spec.box, limits = logo.bounds;
        var width = limits[2].as('px') - limits[0].as('px');
        var height = limits[3].as('px') - limits[1].as('px');
        if (width <= 0 || height <= 0) throw new Error('El logo de portada está vacío.');
        var scale = 100 * Math.min((b[2]-b[0])/width, (b[3]-b[1])/height);
        logo.resize(scale, scale, AnchorPosition.MIDDLECENTER);
        limits = logo.bounds;
        logo.translate(UnitValue((b[0]+b[2]-limits[0].as('px')-limits[2].as('px'))/2, 'px'),
                       UnitValue((b[1]+b[3]-limits[1].as('px')-limits[3].as('px'))/2, 'px'));
    }

    function mark(state, clean, type, levels) {
        app.activeDocument = state.document;
        var applied = typeof levels === 'boolean' ? levels : state.levels;
        state.group.name = markerPrefix + state.resumeKey + ' ' + clean + ' ' + type +
            (gamma ? (applied ? ' 1' : ' 0') : '');
        state.document.save();
        state.clean = clean;
        state.type = type;
        state.levels = applied;
    }

    function applyBatchLevels() {
        var pending = false;
        for (var i = 0; i < chapterDocuments.length; i++) {
            if (!chapterDocuments[i].levels) { pending = true; break; }
        }
        if (!pending) {
            report('JANAI | Lote ya guardado. Comienza el typeo.');
            return;
        }
        report('JANAI | Ajustando niveles de las paginas en gris | gamma ' + gamma);
        for (var i = 0; i < chapterDocuments.length; i++) {
            var state = chapterDocuments[i];
            if (state.levels) continue;
            var doc = state.document;
            if (doc.mode === DocumentMode.RGB) {
                if (!doc.saved || state.type) throw new Error('JANAI | PSD RGB pendiente de guardar: ' + doc.name);
                mark(state, state.clean, 0, true);
                report('JANAI | ' + (i + 1) + '/' + chapterDocuments.length + ' | Color conservado | ' + doc.name);
                continue;
            }
            if (doc.mode !== DocumentMode.GRAYSCALE || state.type || !doc.saved || doc.artLayers.length !== 1) {
                throw new Error('JANAI requiere un lienzo de imagen guardado: ' + doc.name);
            }
            app.activeDocument = doc;
            var previous = doc.activeHistoryState;
            var layer = doc.artLayers[0];
            doc.activeLayer = layer;
            try {
                layer.adjustLevels(0, 255, gamma, 0, 255);
                mark(state, state.clean, 0, true);
            } catch (error) {
                doc.activeHistoryState = previous;
                throw new Error('JANAI | ' + doc.name + ': ' + error.message);
            }
            report('JANAI | ' + (i + 1) + '/' + chapterDocuments.length + ' | ' + doc.name);
        }
        report('JANAI | Lote completo. Comienza el typeo.');
    }

    function openPage(page, cleaning) {
        var target = File(page.final_psd);
        var resumeKey = job.resumeKey + (typeOnly ? page.scaled_hash : '');
        var document = findOpen(target);
        var owned = !document;
        var existing = target.exists;
        if (!document && existing) document = app.open(target);
        if (!document) {
            var raw = File(typeOnly ? page.scaled_source : cleaning.source);
            var source = findOpen(raw);
            var openedHere = !source;
            if (openedHere) source = app.open(raw);
            try {
                if (typeOnly && !source.saved) throw new Error('Guarda el archivo escalado antes de continuar: ' + raw.fsName);
                document = source.duplicate(target.name, false);
            }
            finally { if (openedHere) source.close(SaveOptions.DONOTSAVECHANGES); }
        }
        var state = {document:document, owned:owned, group:null, clean:0, type:0, levels:false, resumeKey:resumeKey};
        try {
            app.activeDocument = document;
            if (typeOnly) scaleTypeo(page, document.width.as('px'), document.height.as('px'));
            if (!existing) {
                if (typeOnly) {
                    state.clean = cleanSteps(cleaning);
                    for (var previous = document.layerSets.length - 1; previous >= 0; previous--) {
                        var oldMarker = document.layerSets[previous];
                        if (marker.test(oldMarker.name)) oldMarker.remove();
                    }
                }
                var group = document.layerSets.add();
                group.name = markerPrefix + resumeKey + ' ' + state.clean + ' 0' + (gamma ? ' 0' : '');
                group.visible = false;
                state.group = group;
                var options = new PhotoshopSaveOptions();
                options.layers = true;
                document.saveAs(target, options, false, Extension.LOWERCASE);
                return state;
            }
            for (var g = 0; g < document.layerSets.length; g++) {
                var candidate = document.layerSets[g];
                var data = marker.exec(candidate.name);
                if (!data || data[1] !== resumeKey) continue;
                state.group = candidate;
                state.clean = Number(data[2]);
                state.type = Number(data[3]);
                state.levels = data[4] === '1';
                return state;
            }
            throw new Error('Este PSD no corresponde al avance de este plan: ' + target.fsName);
        } catch (error) {
            if (owned) document.close(SaveOptions.DONOTSAVECHANGES);
            throw error;
        }
    }

    for (var i = 0; i < job.cleanPlan.pages.length; i++) {
        cleanIndex['@' + job.cleanPlan.pages[i].page.replace(/\\/g, '/')] = i;
    }
    for (var j = 0; j < pages.length; j++) {
        if (typeof cleanIndex['@' + pagePath(pages[j])] !== 'number') {
            throw new Error('Falta el plan de limpieza: ' + pages[j].relative_project);
        }
        if (!cleanOnly && pages[j].cover_logo && !File(pages[j].cover_logo.file).exists) {
            throw new Error('Falta el logo de portada: ' + pages[j].relative_project);
        }
    }
    if (!cleanOnly) {
        report('Precargando traducciones y fuentes del lote');
        job.preloadTypeo = true;
        try { $.evalFile(typeScript); }
        finally { delete job.preloadTypeo; }
    }

    var previousDialogs = app.displayDialogs;
    var chapterStart = 0;
    try {
        app.displayDialogs = DialogModes.NO;
        for (var n = 0; n < pages.length; n++) {
            var page = pages[n], chapter = chapterOf(page);
            if (chapter !== currentChapter) {
                closeChapter();
                currentChapter = chapter;
                chapterStart = n;
                var openingStarted = new Date().getTime();
                report('Abriendo PSD del cap\u00edtulo' + (chapter ? ' ' + chapter : ''));
                for (var k = n; k < pages.length && chapterOf(pages[k]) === chapter; k++) {
                    var next = pages[k];
                    chapterDocuments.push(openPage(next, job.cleanPlan.pages[cleanIndex['@' + pagePath(next)]]));
                }
                if (gamma) applyBatchLevels();
                timing.opening += new Date().getTime() - openingStarted;
            }
            var state = chapterDocuments[n - chapterStart];
            var index = cleanIndex['@' + pagePath(page)];
            var cleaning = job.cleanPlan.pages[index];
            var cleanTotal = cleanSteps(cleaning);
            var textTotal = cleanOnly ? 0 : page.reviewedProject.units.length;
            var typeTotal = textTotal + (!cleanOnly && page.cover_logo ? 1 : 0);
            var imageLayers = typeOnly ? 1 : 1 + cleanTotal;
            var label = '[' + (n + 1) + '/' + pages.length + '] ' + cleaning.page;
            if (state.clean > cleanTotal || state.type > typeTotal || (state.type && state.clean < cleanTotal)) {
                throw new Error(label + ': el avance guardado no coincide con el plan.');
            }
            if (state.clean === cleanTotal && state.type === typeTotal) {
                if (visibleImageLayers(state.document) < imageLayers) {
                    throw new Error(label + ': faltan capas de limpieza.');
                }
                if (cleanOnly) {
                    if (!state.document.saved) throw new Error(label + ': guarda primero el PSD de limpieza.');
                    confirmCleaning(page);
                } else if (state.document.saved) {
                    app.activeDocument = state.document;
                    var previous = state.document.activeHistoryState;
                    try {
                        if (ungroupTypeo(state.document)) mark(state, state.clean, state.type);
                    } catch (error) {
                        state.document.activeHistoryState = previous;
                        throw new Error(label + ': ' + error.message);
                    }
                }
                report(label + ' | completa | ' + percent(n, 1, 1));
                continue;
            }
            if (!state.document.saved) throw new Error(label + ': guarda primero los cambios abiertos en el PSD.');
            report(label + ' | desde limpieza ' + state.clean + '/' + cleanTotal +
                   ', typeo ' + state.type + '/' + typeTotal);
            job.pageDocument = state.document;
            job.cleanIndex = index;
            job.cleanDone = state.clean;
            job.typeIndex = n;
            job.typeDone = state.type;
            job.reportStep = function (message) { report(label + ' | ' + message); };
            job.markClean = function (step, detail) {
                mark(state, step, state.type);
                report(label + ' | limpieza ' + step + '/' + cleanTotal + ' guardada | ' + detail +
                       ' | ' + percent(n, step + state.type, cleanTotal + typeTotal));
            };
            try {
                if (!typeOnly && state.clean < cleanTotal) {
                    var cleaningStarted = new Date().getTime();
                    $.evalFile(cleanScript);
                    timing.cleaning += new Date().getTime() - cleaningStarted;
                }
                if (state.clean !== cleanTotal || visibleImageLayers(state.document) < imageLayers) {
                    throw new Error('La limpieza prevista no quedó guardada en el PSD.');
                }
                if (cleanOnly) confirmCleaning(page);
                if (state.type < typeTotal) {
                    var newTexts = typeTotal - state.type;
                    var typeStarted = new Date().getTime();
                    job.typeFallbacks = 0;
                    ungroupTypeo(state.document);
                    report(label + ' | ajustando ' + (typeTotal - state.type) + ' textos de la p\u00e1gina');
                    if (state.type < textTotal) {
                        $.evalFile(typeScript);
                        if (job.typeComposed !== textTotal) throw new Error('El typeo previsto quedó incompleto.');
                    }
                    if (page.cover_logo) {
                        report(label + ' | colocando logo de portada');
                        placeCoverLogo(state.document, page.cover_logo);
                    }
                    var saveStarted = new Date().getTime();
                    if(page.typeo_baseline && newTexts && page.typeo_previo) {
                        var baseline = snapshotTypeo(state.document,page.typeo_previo);
                        var captured=0;
                        for(var id in baseline.units)if(baseline.units.hasOwnProperty(id))captured++;
                        if(captured!==textTotal)throw new Error('No se pudieron identificar todas las capas de typeo.');
                        baseline.psd=page.final_psd;
                        baseline.resume_key=state.resumeKey;
                        writeTypeoSnapshot(page.typeo_baseline,baseline);
                    }
                    mark(state, state.clean, typeTotal);
                    var composing = saveStarted - typeStarted;
                    var saving = new Date().getTime() - saveStarted;
                    timing.typeo += composing;
                    timing.saving += saving;
                    timing.pages++;
                    timing.texts += newTexts;
                    timing.fallbacks += job.typeFallbacks;
                    report(label + ' | tiempo de typeo: ' + seconds(composing) + ' | guardado: ' + seconds(saving) +
                        ' | recomposiciones: ' + job.typeFallbacks + '/' + newTexts);
                }
                if (state.type !== typeTotal) throw new Error('El typeo previsto no quedó guardado en el PSD.');
                report(label + ' | completa | ' + percent(n, 1, 1));
            } catch (error) {
                state.document.close(SaveOptions.DONOTSAVECHANGES);
                state.document = null;
                report(label + ' | detenido. \u00daltimo guardado: limpieza ' + state.clean + '/' + cleanTotal +
                       ', typeo ' + state.type + '/' + typeTotal);
                throw new Error(label + ': ' + error.message);
            } finally {
                delete job.pageDocument;
                delete job.cleanIndex;
                delete job.cleanDone;
                delete job.typeIndex;
                delete job.typeDone;
                delete job.reportStep;
                delete job.markClean;
                delete job.typeComposed;
                delete job.typeFallbacks;
            }
        }
        report('Tiempo en Photoshop | total: ' + seconds(new Date().getTime() - started) +
            ' | apertura y escalado: ' + seconds(timing.opening) + ' | limpieza y guardados: ' + seconds(timing.cleaning) +
            ' | typeo: ' + seconds(timing.typeo) + ' | guardado final: ' + seconds(timing.saving) +
            ' | p\u00e1ginas typeadas: ' + timing.pages + ' | recomposiciones: ' + timing.fallbacks + '/' + timing.texts);
    } finally {
        app.displayDialogs = previousDialogs;
    }
})();
