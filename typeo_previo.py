"""Compose reviewed dialogue with the installed fonts before Photoshop runs."""
from functools import lru_cache
from math import cos, isfinite, radians, sin
from pathlib import Path
import os
import re

from fontTools.ttLib import TTCollection, TTFont, TTLibError
from PIL import ImageFont


SYMBOLS = frozenset('♡♥♪★☆')
SYMBOL_FONT = 'NeetsHandRegular'
METRIC_SIZE = 128
DEPENDENT_WORDS = frozenset('a al con de del el en la las lo los me mi ni para por se su te tu un una y'.split())


@lru_cache(maxsize=1)
def font_files():
    folders = (
        Path(os.environ.get('ProgramFiles', 'C:/Program Files'))
        / 'Adobe/Adobe Photoshop 2025/Required/PDFL/Resource/Fonts',
        Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts',
        Path(os.environ.get('USERPROFILE', str(Path.home()))) / 'AppData/Local/Microsoft/Windows/Fonts',
    )
    return tuple(path for folder in folders if folder.is_dir() for path in sorted(folder.iterdir())
                 if path.suffix.lower() in {'.ttf', '.otf', '.ttc'})


@lru_cache(maxsize=1)
def fonts():
    registry = {}
    for path in font_files():
        ext = path.suffix.lower()
        try:
            collection = TTCollection(path, lazy=True) if ext == '.ttc' else None
            faces = collection.fonts if collection else [TTFont(path, lazy=True)]
            try:
                for index, face in enumerate(faces):
                    name = face['name']
                    windows_names = sorted(
                        (n for n in name.names if n.nameID == 6 and n.platformID == 3),
                        key=lambda n: n.langID != 1033,
                    )
                    ps = windows_names[0].toUnicode() if windows_names else name.getDebugName(6)
                    if not ps:
                        continue
                    record = (ps, path, index)
                    registry[ps.casefold()] = record
                    for alias in name.names:
                        if alias.nameID == 4 and (alias.platformID == 3 or not windows_names):
                            registry.setdefault(alias.toUnicode().casefold(), record)
            finally:
                for face in faces:
                    face.close()
        except (OSError, TTLibError, KeyError):
            continue
    return registry


@lru_cache(maxsize=64)
def metrics(path, index):
    with TTFont(path, fontNumber=index, lazy=True) as face:
        glyphs = frozenset(face.getBestCmap() or {})
    return ImageFont.truetype(str(path), METRIC_SIZE, index=index), glyphs


def resolve_font(names, text, *, allow_neets_text=False):
    for name in names:
        record = fonts().get(name.casefold())
        if not record or (not allow_neets_text and record[0].casefold() == SYMBOL_FONT.casefold()):
            continue
        font, glyphs = metrics(*record[1:])
        printable = text if ord('…') in glyphs else text.replace('…', '...')
        if '-' in printable and ord('-') not in glyphs:
            for dash in ('\u2010', '\u2212', '\u2013'):
                if ord(dash) in glyphs:
                    printable = printable.replace('-', dash)
                    break
        if all(ch.isspace() or ch in SYMBOLS or ord(ch) in glyphs for ch in printable):
            return record, font, printable
    raise ValueError(f'No hay una fuente del perfil instalada que cubra el texto ({", ".join(names)}).')


VOWELS = frozenset('aeiouáéíóúü')
STRONG = frozenset('aeoáéó')
WORD = re.compile(r'([^\w]*)([a-záéíóúüñ]+)([^\w]*)', re.I)
ONSETS = frozenset('ch ll rr bl br cl cr dr fl fr gl gr pl pr tr'.split())


@lru_cache(maxsize=1)
def spanish_dictionary():
    try:
        import pyphen
    except ImportError:
        return None
    return pyphen.Pyphen(lang='es', left=2, right=2)


