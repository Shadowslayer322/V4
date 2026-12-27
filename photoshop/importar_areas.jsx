#target photoshop
// Photoshop 2025. Adds editable text to duplicate documents using reviewed geometry.
(function () {
    if (parseInt(app.version, 10) !== 26) throw new Error('Este script requiere Photoshop 2025 (versión 26).');
    #include "leer_json.jsxinc"
    #include "componer_typeo.jsxinc"
    function simplifyGuide(points) {
        // Dense detector contours are guides only. Text geometry still uses the reviewed coordinates.
        if(points.length<=900)return points;
        var tolerance=.5, simplified;
        do {
            var keep={0:true}, segments=[[0,points.length]];
            while(segments.length) {
                var segment=segments.pop(), first=segment[0], last=segment[1];
                var a=points[first], b=points[last % points.length], dx=b[0]-a[0], dy=b[1]-a[1];
                var length=dx*dx+dy*dy, farthest=-1, distance=tolerance*tolerance;
                for(var i=first+1;i<last;i++) {
                    var x=points[i][0]-a[0], y=points[i][1]-a[1];
                    var t=length ? Math.max(0,Math.min(1,(x*dx+y*dy)/length)) : 0;
                    x-=t*dx;y-=t*dy;
                    var deviation=x*x+y*y;
                    if(deviation>distance){distance=deviation;farthest=i;}
                }
                if(farthest>=0) {
                    keep[farthest]=true;
                    segments.push([first,farthest],[farthest,last]);
                }
            }
            simplified=[];
            for(var j=0;j<points.length;j++)if(keep[j])simplified.push(points[j]);
            tolerance*=1.5;
        } while(simplified.length>900);
        return simplified;
    }
    function polygonPath(doc, name, points) {
        points=simplifyGuide(points);
        var pathPoints = [];
        for (var i=0;i<points.length;i++) {
            var p=new PathPointInfo();p.kind=PointKind.CORNERPOINT;p.anchor=points[i];p.leftDirection=points[i];p.rightDirection=points[i];pathPoints.push(p);
        }
        var sub=new SubPathInfo();sub.closed=true;sub.operation=ShapeOperation.SHAPEADD;sub.entireSubPath=pathPoints;
        try { doc.pathItems.add(name,[sub]); }
        catch(error) { throw new Error('Trazado '+name+' ('+points.length+' puntos): '+error.message); }
    }
    function insidePolygon(x,y,points) {
        var inside=false;
        for(var i=0,j=points.length-1;i<points.length;j=i++) {
            var a=points[i],b=points[j];
            var cross=(x-a[0])*(b[1]-a[1])-(y-a[1])*(b[0]-a[0]);
            if(Math.abs(cross)<0.0001 && x>=Math.min(a[0],b[0]) && x<=Math.max(a[0],b[0]) &&
               y>=Math.min(a[1],b[1]) && y<=Math.max(a[1],b[1]))return true;
            if(((a[1]>y)!==(b[1]>y))&&(x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]))inside=!inside;
        }
        return inside;
    }
    function inkBounds(layer) {
        var bounds=layer.boundsNoEffects;
        return [bounds[0].as('px'),bounds[1].as('px'),bounds[2].as('px'),bounds[3].as('px')];
    }
    function normalizeText(text) {
        return (text || '').replace(/\r\n|\n/g,'\r').replace(/^\s+|\s+$/g,'');
    }
    var symbolChars=/[\u2661\u2665\u266a\u2605\u2606]/;
    function activeTextDescriptor() {
        var sid=stringIDToTypeID;
        var ref=new ActionReference();
        ref.putProperty(charIDToTypeID('Prpr'),sid('textKey'));
        ref.putEnumerated(charIDToTypeID('Lyr '),charIDToTypeID('Ordn'),charIDToTypeID('Trgt'));
        return executeActionGet(ref).getObjectValue(sid('textKey'));
    }
    function applyTextFonts(item, text, font, symbols) {
        item.contents=text;
        if(font)item.font=font.postScriptName;
        applySymbolFont(text,font,symbols);
    }
    function setFontDescriptor(style, font) {
        var sid=stringIDToTypeID;
        style.putString(sid('fontPostScriptName'),font.postScriptName);
        style.putString(sid('fontName'),font.family);
        style.putString(sid('fontStyleName'),font.style);
        style.putBoolean(sid('fontAvailable'),true);
    }
    function applySymbolFont(text, font, symbols) {
        if(!symbols || !symbolChars.test(text))return;
        var sid=stringIDToTypeID, cid=charIDToTypeID;
        var key=activeTextDescriptor(), rangeId=sid('textStyleRange'), styleId=sid('textStyle');
        var existing=key.getList(rangeId), from=sid('from'), to=sid('to');
        // Photoshop can use a fallback font in the first range when the text starts with a symbol.
        var firstText=0;
        while(firstText<text.length && (/\s/.test(text.charAt(firstText)) || symbolChars.test(text.charAt(firstText))))firstText++;
        var template=existing.getObjectValue(0);
        for(var i=0;firstText<text.length && i<existing.count;i++) {
            var candidate=existing.getObjectValue(i);
            if(candidate.getInteger(from)<=firstText && firstText<candidate.getInteger(to)) {
                template=candidate;
                break;
            }
        }
        var base=template.getObjectValue(styleId), special=template.getObjectValue(styleId);
        if(font)setFontDescriptor(base,font);
        setFontDescriptor(special,symbols);
        var last=existing.getObjectValue(existing.count-1).getInteger(to);
        var ranges=new ActionList();
        for(var i=0;i<Math.max(last,text.length);) {
            var isSymbol=symbolChars.test(text.charAt(i)), j=i+1;
            while(j<Math.max(last,text.length) && symbolChars.test(text.charAt(j))===isSymbol)j++;
            var range=new ActionDescriptor();
            range.putInteger(from,i);
            range.putInteger(to,j);
            range.putObject(styleId,styleId,isSymbol?special:base);
            ranges.putObject(rangeId,range);
            i=j;
        }
        key.putList(rangeId,ranges);
        var ref=new ActionReference(), set=new ActionDescriptor();
        ref.putEnumerated(cid('Lyr '),cid('Ordn'),cid('Trgt'));
        set.putReference(cid('null'),ref);
        set.putObject(cid('T   '),cid('TxLr'),key);
        executeAction(cid('setd'),set,DialogModes.NO);
    }
    function verifyTextFonts(item, font, symbols) {
        if(!font)return;
        var base=font.postScriptName;
        var sid=stringIDToTypeID, key=activeTextDescriptor();
        var text=key.getString(sid('textKey'));
        var ranges=key.getList(sid('textStyleRange'));
        var byCharacter=[], fontId=sid('fontPostScriptName');
        for(var i=0;i<ranges.count;i++) {
            var range=ranges.getObjectValue(i);
            var style=range.getObjectValue(sid('textStyle'));
            if(!style.hasKey(fontId))continue;
            var start=Math.max(0,range.getInteger(sid('from')));
            var end=Math.min(text.length,range.getInteger(sid('to')));
            var actual=style.getString(fontId);
            for(var j=start;j<end;j++)byCharacter[j]=actual;
        }
        for(var j=0;j<text.length;j++) {
            var character=text.charAt(j);
            if(/\s/.test(character))continue;
            var isSymbol=symbols && symbolChars.test(character);
            var expected=isSymbol?symbols.postScriptName:base;
            var actual=byCharacter[j]||(isSymbol?'':item.font);
            if(actual!==expected)throw new Error('Fuente incorrecta en el caracter '+(j+1)+
                ' (U+'+('0000'+character.charCodeAt(0).toString(16).toUpperCase()).slice(-4)+')'+
                ': se esperaba '+expected+' y Photoshop informa '+(actual||'ninguna fuente explicita')+'.');
        }
    }
    function positionInk(layer, ink, box, alignment) {
        var x=alignment==='left'?box[0]-ink[0]:alignment==='right'?box[2]-ink[2]:
            (box[0]+box[2]-ink[0]-ink[2])/2;
        var y=(box[1]+box[3]-ink[1]-ink[3])/2;
        if(Math.abs(x)<=.45 && Math.abs(y)<=.45)return false;
        layer.translate(new UnitValue(x,'px'),new UnitValue(y,'px'));
        return true;
    }
    function setTextSize(item, size, leadingPct) {
        if(!isFinite(size) || size<=0)throw new Error('El tamaño del texto debe ser positivo y finito.');
        item.size=new UnitValue(size,'pt');
        if(leadingPct) {
            item.useAutoLeading=false;
            item.leading=new UnitValue(size*leadingPct/100,'pt');
        }
    }
    function preparedParagraphFits(layer, box) {
        var item=layer.textItem, ink=inkBounds(layer);
        var width=box[2]-box[0], height=box[3]-box[1];
        var em=item.size.as('pt')*parseFloat(String(app.activeDocument.resolution))/72;
        try {
            item.width=Math.max(width,Math.ceil(item.contents.length*em*2));
            item.height=height+Math.ceil(item.contents.length*em*2);
            var unwrapped=inkBounds(layer);
            var fits=ink[2]>ink[0] && ink[3]>ink[1] && unwrapped[2]>unwrapped[0] &&
                Math.abs((ink[2]-ink[0])-(unwrapped[2]-unwrapped[0]))<=1 &&
                Math.abs((ink[3]-ink[1])-(unwrapped[3]-unwrapped[1]))<=1;
            return fits ? ink : null;
        } finally {
            item.width=width;
            item.height=height;
        }
    }
    function preparedInk(layer, part) {
        var ink=preparedParagraphFits(layer,part.box);
        if(!ink && part.prepared.alternate_lines) {
            applyTextFonts(layer.textItem,part.prepared.alternate_lines,part.input.font,part.input.symbols);
            ink=preparedParagraphFits(layer,part.box);
        }
        return ink;
    }
    function fitInclinedParagraphBox(layer) {
        var item=layer.textItem;
        var em=item.size.as('pt')*parseFloat(String(app.activeDocument.resolution))/72;
        var generous=Math.ceil((item.contents.length+2)*em*2);
        item.width=generous;
        item.height=generous;
        var unwrapped=inkBounds(layer);
        var width=unwrapped[2]-unwrapped[0], height=unwrapped[3]-unwrapped[1];
        if(width<=0 || height<=0)throw new Error('No se encontró tinta en el texto inclinado.');
        // These dimensions belong to the unrotated paragraph, not its destination on the page.
        item.width=Math.ceil(width+em);
        item.height=Math.ceil(height+em*2);
        var ink=inkBounds(layer);
        if(Math.abs(ink[2]-ink[0]-width)>1 || Math.abs(ink[3]-ink[1]-height)>1) {
            throw new Error('Los renglones del párrafo inclinado cambiaron antes de girarlo.');
        }
        return ink;
    }
    function fitPreparedText(layer, input, box, leadingPct, alignment, angle, minSize, fixedSize, checkedInk) {
        var paragraph=layer.textItem.kind===TextType.PARAGRAPHTEXT;
        var inclined=angle && paragraph;
        var ink=inclined?fitInclinedParagraphBox(layer):(checkedInk||inkBounds(layer));
        var maxWidth=box[2]-box[0], maxHeight=box[3]-box[1];
        var width=ink[2]-ink[0], height=ink[3]-ink[1];
        if(width<=0 || height<=0)throw new Error('No se encontró tinta en el texto preparado.');
        var radians=angle*Math.PI/180, along=Math.abs(Math.cos(radians)), across=Math.abs(Math.sin(radians));
        var fittedWidth=width*along+height*across, fittedHeight=width*across+height*along;
        if(fittedWidth>maxWidth || fittedHeight>maxHeight) {
            if(fixedSize)throw new Error('Amplía el cuadro para conservar el tamaño del perfil.');
            var item=layer.textItem;
            var size=item.size.as('pt')*.97*Math.min(maxWidth/fittedWidth,maxHeight/fittedHeight);
            if(size<minSize)throw new Error('Amplía o recompón el cuadro para conservar un tamaño legible.');
            setTextSize(item,size,leadingPct);
            if(input.symbols)applyTextFonts(item,item.contents,input.font,input.symbols);
            ink=inclined?fitInclinedParagraphBox(layer):inkBounds(layer);
            if(paragraph && !inclined && !preparedParagraphFits(layer,box)) {
                throw new Error('Los renglones preparados se recortan o cambian en el cuadro.');
            }
        }
        if(angle) {
            layer.rotate(angle,AnchorPosition.MIDDLECENTER);
            ink=inkBounds(layer);
        }
        width=ink[2]-ink[0];height=ink[3]-ink[1];
        if(width<=0 || height<=0 || width>maxWidth || height>maxHeight) {
            throw new Error('El texto preparado sigue fuera de su cuadro. Revisa el lienzo.');
        }
        verifyTextFonts(layer.textItem,input.font,input.symbols);
        if(positionInk(layer,ink,box,alignment))verifyPlacement(layer,ink,box,alignment);
    }
    function fitParagraph(layer, contents, box, leadingPct, alignment, roundBalloon, font, symbols, minSize) {
        var item=layer.textItem, maxWidth=box[2]-box[0], maxHeight=box[3]-box[1];
        var start=item.size.as('pt');
        minSize=Math.min(start,minSize);
        var pxPerPoint=parseFloat(String(app.activeDocument.resolution))/72;
        var justification=item.justification;
        var widthsBySize={};
        var singleLine=contents.indexOf('\r')<0 ? contents.replace(/\s+/g,' ') : null;
        var words=contents.match(/\S+/g) || [];
        words.sort(function(a,b) { return b.length-a.length; });
        var averageWidthPerPt=0;
        item.position=[0,0];
        function measure(size, allowHyphens) {
            setTextSize(item,size,leadingPct);
            var em=size*pxPerPoint;
            var wide=Math.max(maxWidth,Math.ceil((contents.length+2)*em*2));
            item.width=wide;
            item.height=maxHeight+Math.ceil(em*4);
            item.justification=Justification.LEFT;
            var widths=widthsBySize[size] || (widthsBySize[size]={});
            var availableWidth=maxWidth-Math.min(maxWidth/10,em/6);
            function measureWidth(line) {
                var key='@'+line;
                if (widths[key]===undefined) {
                    item.contents=line;
                    var ink=inkBounds(layer);
                    widths[key]=ink[2]-ink[0];
                }
                return widths[key];
            }
            function verify(lines) {
                if(lines===null)return null;
                item.justification=justification;
                // Check the visible bounds and reject any additional wrapping.
                applyTextFonts(item,lines,font,symbols);
                var wideInk=inkBounds(layer);
                item.width=maxWidth;
                var ink=inkBounds(layer);
                if(Math.abs((wideInk[3]-wideInk[1])-(ink[3]-ink[1]))>1 ||
                    ink[2]<=ink[0] || ink[3]<=ink[1] ||
                    ink[2]-ink[0]>maxWidth || ink[3]-ink[1]>maxHeight)return null;
                applyTextFonts(item,lines+'\rI',font,symbols);
                var withMarker=inkBounds(layer);
                applyTextFonts(item,lines,font,symbols);
                return withMarker[3]>ink[3] ? ink : null;
            }
            if(!allowHyphens) {
                for(var w=0;w<words.length;w++) {
                    if(measureWidth(words[w])>availableWidth)return null;
                }
                if(singleLine && singleLine.length*em*.65<=availableWidth &&
                    measureWidth(singleLine)<=availableWidth)return verify(singleLine);
                if(!averageWidthPerPt) {
                    var sample=contents.replace(/\s+/g,' ');
                    averageWidthPerPt=measureWidth(sample)/(size*sample.length);
                }
                var estimated=componerTypeo(contents,availableWidth,function(line) {
                    return line.length*size*averageWidthPerPt;
                },false,roundBalloon);
                var fast=verify(estimated);
                if(fast)return fast;
                if(estimated!==null) {
                    item.width=wide;
                    item.justification=Justification.LEFT;
                }
            }
            return verify(componerTypeo(contents,availableWidth,measureWidth,allowHyphens,roundBalloon));
        }
        var ink=measure(start,false);
        var preferred=Math.max(minSize,start*.88);
        if(!ink && preferred<start) {
            ink=measure(Math.max(preferred,start*.94),false) || measure(preferred,false);
        }
        if(!ink) {
            ink=measure(start,true) ||
                (preferred<start && (measure(Math.max(preferred,start*.94),true) || measure(preferred,true)));
        }
        for(var size=preferred;!ink && size>minSize;) {
            size=Math.max(minSize,size*.88);
            ink=measure(size,false) || measure(size,true);
        }
        if(!ink)throw new Error('La traducción no cabe en el cuadro revisado.');
        verifyTextFonts(item,font,symbols);
        if(positionInk(layer,ink,box,alignment))verifyPlacement(layer,ink,box,alignment);
    }
    function verifyPlacement(layer, ink, box, alignment) {
        var placed=inkBounds(layer);
        if(placed[0]<box[0]-1 || placed[1]<box[1]-1 || placed[2]>box[2]+1 || placed[3]>box[3]+1 ||
            Math.abs((placed[3]-placed[1])-(ink[3]-ink[1]))>1 ||
            Math.abs((placed[1]+placed[3])-(box[1]+box[3]))>2 ||
            (alignment!=='left' && alignment!=='right' &&
                Math.abs((placed[0]+placed[2])-(box[0]+box[2]))>2)) {
            throw new Error('El texto quedó fuera de su cuadro o descentrado.');
        }
    }
    function applyOutline(doc, layer, stroke, typography) {
        if(typography.sin_borde_forzado || (stroke && !stroke.enabled))stroke=null;
        if((!stroke || !stroke.enabled) && !typography.outer_glow_px)return;
        if(stroke && ((stroke.color!=='#FFFFFF' && stroke.color!=='#000000') || stroke.position!=='outside'))throw new Error('Borde de typeo no admitido.');
        var width=Number(stroke ? stroke.width_px : 1);
        var maxWidth = job && job.stage === 'typeo' ? 250 : 32;
        if(!isFinite(width)||width<1||width>maxWidth)throw new Error('Ancho de borde invalido.');
        app.activeDocument=doc;doc.activeLayer=layer;
        var cid=charIDToTypeID, sid=stringIDToTypeID;
        var set=new ActionDescriptor(),ref=new ActionReference(),fx=new ActionDescriptor(),edge=new ActionDescriptor(),color=new ActionDescriptor();
        ref.putProperty(cid('Prpr'),cid('Lefx'));
        ref.putEnumerated(cid('Lyr '),cid('Ordn'),cid('Trgt'));set.putReference(cid('null'),ref);
        fx.putUnitDouble(cid('Scl '),cid('#Prc'),100);
        edge.putBoolean(cid('enab'),true);edge.putBoolean(sid('present'),true);edge.putBoolean(sid('showInDialog'),true);
        edge.putEnumerated(cid('Styl'),cid('FStl'),cid('OutF'));
        edge.putEnumerated(cid('PntT'),cid('FrFl'),cid('SClr'));
        edge.putEnumerated(cid('Md  '),cid('BlnM'),cid('Nrml'));
        edge.putUnitDouble(cid('Opct'),cid('#Prc'),100);edge.putUnitDouble(cid('Sz  '),cid('#Pxl'),width);
        var tone=stroke && stroke.color==='#000000' ? 0 : 255;
        color.putDouble(cid('Rd  '),tone);color.putDouble(cid('Grn '),tone);color.putDouble(cid('Bl  '),tone);
        edge.putObject(cid('Clr '),cid('RGBC'),color);if(stroke && stroke.enabled)fx.putObject(cid('FrFX'),cid('FrFX'),edge);
        if(typography.outer_glow_px) {
            var glow=new ActionDescriptor();
            glow.putBoolean(cid('enab'),true);
            glow.putEnumerated(cid('Md  '),cid('BlnM'),cid('Nrml'));
            glow.putUnitDouble(cid('Opct'),cid('#Prc'),100);
            var glowColor=new ActionDescriptor();
            glowColor.putDouble(cid('Rd  '),255);glowColor.putDouble(cid('Grn '),255);glowColor.putDouble(cid('Bl  '),255);
            glow.putObject(cid('Clr '),cid('RGBC'),glowColor);
            glow.putUnitDouble(cid('blur'),cid('#Pxl'),typography.outer_glow_px);
            glow.putUnitDouble(cid('Ckmt'),cid('#Prc'),typography.outer_glow_spread||0);
            glow.putUnitDouble(cid('Inpr'),cid('#Prc'),typography.outer_glow_range||50);
            fx.putObject(cid('OrGl'),cid('OrGl'),glow);
        }
        set.putObject(cid('T   '),cid('Lefx'),fx);executeAction(cid('setd'),set,DialogModes.NO);
    }
    var job=$.global.TRADUTOTAL_JOB;
    var planFile=job?File(job.type):File.openDialog('Selecciona plan_photoshop.json','*.json'); if(!planFile)return;
    var plan=job && job.typePlan ? job.typePlan : readJSON(planFile);
    if(!plan.ready || !plan.translation_complete || !plan.pages || !plan.pages.length) {
        throw new Error('Plan de rotulación sin aprobación completa: '+planFile.fsName);
    }
    var output=job?Folder(job.output):Folder.selectDialog('Carpeta para PSD de preparación');if(!output)return;
    function fontNameKey(name) {
        return '@'+name.replace(/[\s-]+/g,'');
    }
    var fontsByPostScript=job && job.fontsByPostScript;
    var fontsByNormalizedName=job && job.fontsByNormalizedName;
    if(!fontsByPostScript) {
        fontsByPostScript={};
        fontsByNormalizedName={};
        for(var fontIndex=0, fontCount=app.fonts.length;fontIndex<fontCount;fontIndex++) {
            var availableFont=app.fonts[fontIndex];
            var postScriptName=availableFont.postScriptName;
            fontsByPostScript['@'+postScriptName]=availableFont;
            var normalizedName=fontNameKey(postScriptName);
            var previousFont=fontsByNormalizedName[normalizedName];
            if(previousFont===undefined)fontsByNormalizedName[normalizedName]=availableFont;
            else if(previousFont && previousFont.postScriptName!==postScriptName)fontsByNormalizedName[normalizedName]=null;
        }
        if(job) {
            job.fontsByPostScript=fontsByPostScript;
            job.fontsByNormalizedName=fontsByNormalizedName;
        }
    }
    var fontCache=job ? (job.fontCache || (job.fontCache={})) : {};
    function resolveFont(unit, page, prepared) {
        var typography=unit.manga_typography||{};
        var fonts=prepared ? [prepared.font] : typography.fonts||(typography.font?[typography.font]:[]);
        var allowNeets=unit.kind==='outside' && typography.allow_neets_text===true;
        var key='@'+(prepared ? 'exact:' : allowNeets ? 'exterior:' : 'regular:')+fonts.join('|');
        if(fontCache[key])return fontCache[key];
        for(var f=0;f<fonts.length;f++) {
            var installed=fontsByPostScript['@'+fonts[f]];
            // Some font files include spaces in the PostScript name that Photoshop normalizes.
            if(!installed && /\s/.test(fonts[f])) {
                installed=fontsByNormalizedName[fontNameKey(fonts[f])];
                if(installed)return fontCache[key]=installed;
            }
            if(!installed)try { installed=app.fonts.getByName(fonts[f]); } catch(unavailable) {}
            if(installed && (prepared ? installed.postScriptName===prepared.font : (allowNeets || installed.postScriptName!=='NeetsHandRegular'))) {
                return fontCache[key]=installed;
            }
        }
        if(job || fonts.length)throw new Error(page+' / '+unit.id+
            ': fuentes del perfil no disponibles ('+fonts.join(', ')+').');
        return null;
    }
    function loadProject(entry) {
        if (job && entry.reviewedProject) return {file:File(entry.project),data:entry.reviewedProject};
        var file=File(planFile.parent.fsName+'/'+entry.relative_project);
        if(!file.exists)file=File(entry.project);
        return {file:file,data:readJSON(file)};
    }
    function preloadUnits(project, page) {
        var loaded=[];
        for(var i=0;i<project.units.length;i++) {
            var unit=project.units[i];
            if(unit.selected && unit.role!=='editorial') {
                var prepared=page.typeo_previo && page.typeo_previo[unit.id];
                var text=normalizeText(prepared ? prepared.text : unit.translation);
                if((unit.manga_typography||{}).uppercase)text=text.toUpperCase();
                var font=resolveFont(unit,page.relative_project,prepared);
                var symbols=symbolChars.test(text) ? resolveFont(unit,page.relative_project,{font:'NeetsHandRegular'}) : null;
                loaded.push({unit:unit,text:text,font:font,symbols:symbols,prepared:prepared});
            }
        }
        return loaded;
    }
    if(job && (job.preloadTypeo || job.fontCheckOnly)) {
        for(var pageIndex=0;pageIndex<plan.pages.length;pageIndex++) {
            var page=plan.pages[pageIndex];
            var spec=loadProject(page);
            page.loadedTypeo=preloadUnits(spec.data,page);
        }
        return;
    }
    var oldUnits=app.preferences.rulerUnits, oldSmartQuotes=app.preferences.smartQuotes, created=[], done=0;
    try {
        app.preferences.rulerUnits=Units.PIXELS;
        // Match the literal characters checked against the font during preparation.
        app.preferences.smartQuotes=false;
        var pageIndex=job && typeof job.typeIndex==='number' ? job.typeIndex : null;
        var end=pageIndex===null ? plan.pages.length : pageIndex+1;
        for(var n=pageIndex===null ? 0 : pageIndex;n<end;n++) {
            var entry=plan.pages[n], spec=loadProject(entry), file=spec.file, project=spec.data;
            if(project.coverage_reviewed!==true)throw new Error('Página sin revisar: '+file.fsName);
            var destination=null;
            var doc=job && job.pageDocument;
            var source=null;
            if(!doc) {
                if(job)throw new Error('Falta el PSD de la página activa.');
                source=project.raw?File(file.parent.fsName+'/'+project.raw):File(project.image);
                if(!source.exists)throw new Error('No existe la imagen: '+source.fsName);
                var original=null;
                for(var j=0;j<app.documents.length;j++) {
                    try{if(app.documents[j].fullName.fsName===source.fsName){original=app.documents[j];break;}}catch(ignore){}
                }
                var openedHere=!original;
                if(openedHere)original=app.open(source);
                try { doc=original.duplicate(source.name+'_PREPARACION',false); }
                finally { if(openedHere)original.close(SaveOptions.DONOTSAVECHANGES); }
                created.push(doc);
            }
            app.activeDocument=doc;
            var resolution=parseFloat(String(doc.resolution));
            if(!isFinite(resolution) || resolution<=0)throw new Error('Resolución inválida: '+doc.name);
            if(job && job.stage==='typeo' && job.scaled_typeo_ppi && resolution!==Number(job.scaled_typeo_ppi)) {
                throw new Error('La resolución de '+doc.name+' no coincide con la prevista: '+resolution+' ppp.');
            }
            var pointPerPixel=72/resolution;
            if(doc.width.as('px')!==project.width||doc.height.as('px')!==project.height)throw new Error('Dimensiones diferentes a la revisión.');
            if(job && job.typeDone>0) {
                var rootTextCount=0;
                for(var g=0;g<doc.artLayers.length;g++) {
                    if(doc.artLayers[g].kind===LayerKind.TEXT)rootTextCount++;
                }
                if(rootTextCount<job.typeDone) {
                    throw new Error('El PSD no contiene las capas de typeo ya guardadas.');
                }
            }
            if(!job){var instructions=doc.layerSets.add();instructions.name='LIMPIEZA_PENDIENTE_VER_PROYECTO_PS_JSON';}
            var loaded=entry.loadedTypeo||preloadUnits(project,entry);
            var pending=[];
            var saveGuides=!job || job.psdGuides===true;
            if(doc.activeLayer.typename==='LayerSet' && doc.artLayers.length)doc.activeLayer=doc.artLayers[0];
            var creating=null;
            try {
            for(var k=job?job.typeDone:0;k<loaded.length;k++) {
                var unit=loaded[k].unit;
                creating=unit.id;
                if(!unit.reviewed)throw new Error('Texto sin revisar: '+unit.id);
                var r=unit.typeo_bbox||unit.placement_bbox;
                if(unit.typeo_reconstruction_pending||unit.typeo_collision_pending)throw new Error('Geometria de typeo pendiente: '+unit.id);
                if(unit.typeo_frame) {
                    if(unit.typeo_frame.length!==4)throw new Error('Cuadro invalido: '+unit.id);
                    var corners=[[r[0],r[1]],[r[2]-1,r[1]],[r[2]-1,r[3]-1],[r[0],r[3]-1]];
                    for(var c=0;c<4;c++)if(!insidePolygon(corners[c][0],corners[c][1],unit.typeo_frame))throw new Error('Texto fuera de su cuadro: '+unit.id);
                }
                if(saveGuides) {
                    if(unit.balloon_polygon)polygonPath(doc,'GLOBO_'+unit.id,unit.balloon_polygon);
                    if(unit.typeo_polygon)polygonPath(doc,'TYPEO_RECONSTRUIDO_'+unit.id,unit.typeo_polygon);
                    if(unit.typeo_frame)polygonPath(doc,'CUADRO_TEXTO_'+unit.id,unit.typeo_frame);
                    polygonPath(doc,'TYPEO_'+unit.id,[[r[0],r[1]],[r[2]-1,r[1]],[r[2]-1,r[3]-1],[r[0],r[3]-1]]);
                }
                var layer=doc.artLayers.add();
                var parent=layer.parent;
                if(parent.typename==='LayerSet') {
                    while(parent.parent.typename==='LayerSet')parent=parent.parent;
                    layer.move(parent,ElementPlacement.PLACEBEFORE);
                }
                layer.name=unit.id+'_'+(unit.translation?(job?'TYPEO':'BORRADOR'):'SIN_TRADUCCION');
                layer.kind=LayerKind.TEXT;
                layer.visible=true;
                var item=layer.textItem, input=loaded[k];
                var prepared=input.prepared && input.prepared.lines && input.prepared.size_px ? input.prepared : null;
                var typography=unit.manga_typography||{};
                item.kind=TextType.PARAGRAPHTEXT;
                item.position=[r[0],r[1]];
                item.width=r[2]-r[0];item.height=r[3]-r[1];
                var font=input.font;
                var basePt=typography.size_pt*(typography.reference_width?project.width/typography.reference_width:1);
                var fixedSize=typeof typography.fixed_size_pt==='number' && typography.fixed_size_pt>0;
                var sizePt;
                if(fixedSize) {
                    sizePt=typography.fixed_size_pt;
                } else if(prepared && prepared.size_pt) {
                    sizePt=parseFloat(prepared.size_pt);
                } else if(prepared) {
                    sizePt=parseFloat(String(prepared.size_px))*pointPerPixel;
                } else if(typography.size) {
                    sizePt=Math.max(4,typography.size*(typography.size_multiplier||1))*pointPerPixel;
                } else {
                    sizePt=Math.max(4,(basePt||20)*(typography.size_multiplier||1));
                }
                var composed=prepared && prepared.ink_px;
                if(composed && !prepared.angle) {
                    var estimate=prepared.ink_px;
                    var vertical=(r[3]-r[1]-estimate[1]-estimate[3])/2-prepared.size_px;
                    var opticalX=prepared.alignment==='left'?estimate[0]:prepared.alignment==='right'?
                        estimate[2]:(estimate[0]+estimate[2])/2;
                    item.position=[r[0]-opticalX,r[1]+vertical];
                }
                var leading=composed?prepared.leading_pct:typography.leading_pct||(prepared?120:0);
                if(!isFinite(sizePt) || sizePt<=0)throw new Error('Tamaño inválido: '+unit.id+' en '+resolution+' ppp.');
                var horizontal=composed?prepared.horizontal_scale_pct:typography.horizontal_scale_pct;
                if(horizontal)item.horizontalScale=horizontal;
                if(composed && prepared.vertical_scale_pct!==undefined)item.verticalScale=prepared.vertical_scale_pct;
                if(composed && prepared.tracking!==undefined)item.tracking=prepared.tracking;
                if(composed && prepared.kerning) {
                    item.autoKerning=prepared.kerning==='optical'?AutoKernType.OPTICAL:
                        prepared.kerning==='manual'?AutoKernType.MANUAL:AutoKernType.METRICS;
                }
                if(typeof typography.faux_bold==='boolean')item.fauxBold=typography.faux_bold;
                if(typeof typography.faux_italic==='boolean')item.fauxItalic=typography.faux_italic;
                var alignment=composed?prepared.alignment:typography.justification;
                item.justification=alignment==='left'?Justification.LEFT:
                    alignment==='right'?Justification.RIGHT:Justification.CENTER;
                var color=new SolidColor();
                color.rgb.hexValue=unit.kind==='bubble_black'?'FFFFFF':'000000';
                var rgb=composed && prepared.color ? prepared.color : typography.color;
                if(rgb) {
                    color.rgb.red=rgb[0];color.rgb.green=rgb[1];color.rgb.blue=rgb[2];
                }
                item.color=color;
                var lightInk=(color.rgb.red*.2126+color.rgb.green*.7152+color.rgb.blue*.0722)>=150;
                if(prepared && input.symbols)doc.activeLayer=layer;
                var contents=prepared?prepared.lines:input.text;
                item.contents=contents;
                if(composed) {
                    item.hyphenation=false;
                    if(prepared.box_px)for(var coord=0;coord<4;coord++) {
                        if(Math.abs(prepared.box_px[coord]-r[coord])>.1) {
                            throw new Error('El cuadro del plan cambió para '+unit.id);
                        }
                    }
                    if(prepared.font_option>0 && job && job.reportStep) {
                        job.reportStep('fuente autorizada '+prepared.font+' en '+unit.id+' (preferida: '+prepared.font_requested+')');
                    }
                }
                if(font)item.font=font.postScriptName;
                setTextSize(item,sizePt,leading);
                if(prepared)applySymbolFont(contents,font,input.symbols);
                var minSize=fixedSize?sizePt:Math.min(sizePt,
                    prepared&&prepared.minimum_size_px?sizePt*prepared.minimum_size_px/prepared.size_px:
                    typography.min_size_pt?typography.min_size_pt*(typography.reference_width?
                        project.width/typography.reference_width:1)*pointPerPixel:sizePt*.70);
                pending.push({layer:layer,unit:unit,box:r,input:input,prepared:prepared,leading:leading,
                    minSize:minSize,fixedSize:fixedSize,lightInk:lightInk,alignment:alignment});
            }
            } catch(error) {
                throw new Error(entry.relative_project+' / '+creating+' al crear la capa y sus guías: '+error.message);
            }
            for(var k=0;k<pending.length;k++) {
                var part=pending[k], layer=part.layer, unit=part.unit;
                var typography=unit.manga_typography||{};
                doc.activeLayer=layer;
                if(part.input.text) {
                    if(job && job.reportStep) {
                        job.reportStep('ajustando texto ' + (job.typeDone+k+1) + '/' + loaded.length + ' | ' + unit.id);
                    }
                    try {
                        var angle=part.prepared && part.prepared.angle!==undefined?part.prepared.angle:
                            (typography.force_horizontal?0:(unit.typeo_rotation||0));
                        var checkedInk=part.prepared && !angle ? preparedInk(layer,part) : null;
                        var resized=false;
                        if(part.prepared && part.prepared.ink_px && !angle && !checkedInk) {
                            var item=layer.textItem;
                            var smaller=item.size.as('pt')*.96;
                            if(part.fixedSize || smaller<part.minSize) {
                                throw new Error('Los renglones preparados no caben con el tamaño autorizado.');
                            }
                            if(job && typeof job.typeFallbacks==='number')job.typeFallbacks++;
                            setTextSize(item,smaller,part.leading);
                            applyTextFonts(item,part.prepared.lines,part.input.font,part.input.symbols);
                            checkedInk=preparedInk(layer,part);
                            if(!checkedInk)throw new Error('Photoshop corta los renglones preparados. Revisa el cuadro.');
                            resized=true;
                        }
                        if(part.prepared && (angle || checkedInk)) {
                            fitPreparedText(layer,part.input,part.box,part.leading,part.alignment,angle,
                                part.minSize,part.fixedSize || resized,checkedInk);
                        } else {
                            if(angle)throw new Error('Prepara el typeo inclinado con preparar_final.py.');
                            if(job && typeof job.typeFallbacks==='number')job.typeFallbacks++;
                            var roundBalloon=!!unit.balloon_polygon && unit.kind!=='cartela' &&
                                typography.justification!=='left' && typography.justification!=='right';
                            fitParagraph(layer,part.input.text,part.box,part.leading,typography.justification,
                                roundBalloon,part.input.font,part.input.symbols,part.minSize);
                        }
                    }
                    catch(fitError) { throw new Error(entry.relative_project+' / '+unit.id+': '+fitError.message); }
                }
                var border=unit.typeo_style&&unit.typeo_style.stroke;
                if(typography.stroke_white_px>0 && (!border||typography.stroke_white_px>border.width_px)) {
                    border={enabled:true,color:'#FFFFFF',position:'outside',width_px:typography.stroke_white_px};
                }
                if(typography.stroke_black_px>0) {
                    border={enabled:true,color:'#000000',position:'outside',width_px:typography.stroke_black_px};
                }
                if(unit.kind==='outside') {
                    var strokeWidth=border&&border.enabled?border.width_px:(typography.outside_white_stroke_at_2000||7)*project.width/2000;
                    border={enabled:true,color:part.lightInk?'#000000':'#FFFFFF',position:'outside',width_px:Math.max(1,strokeWidth)};
                    typography.sin_borde_forzado=false;
                }
                if(part.prepared && part.prepared.stroke)border=part.prepared.stroke;
                var effects=part.prepared && part.prepared.effects;
                if(effects) {
                    effects.sin_borde_forzado=typography.sin_borde_forzado;
                }
                try { applyOutline(doc,layer,border,effects||typography); }
                catch(error) { throw new Error(entry.relative_project+' / '+unit.id+' al aplicar el contorno: '+error.message); }
                layer.visible=!!part.input.text;
            }
            if(job) {
                job.typeComposed=job.typeDone+pending.length;
                if(job.markType && pending.length) {
                    job.markType(job.typeComposed,pending[pending.length-1].unit.id);
                }
                continue;
            }
            var pageName=project.raw?file.parent.name:source.name;
            var target=output, dirs=entry.relative_project.split('/').slice(1,-2);
            for(var di=0;di<dirs.length;di++){target=Folder(target.fsName+'/'+dirs[di]);if(!target.exists&&!target.create())throw new Error('Carpeta inaccesible');}
            if(!job)destination=File(target.fsName+'/'+pageName.replace(/\.[^.]+$/,'')+'_preparacion.psd');
            if(destination.exists)throw new Error('Ya existe el PSD; usa una carpeta de salida nueva: '+destination.name);
            var options=new PhotoshopSaveOptions();options.layers=true;var tmp=File(destination.parent.fsName+'/.typeo_'+new Date().getTime()+'_'+destination.name);
            try {
                doc.saveAs(tmp,options,true,Extension.LOWERCASE);
                if(destination.exists || !tmp.rename(destination.name))throw new Error('Error al publicar '+destination.name);
            } finally {if(tmp.exists && tmp.fsName!==destination.fsName)tmp.remove();}
            doc.close(SaveOptions.DONOTSAVECHANGES);created.pop();done++;
        }
        if(!job)alert('Preparación terminada: '+done+' PSD. Las máscaras están junto a proyecto_ps.json. Limpieza, traducción y ajuste tipográfico siguen pendientes.');
    } finally {
        app.preferences.smartQuotes=oldSmartQuotes;
        app.preferences.rulerUnits=oldUnits;
        // Only documents created here; never close existing user documents.
        for(var q=0;q<created.length;q++){try{created[q].close(SaveOptions.DONOTSAVECHANGES);}catch(ignoreClose){}}
    }
})();
