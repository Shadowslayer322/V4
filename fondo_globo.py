"""Clasificar el fondo visible del globo sin alterar la geometría de typeo."""
import cv2
import numpy as np


def verificar_fondo_local(rgb, tinta, puntos, fondo, editorial=False, tolerancia=0):
    """Validate a manually reviewed solid fill next to the actual letters."""
    if tinta is None or not tinta.any():
        return False
    ink = (tinta > 0).astype(np.uint8)
    outer = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    ring = (cv2.dilate(ink, outer) > 0) & (cv2.dilate(ink, np.ones((5, 5), np.uint8)) == 0)
    if puntos:
        interior = np.zeros(ink.shape, np.uint8)
        cv2.fillPoly(interior, [np.asarray(puntos, dtype=np.int32)], 1)
        ring &= interior > 0
    else:
        interior = None
    pixels = rgb[ring]
    distance = 255 - pixels.min(axis=1) if fondo == 'blanco' else pixels.max(axis=1)
    exact, noise = (.50, .02) if editorial and puntos else (.70, .01)
    if len(pixels) >= 48 and np.mean(distance <= tolerancia) >= exact and np.mean(distance > 8) <= noise:
        return True
    if interior is not None:
        dist_map = 255 - rgb.min(axis=2) if fondo == 'blanco' else rgb.max(axis=2)
        outer_tight = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        tight_ring = (cv2.dilate(ink, outer_tight) > 0) & (ink == 0) & (interior > 0)
        imm_ring = (cv2.dilate(ink, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))) > 0) & (ink == 0) & (interior > 0)
        tdist = dist_map[tight_ring]
        idist = dist_map[imm_ring]
        exact_tight = (np.mean(tdist <= tolerancia) >= .90
                       or (tolerancia == 0 and np.mean(tdist == 0) >= .84 and np.mean(tdist <= 2) >= .94))
        if (len(tdist) >= 48 and len(idist) >= 24
                and exact_tight
                and np.mean(tdist <= max(tolerancia, 4)) >= .94
                and np.mean(tdist > 8) <= .04
                and np.mean(tdist > 24) <= .03
                and np.mean(idist <= max(tolerancia, 4)) >= .95
                and np.mean(idist > 24) <= .03):
            touched = (imm_ring & (dist_map > 24)).astype(np.uint8)
            _, _, stats, _ = cv2.connectedComponentsWithStats(touched, 8)
            if not any(count > 12 for _, _, _, _, count in stats[1:]):
                return True
    if not editorial:
        return False
    if puntos:
        interior = np.zeros(ink.shape, np.uint8)
        cv2.fillPoly(interior, [np.asarray(puntos, dtype=np.int32)], 1)
        interior_libre = (interior > 0) & (cv2.dilate(ink, np.ones((3, 3), np.uint8)) == 0)
        free_pixels = rgb[interior_libre]
        if len(free_pixels) < 24:
            return False
        free_dist = 255 - free_pixels.min(axis=1) if fondo == 'blanco' else free_pixels.max(axis=1)
        return np.mean(free_dist <= max(tolerancia, 4)) >= .60 and np.mean(free_dist > 12) <= .04
    outer_tight = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    tight_ring = (cv2.dilate(ink, outer_tight) > 0) & (cv2.dilate(ink, np.ones((3, 3), np.uint8)) == 0)
    tight_pixels = rgb[tight_ring]
    if len(tight_pixels) < 24:
        return False
    tight_dist = 255 - tight_pixels.min(axis=1) if fondo == 'blanco' else tight_pixels.max(axis=1)
    return np.mean(tight_dist <= tolerancia) >= .70 and np.mean(tight_dist > 8) <= .02


def clasificar_fondo(rgb, labels, unit, tinta=None):
    puntos = unit.get('balloon_polygon')
    override = unit.get('fondo_manual')
    if override is not None:
        if override not in ('blanco', 'negro', 'transparente_o_tramado', 'indeterminado'):
            raise ValueError('Fondo manual desconocido: ' + str(override))
        if override in ('transparente_o_tramado', 'indeterminado'):
            return override
        # A manually reviewed solid can have small JPEG deviations from pure black or white.
        if verificar_fondo_local(rgb, tinta, puntos, override, unit.get('role') == 'editorial',
                                 tolerancia=2):
            return override
    if unit['kind'] == 'outside' or not puntos:
        return 'exterior'
    puntos = np.asarray(puntos, dtype=np.int32)
    h, w = labels.shape
    x, y = np.maximum(puntos.min(axis=0), 0)
    r, b = np.minimum(puntos.max(axis=0) + 1, (w, h))
    if r <= x or b <= y:
        return 'indeterminado'
    roi = np.s_[y:b, x:r]
    area = np.zeros((b-y, r-x), np.uint8)
    cv2.fillPoly(area, [puntos - (x,y)], 1)
    radio = max(2, min(7, round(min(area.shape)*.035)))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*radio+1,)*2)
    interior = cv2.erode(area, kernel, borderType=cv2.BORDER_CONSTANT, borderValue=0)
    letras = (labels[roi] != 0).astype(np.uint8)
    if tinta is not None:
        letras |= (tinta[roi] != 0).astype(np.uint8)
    libre = (interior > 0) & (cv2.dilate(letras, kernel) == 0)
    n = np.count_nonzero(libre)
    if n < max(48, interior.sum()*.12):
        return 'indeterminado'
    imagen = rgb[roi]
    oscuro = np.median(imagen[libre]) < 128
    distancia = imagen.max(axis=2) if oscuro else 255 - imagen.min(axis=2)
    # Un gris plano nunca alcanza el extremo. Admitir ruido disperso de JPEG
    # alrededor de letras y contornos sobre papel blanco o tinta negra.
    if np.mean(distancia[libre] == 0) < .94:
        return 'transparente_o_tramado'
    marcas = ((distancia > 8) & libre).astype(np.uint8)
    if np.count_nonzero(marcas) > max(5, n*.006):
        return 'transparente_o_tramado'
    if marcas.any():
        _, _, partes, _ = cv2.connectedComponentsWithStats(marcas)
        if any(pixeles >= 7 and max(ancho, alto) >= 9 for _, _, ancho, alto, pixeles in partes[1:]):
            return 'transparente_o_tramado'
    fondo = 'negro' if oscuro else 'blanco'
    if override and override != fondo:
        return 'indeterminado'
    return fondo


def actualizar_fondo(rgb, labels, unit, tinta=None):
    fondo = clasificar_fondo(rgb, labels, unit, tinta)
    if (not unit.get('fondo_manual')
            and unit['kind'] == 'bubble_white' and unit.get('balloon_polygon')
            and fondo in ('transparente_o_tramado', 'indeterminado')):
        ink = tinta if tinta is not None else np.isin(labels, unit['source_ids'])
        if verificar_fondo_local(rgb, ink, unit['balloon_polygon'], 'blanco'):
            fondo = 'blanco'
    unit['fondo_globo'] = fondo
    unit['cleaning'] = {'blanco': 'solid_white', 'negro': 'solid_black'}.get(fondo, 'generative_fill_required')
    return fondo