@lru_cache(maxsize=8192)
def spanish_boundaries(letters):
    """Count vowel nuclei independently of the dictionary's printable break points."""
    nuclei = []
    for i, letter in enumerate(letters):
        if letter == 'u' and i and letters[i-1] in 'qg' and letters[i+1:i+2] in ('e', 'é', 'i', 'í'):
            continue
        if letter not in VOWELS and not (letter == 'y' and i == len(letters)-1):
            continue
        if nuclei:
            group = nuclei[-1]
            left = group[-1]
            a = letters[left]
            joined = letters[left+1:i] in ('', 'h') and not (
                a == letter or a in 'íú' or letter in 'íú' or a in STRONG and letter in STRONG)
            if joined and (len(group) == 1 or len(group) == 2 and
                           letters[group[0]] not in STRONG and a in STRONG and letter not in STRONG):
                group.append(i)
                continue
        nuclei.append([i])
    boundaries = []
    for first, second in zip(nuclei, nuclei[1:]):
        left, right = first[-1], second[0]
        cluster = letters[left+1:right]
        ending = 2 if (cluster[-2:] in ONSETS or cluster[-2:] in ('qu', 'gu')) else min(1, len(cluster))
        boundaries.append(right-ending)
    return len(nuclei), tuple(boundaries)


@lru_cache(maxsize=8192)
def hyphen_points(word):
    match = WORD.fullmatch(word)
    if not match or '-' in word or (match[2].isupper() and len(match[2]) <= 6) or '.' in match[3] and len(match[2]) < 6:
        return ()
    letters = match[2].lower()
    count, boundaries = spanish_boundaries(letters)
    if count < 4:
        return ()
    dictionary = spanish_dictionary()
    allowed = set(dictionary.positions(letters)) if dictionary else set(boundaries)
    return tuple((index+len(match[1]), min(side, count-side) >= 2)
                 for side, index in enumerate(boundaries, 1)
                 if index in allowed and 2 <= index <= len(letters)-2)


def syllable_cuts(word):
    return [index for index, _ in hyphen_points(word)]


def segment_words(text, protected, original_words):
    tokens = text.split()
    originals = original_words if len(original_words) == len(tokens) else tokens
    result = []
    for i, (token, original) in enumerate(zip(tokens, originals)):
        match = WORD.fullmatch(original)
        word = match[2] if match else ''
        starts_sentence = i == 0 or bool(re.search(r'[.!?…]["»”)]*$', originals[i-1]))
        proper = word.istitle() and not starts_sentence
        cuts = () if proper or word.casefold() in protected else hyphen_points(original)
        result.append((token, cuts if len(original) == len(token) else ()))
    return result


def wrap_paragraph(text, limit, measure, centered, hyphens, *, protected=frozenset(),
                   original_words=(), describe=False, tokens=None):
    if tokens is None:
        tokens = segment_words(text, protected, original_words) if hyphens else [(word, ()) for word in text.split()]
    count = len(tokens)
    best = {(count, 0): (0., (), ())}
    for start in range(count-1, -1, -1):
        for offset in (*reversed([i for i, _ in tokens[start][1]]), 0):
            line = ''
            options = []
            for end in range(start, count):
                word, cuts = tokens[end]
                first = end == start
                prefix = line if first else line+' '
                # A suffix consumed at the start of the line cannot split again.
                if not (first and offset):
                    for index, preferred in cuts:
                        display = prefix+word[:index]+'-'
                        following = best.get((end, index))
                        if following is not None and measure(display) <= limit:
                            cost = .32 + (.22 if not preferred else 0) + (.65 if offset else 0)
                            options.append((display, following, cost, (end,index)))
                line = prefix+word[offset if first else 0:]
                if measure(line) > limit:
                    break
                following = best.get((end+1, 0))
                if following is not None:
                    weak = end+1 < count and word.casefold() in DEPENDENT_WORDS
                    options.append((line, following, .12 if weak else 0, None))
            winner = None
            for display, following, penalty, cut in options:
                target = .85 if centered else .94
                cost = 1 + .35*(target-measure(display)/limit)**2 + penalty + following[0]
                if winner is None or cost < winner[0]:
                    winner = cost, (display, *following[1]), (cut, *following[2])
            if winner is not None:
                best[start, offset] = winner
    result = best.get((0, 0))
    if result is None:
        return None
    return (list(result[1]), list(result[2])) if describe else list(result[1])


