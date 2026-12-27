#target photoshop
#include "leer_json.jsxinc"
#include "medir_typeo.jsxinc"

(function () {
    var request=$.global.TRADUTOTAL_LEARNING;
    var previousDialogs=app.displayDialogs, previousUnits=app.preferences.rulerUnits;
    var active=app.documents.length?app.activeDocument:null;
    app.displayDialogs=DialogModes.NO;
    app.preferences.rulerUnits=Units.PIXELS;
    try {
        var results=[];
        for(var n=0;n<request.pages.length;n++) {
            var page=request.pages[n], file=File(page.psd), doc=null, openedHere=false;
            for(var i=0;i<app.documents.length;i++) {
                try {
                    if(app.documents[i].fullName.fsName===file.fsName) {doc=app.documents[i];break;}
                } catch(unsaved) {}
            }
            if(!doc) {doc=app.open(file);openedHere=true;}
            try {
                if(!doc.saved)throw new Error('Guarda las correcciones de '+doc.name+' antes de analizarlas.');
                app.activeDocument=doc;
                var baseline=readJSON(File(page.baseline));
                var hasMatchingKey=false, hasOtherKey=false;
                for(var g=0;g<doc.layerSets.length;g++) {
                    var setName=doc.layerSets[g].name;
                    if(setName.indexOf('TRADUTOTAL avance '+baseline.resume_key+' ')===0)hasMatchingKey=true;
                    else if(setName.indexOf('TRADUTOTAL avance ')===0)hasOtherKey=true;
                }
                if(hasOtherKey)throw new Error('El PSD no corresponde a la composición guardada: '+doc.name);
                var shot=snapshotTypeo(doc,baseline.units,baseline.units);
                if(!hasMatchingKey) {
                    var matched=0;
                    for(var unit in shot.units)if(shot.units.hasOwnProperty(unit))matched++;
                    if(!matched)throw new Error('El PSD no corresponde a la composición guardada: '+doc.name);
                }
                results.push(shot);
            } finally {
                if(openedHere)doc.close(SaveOptions.DONOTSAVECHANGES);
            }
        }
        writeTypeoSnapshot(request.output,{token:request.token,pages:results});
    } finally {
        if(active)app.activeDocument=active;
        app.preferences.rulerUnits=previousUnits;
        app.displayDialogs=previousDialogs;
    }
})();
