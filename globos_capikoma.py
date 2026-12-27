"""Candidatos de cuerpo claro basados en Capishot fill_bodies (vendor, regions.rs)."""
import cv2
import numpy as np
from koharu_layout import Region


def cuerpos(rgb, labels):
    h, w = labels.shape
    claros = (cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY) >= 200).astype(np.uint8)
    _, ids, stats, _ = cv2.connectedComponentsWithStats(claros, connectivity=4)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    cerca = cv2.dilate((labels > 0).astype(np.uint8), kernel)
    candidatos = []
    bloqueado = np.zeros_like(claros)
    for indice in np.argsort(-stats[:, 4]):
        x, y, ancho, alto, area = stats[indice].tolist()
        if not indice or not (h / 60) ** 2 <= area <= .12 * h * w:
            continue
        roi = np.s_[y:y+alto, x:x+ancho]
        cuerpo = (ids[roi] == indice).astype(np.uint8)
        if np.any(cuerpo & bloqueado[roi]):
            continue
        contornos, _ = cv2.findContours(cuerpo, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        borde = np.zeros_like(cuerpo)
        cv2.drawContours(borde, contornos, -1, 1, 1)
        if x == 0: borde[:, 0] = 0
        if y == 0: borde[0] = 0
        if x+ancho == w: borde[:, -1] = 0
        if y+alto == h: borde[-1] = 0
        longitud = int(borde.sum())
        if longitud < 20 or np.count_nonzero(cerca[roi] & borde) < .8 * longitud:
            continue
        lleno = np.zeros_like(cuerpo)
        cv2.drawContours(lleno, contornos, -1, 1, cv2.FILLED)
        huecos = lleno - cuerpo
        _, _, partes, _ = cv2.connectedComponentsWithStats(huecos, connectivity=8)
        if np.count_nonzero(partes[1:, 4] < 400) * 10000 / area > 4:
            continue
        bloqueado[roi] |= huecos
        candidatos.append(Region('globo', 1., (x, y, x+ancho, y+alto), lleno))
    cuadrados = [r for r in candidatos if min(r.mask.shape) > .8 * max(r.mask.shape)]
    def repetido(r):
        return sum(all(abs(a-b) <= .2 * max(a,b) for a,b in zip(r.mask.shape, s.mask.shape))
                   for s in cuadrados) >= 3
    return [r for r in candidatos if min(r.mask.shape) <= .8 * max(r.mask.shape) or not repetido(r)]


def detectar(rgb, labels):
    from ballons_adapter import detect_page_globes
    from koharu_layout import duplicate
    base = cuerpos(rgb, labels)
    # Koharu aporta globos abiertos, oscuros y transparentes, y las clases de SFX.
    for region in detect_page_globes(rgb):
        if region.label != 'globo' or not any(duplicate(region, b) for b in base if b.label == 'globo'):
            base.append(region)
    return base