def balance_centered_lines(text, line_count, limit, measure, tapered):
    """Fit the same number of lines, keeping the block centred and avoiding short tails."""
    words = text.split()
    total = len(words)
    weights = [1.0] * line_count
    if tapered and line_count >= 3:
        weights[0] = weights[-1] = .84
    mean_width = (measure(' '.join(words)) - (line_count-1)*measure(' ')) / sum(weights)

    @lru_cache(maxsize=None)
    def fit(start, row):
        if row == line_count:
            return (0., ()) if start == total else None
        target = min(limit, mean_width * weights[row])
        best = None
        for end in range(start+1, total-(line_count-row-1)+1):
            line = ' '.join(words[start:end])
            width = measure(line)
            if width > limit:
                break
            rest = fit(end, row+1)
            if rest is not None:
                weak_break = end < total and words[end-1].casefold() in DEPENDENT_WORDS
                score = ((width-target)/limit)**2 + .065 * weak_break + rest[0]
                if best is None or score < best[0]:
                    best = score, (line, *rest[1])
        return best

    result = fit(0, 0)
    return list(result[1]) if result is not None else None


@lru_cache(maxsize=8192)
def run_metrics(face, text, italic, bold, tracking=0, kerning='metrics'):
    spacing = tracking*METRIC_SIZE/1000
    if text and (spacing or kerning == 'manual'):
        step = left = right = top = bottom = 0
        for index, char in enumerate(text):
            if index and kerning != 'manual':
                step = face.getlength(text[:index+1])-face.getlength(char)+spacing*index
            x0, y0, x1, y1 = run_metrics(face, char, italic, bold)[:4]
            left, right = min(left, step+x0), max(right, step+x1)
            top, bottom = min(top, y0), max(bottom, y1)
            step += face.getlength(char)+spacing
        return left, top, right, bottom, step-spacing
    x0, y0, x1, y1 = face.getbbox(text, anchor='ls')
    if italic:
        x0 -= max(0, y1)*.25
        x1 += max(0, -y0)*.25
    if bold and text.strip():
        x1 += METRIC_SIZE*.025
        y0 -= METRIC_SIZE*.015
    return x0, y0, x1, y1, face.getlength(text)


def prepare_unit(unit, page_width, default_font=None, *, balance_lines=True, ppi=72,
                 defer_fixed=False):
    style = unit.get('manga_typography', {})
    names = style.get('fonts') or ([style['font']] if style.get('font') else [])
    if not names and not default_font:
        default_font = 'ArialMT'
    allow_neets_text = unit.get('kind') == 'outside' and style.get('allow_neets_text') is True
    if style.get('exact_font') and names:
        names = names[:1]
    if not names and default_font:
        names = [*names, default_font]
    original_text = unit['translation'].replace('\r\n', '\n').replace('\r', '\n').strip()
    text = original_text.upper() if style.get('uppercase') else original_text
    record, font, text = resolve_font(names, text, allow_neets_text=allow_neets_text)
    can_hyphenate = ord('-') in metrics(*record[1:])[1]
    protected = frozenset(word.casefold() for word in style.get('hyphen_protected', ())) | frozenset(
        word.casefold() for term in unit.get('glossary_matches', {}).values()
        for word in re.findall(r'[^\W\d_]+', term))
    original_paragraphs = [line.split() for line in original_text.split('\n')]
    tracking = style.get('tracking', 0)
    kerning = style.get('kerning', 'metrics')
    if not isfinite(tracking) or kerning not in ('metrics', 'optical', 'manual'):
        raise ValueError('Tracking o kerning no válido.')
    vertical = (style.get('vertical_scale_pct') or 100)/100
    symbols = SYMBOLS.intersection(text)
    symbol_font = None
    if symbols:
        symbol_record = fonts().get(SYMBOL_FONT.casefold())
        if symbol_record:
            symbol_font, glyphs = metrics(*symbol_record[1:])
        if not symbol_record or any(ord(c) not in glyphs for c in symbols):
            raise ValueError('Falta NeetsHandRegular con los símbolos necesarios: ' + ''.join(sorted(symbols)))

    @lru_cache(maxsize=None)
    def measure(line):
        parts = re.split(r'([♡♥♪★☆])', line) if symbols else [line]
        advance = 0
        left = right = top = bottom = None
        for part in filter(None, parts):
            face = symbol_font if part in SYMBOLS else font
            x0, y0, x1, y1, length = run_metrics(
                face, part, bool(style.get('faux_italic')), bool(style.get('faux_bold')), tracking, kerning)
            if part.strip():
                left = advance+x0 if left is None else min(left, advance+x0)
                right = advance+x1 if right is None else max(right, advance+x1)
                top = y0 if top is None else min(top, y0)
                bottom = y1 if bottom is None else max(bottom, y1)
            advance += length + (tracking*METRIC_SIZE/1000 if symbols else 0)
        left, right = left or 0, right or 0
        width = max(right, advance)-min(0, left)
        return tuple(value/METRIC_SIZE for value in (width, top or 0, bottom or 0, left, right, advance))

    box = unit.get('typeo_bbox') or unit['placement_bbox']
    width, height = box[2]-box[0], box[3]-box[1]
    reference = style.get('reference_width') or page_width
    base = style.get('size') or (style.get('size_pt') or 20)*page_width/reference
    nominal = max(4, base*style.get('size_multiplier', 1))
    fixed_setting = style.get('fixed_size_pt')
    fixed_points = type(fixed_setting) in (int, float) and fixed_setting > 0
    reviewed_size = (unit.get('typeo_layout_override') or {}).get('size')
    if fixed_points:
        nominal = fixed_setting*ppi/72
    if min(width, height, nominal) <= 0:
        raise ValueError('El cuadro o tamaño de typeo es inválido.')
    minimum = nominal if fixed_points or reviewed_size is not None else max(4, nominal*.70)
    if not fixed_points and reviewed_size is None and style.get('min_size_pt'):
        minimum = min(nominal, max(4, style['min_size_pt']*page_width/reference))
    leading = (style.get('leading_pct') or 120)/100
    horizontal = (style.get('horizontal_scale_pct') or 100)/100
    if not all(isfinite(value) and value > 0 for value in (nominal, minimum, leading, horizontal, vertical)):
        raise ValueError('El tamaño, el interlineado y la escala horizontal deben ser positivos.')
    alignment = style.get('justification') or 'center'
    centered = alignment not in ('left', 'right')
    angle = 0 if style.get('force_horizontal') else radians(unit.get('typeo_rotation', 0))
    along, across = abs(cos(angle)), abs(sin(angle))
    preferred = [(leading, horizontal)]
    min_leading = (style.get('min_leading_pct') or leading*100)/100
    min_horizontal = (style.get('min_horizontal_scale_pct') or horizontal*100)/100
    if not 0 < min_leading <= leading or not 0 < min_horizontal <= horizontal:
        raise ValueError('Los límites del estilo deben conservar el interlineado y la escala permitidos.')
    if min_leading < leading:
        preferred.append((min_leading, horizontal))
    if min_horizontal < horizontal:
        preferred.append((min_leading, min_horizontal))
    weights = dict(size=.30, shape=.25, reading=.20, balance=.15, hyphens=.10)
    weights.update(style.get('composition_weights', {}))
    # Give Photoshop room for small differences in paragraph and font metrics.
    target_width, target_height = width * .94, height * .90
    line_width = min(target_width / max(along, 1e-9), target_height / max(across, 1e-9))
    width_ratios = (1, .85, .7, .55, .4) if angle else (1,)
    balloon = unit.get('balloon_polygon')
    balance = bool(balance_lines and centered and not angle and balloon
                   and unit.get('kind') in ('bubble_white', 'bubble_black')
                   and not unit.get('typeo_layout_override'))
    tapered = False
    if balance:
        xs, ys = zip(*balloon)
        area = abs(sum(x * balloon[i-1][1] - y * balloon[i-1][0]
                       for i, (x, y) in enumerate(balloon))) / 2
        tapered = area < .88 * (max(xs)-min(xs)) * (max(ys)-min(ys))

    paragraphs = text.split('\n')
    full_words = tuple(tuple((word, ()) for word in p.split()) for p in paragraphs)
    split_words = tuple(tuple(segment_words(p, protected, original_paragraphs[i]))
                        for i, p in enumerate(paragraphs)) if can_hyphenate else full_words
    has_breaks = any(cuts for paragraph in split_words for _, cuts in paragraph)

    def ink_geometry(lines, size, spacing, scale):
        extents = []
        for index, line in enumerate(lines):
            if not line:
                continue
            _, top, bottom, left, right, advance = measure(line)
            shift = 0 if alignment == 'left' else (1 if alignment == 'right' else .5)
            extents.append(((left-advance*shift)*scale, index*spacing+top*vertical,
                            (right-advance*shift)*scale, index*spacing+bottom*vertical))
        if not extents:
            return None
        bounds = [min(r[0] for r in extents), min(r[1] for r in extents),
                  max(r[2] for r in extents), max(r[3] for r in extents)]
        return [value*size for value in bounds]

    def row_capacity(y):
        intersections = []
        for (x0, y0), (x1, y1) in zip(balloon, [*balloon[1:], balloon[0]]):
            if min(y0, y1) <= y < max(y0, y1):
                intersections.append(x0+(x1-x0)*(y-y0)/(y1-y0))
        center = (box[0]+box[2])/2
        intersections.sort()
        for left, right in zip(intersections[::2], intersections[1::2]):
            if left <= center <= right:
                return max(.18, min(1, 2*min(center-left, right-center)/target_width))
        return .18

    def compose(size, spacing, scale, width_factor=1., *, optimized=True, allow_split=True, tight=False):
        safe_width, safe_height = (width*.98, height*.96) if tight else (target_width, target_height)
        limit_px = (min(safe_width/max(along, 1e-9), safe_height/max(across, 1e-9))
                    if tight else line_width)*width_factor
        candidates = []
        ratios = width_ratios if angle else ((1, .88, .76) if balance and optimized else (1,))
        for ratio in ratios:
            limit = limit_px*ratio/(size*scale)
            for split in (False, True) if has_breaks and allow_split else (False,):
                wrap = [wrap_paragraph('', limit, lambda line: measure(line)[0], centered, split,
                                       describe=True, tokens=words)
                        for words in (split_words if split else full_words)]
                if any(p is None for p in wrap):
                    continue
                lines = [line for rows, _ in wrap for line in (rows or [''])]
                cuts = [(i, word, index) for i, (_, edits) in enumerate(wrap)
                        for cut in edits if cut is not None for word, index in [cut]]
                if split and not cuts:
                    continue
                options = [lines]
                if balance and optimized and not cuts and len(paragraphs)==1 and 2 <= len(lines) <= 12:
                    shaped = balance_centered_lines(text, len(lines), limit, lambda line: measure(line)[0], tapered)
                    if shaped and shaped != lines:
                        options.append(shaped)
                for candidate in options:
                    ink = ink_geometry(candidate, size, spacing, scale)
                    if ink is None:
                        continue
                    ink_width, ink_height = ink[2]-ink[0], ink[3]-ink[1]
                    if (ink_width*along+ink_height*across > safe_width or
                            ink_width*across+ink_height*along > safe_height):
                        continue
                    if not optimized:
                        return candidate, cuts, ink, 0.
                    widths = [measure(line)[0]*scale*size/target_width for line in candidate]
                    mean = sum(widths)/len(widths)
                    shape = 0.
                    if balance and len(candidate)>1:
                        center_y = (box[1]+box[3]-ink[1]-ink[3])/2
                        available = [row_capacity(center_y+i*spacing*size) for i in range(len(candidate))]
                        relative = [w/c for w, c in zip(widths, available)]
                        aim = sum(relative)/len(relative)
                        shape = sum((w-aim)**2 for w in relative)/len(relative)
                    weak = sum(line.split()[-1].casefold() in DEPENDENT_WORDS
                               for line in candidate[:-1] if line)
                    isolated = sum(len(line.split()) == 1 and len(line) <= 3 for line in candidate)
                    score = (weights['size']*abs(size-nominal)/nominal + weights['shape']*shape
                             + weights['reading']*(.09*(weak+isolated)+.045*(len(candidate)-1))
                             + weights['balance']*sum((w-mean)**2 for w in widths)/len(widths)
                             + weights['hyphens']*.30*len(cuts))
                    candidates.append((candidate, cuts, ink, score))
            if angle and candidates:
                break
        return min(candidates, key=lambda item: item[3], default=None)

    growth = 1.
    if not angle and not fixed_setting and reviewed_size is None:
        if unit.get('kind') in ('bubble_white', 'bubble_black') and unit.get('balloon_polygon'):
            growth = style.get('max_size_ratio', 1 if (style.get('legacy_style') or unit.get('balloon_type')) else 1.6)
        elif unit.get('kind') == 'outside' and unit.get('typeo_frame'):
            growth = style.get('max_size_ratio', 1 if (style.get('legacy_style') or unit.get('balloon_type')) else 1.2)
    spacing, scale = preferred[0]
    size = nominal
    chosen = None
    for spacing, scale in preferred:
        chosen = compose(size, spacing, scale, optimized=balance_lines)
        if chosen is not None:
            break
    if chosen is not None and growth > 1 and not chosen[1]:
        upper = nominal*growth
        trial = compose(upper, spacing, scale, optimized=False, allow_split=False)
        if trial is not None:
            size, chosen = upper, trial
        while upper-size > .2:
            probe = (upper+size)/2
            trial = compose(probe, spacing, scale, optimized=False, allow_split=False)
            if trial is None:
                upper = probe
            else:
                size, chosen = probe, trial
        chosen = compose(size, spacing, scale, optimized=balance_lines, allow_split=False) or chosen
    tight = False
    if chosen is None:
        tight = True
        chosen = compose(size, spacing, scale, optimized=balance_lines, tight=True)
    if chosen is None and minimum < nominal:
        upper = nominal
        # Establish a feasible size before refining it. Each step tests both kinds of wrap.
        while size > minimum and chosen is None:
            upper, size = size, max(minimum, size*.91)
            chosen = compose(size, spacing, scale, optimized=False, tight=tight)
        if chosen is not None:
            while upper-size > .2:
                probe = (size+upper)/2
                trial = compose(probe, spacing, scale, optimized=False, tight=tight)
                if trial is None:
                    upper = probe
                else:
                    size, chosen = probe, trial
            chosen = compose(size, spacing, scale, optimized=balance_lines, tight=tight) or chosen
    if chosen is not None:
        lines, cuts, ink, score = chosen
        prepared = {'font': record[0], 'text': text, 'translation': unit['translation'],
                    'lines': '\r'.join(lines), 'hyphenation': cuts, 'score': round(score, 5),
                    'size_px': round(size, 2), 'minimum_size_px': round(minimum, 2),
                    'leading_pct': round(spacing*100, 4), 'horizontal_scale_pct': round(scale*100, 4),
                    'vertical_scale_pct': round(vertical*100, 4), 'tracking': tracking, 'kerning': kerning,
                    'angle': round(angle*180/3.141592653589793, 5),
                    'alignment': alignment, 'ink_px': [round(v, 2) for v in ink],
                    'font_requested': names[0], 'font_option': next(
                        index for index, name in enumerate(names)
                        if name.casefold() == record[0].casefold() or fonts().get(name.casefold()) == record),
                    'color': style.get('color') or ([255,255,255] if unit['kind'] == 'bubble_black' else [0,0,0]),
                    'effects': {key: style[key] for key in ('outer_glow_px', 'outer_glow_range', 'outer_glow_spread')
                                if key in style},
                    'optical_center_px': [(box[0]+box[2])/2, (box[1]+box[3])/2],
                    'box_px': list(box), 'validation': 'fits', 'tight_fit': tight}
        if fixed_points:
            prepared['fixed_size_pt'] = fixed_setting
        if not angle and balance_lines:
            alternate = compose(size, spacing, scale, width_factor=.88)
            if alternate and alternate[0] != lines:
                prepared['alternate_lines'] = '\r'.join(alternate[0])
                prepared['alternate_hyphenation'] = alternate[1]
                prepared['alternate_ink_px'] = [round(v, 2) for v in alternate[2]]
        return prepared
    if fixed_points and defer_fixed:
        return {'font': record[0], 'text': text, 'fixed_size_pt': fixed_setting}
    raise ValueError('Amplía o recompón el cuadro para conservar el tamaño del perfil.')
