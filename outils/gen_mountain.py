#!/usr/bin/env python3
"""Génère l'animation « MountAIn » pour la matrice ronde 13×13 de Verso.

Rendu vectoriel suréchantillonné (8×8 sous-pixels par LED) → niveaux 0-255 lissés.
Sorties :
  --kotlin  : app/src/main/java/fr/niakimbo/verso/generateur/MountainImages.kt
  --apercu  : page HTML qui joue l'animation sur une matrice ronde
"""
import json
import math
import random
import sys

import numpy as np

N = 13
S = 8  # sous-pixels par LED
DT = 50  # ms par image
FPS = 1000 / DT

yy, xx = np.mgrid[0:N * S, 0:N * S]
X = (xx + 0.5) / S
Y = (yy + 0.5) / S


def masque_rond():
    m = np.zeros((N, N), bool)
    for y in range(N):
        for x in range(N):
            m[y, x] = (x - 6) ** 2 + (y - 6) ** 2 <= 42
    return m


ROND = masque_rond()


def reduire(hr):
    return hr.reshape(N, S, N, S).mean(axis=(1, 3))


def demi_plan(ax, ay, bx, by, px, py):
    return (bx - ax) * (py - ay) - (by - ay) * (px - ax)


def triangle(p, X, Y):
    (ax, ay), (bx, by), (cx, cy) = p
    d1 = demi_plan(ax, ay, bx, by, X, Y)
    d2 = demi_plan(bx, by, cx, cy, X, Y)
    d3 = demi_plan(cx, cy, ax, ay, X, Y)
    neg = (d1 < 0) | (d2 < 0) | (d3 < 0)
    pos = (d1 > 0) | (d2 > 0) | (d3 > 0)
    return ~(neg & pos)


# ---------- Logo (coordonnées en LEDs, y vers le bas) ----------
# Deux montagnes de même pente : la petite devant à gauche, la grande derrière à droite,
# séparées par un sillon parallèle au flanc droit de la petite (c'est ce qui dessine le « M »).
BASE = 11.0
PENTE = 0.78          # demi-largeur par LED de hauteur
G_SOMMET = (3.3, 5.4)  # petite montagne
D_SOMMET = (6.9, 1.3)  # grande montagne
SILLON = 1.3          # largeur du sillon (horizontale)


def logo(tx=0.0, ty=0.0, sc=1.0, cx=6.5, cy=BASE, clip_base=True, gauche=1.0, droite=1.0,
         dy_g=0.0, dy_d=0.0):
    """Renvoie (gauche, droite) en haute résolution. dy > 0 : la montagne est enfoncée sous l'horizon."""
    LX = (X - tx - cx) / sc + cx
    LY = (Y - ty - cy) / sc + cy
    yg = LY - dy_g
    yd = LY - dy_d
    g = np.abs(LX - G_SOMMET[0]) <= (yg - G_SOMMET[1]) * PENTE
    d = np.abs(LX - D_SOMMET[0]) <= (yd - D_SOMMET[1]) * PENTE
    bord_g = G_SOMMET[0] + (yg - G_SOMMET[1]) * PENTE  # flanc droit de la petite
    d &= LX >= bord_g + SILLON
    if clip_base:
        lim = LY <= BASE
        g &= lim
        d &= lim
    return g.astype(float) * gauche, d.astype(float) * droite


# Version « lettre » pour le texte : pixel art net, 7 lignes comme la police.
LOGO_PIX = [
    "......#....",
    ".....###...",
    "....#####..",
    "...#.#####.",
    "..###.#####",
    ".#####.####",
    "#######.###",
]
LOGO_PIX_NIV = 0.85  # même niveau que la grande montagne
LOGO_PIX_PETITE = 0.62


def logo_pixel(x0, y0, a=1.0):
    hr = np.zeros((N * S, N * S))
    for r, ligne in enumerate(LOGO_PIX):
        for c, v in enumerate(ligne):
            if v != "#":
                continue
            # petite montagne : colonnes avant le sillon
            petite = r >= 3 and c <= 3 + (r - 3) and c >= 3 - (r - 3)
            nv = (LOGO_PIX_PETITE if petite else LOGO_PIX_NIV) * a
            px, py = x0 + c, y0 + r
            x1, x2 = max(int(round(px * S)), 0), min(int(round((px + 1) * S)), N * S)
            y1, y2 = max(int(round(py * S)), 0), min(int(round((py + 1) * S)), N * S)
            if x1 < x2 and y1 < y2:
                hr[y1:y2, x1:x2] = np.maximum(hr[y1:y2, x1:x2], nv)
    return hr


# ---------- Police 5×7 ----------
POLICE = {
    "o": ["     ", "     ", " ### ", "#   #", "#   #", "#   #", " ### "],
    "u": ["     ", "     ", "#   #", "#   #", "#   #", "#  ##", " ## #"],
    "n": ["     ", "     ", "# ## ", "##  #", "#   #", "#   #", "#   #"],
    "t": [" #   ", " #   ", "#### ", " #   ", " #   ", " #  #", "  ## "],
    "A": [" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
    "I": ["###", " # ", " # ", " # ", " # ", " # ", "###"],
}


def texte(chaine, x0, y0, niveaux):
    """Texte haute résolution (chaque pixel = carré plein) à la position fractionnaire x0, y0."""
    hr = np.zeros((N * S, N * S))
    x = x0
    for ch, nv in zip(chaine, niveaux):
        g = POLICE[ch]
        w = len(g[0])
        for r, ligne in enumerate(g):
            for c, v in enumerate(ligne):
                if v != "#":
                    continue
                px, py = x + c, y0 + r
                x1, x2 = int(round(px * S)), int(round((px + 1) * S))
                y1, y2 = int(round(py * S)), int(round((py + 1) * S))
                x1, x2 = max(x1, 0), min(x2, N * S)
                y1, y2 = max(y1, 0), min(y2, N * S)
                if x1 < x2 and y1 < y2:
                    hr[y1:y2, x1:x2] = np.maximum(hr[y1:y2, x1:x2], nv)
        x += w + 1
    return hr


def largeur(chaine):
    return sum(len(POLICE[c][0]) + 1 for c in chaine) - 1


# ---------- Courbes ----------
def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def prog(t, t0, t1):
    return clamp((t - t0) / (t1 - t0))


def ease_out(p):
    return 1 - (1 - p) ** 3


def ease_in_out(p):
    return 3 * p * p - 2 * p * p * p


def ease_out_back(p, s=1.2):
    p -= 1
    return p * p * ((s + 1) * p + s) + 1


# ---------- Scénario ----------
NIV_G = 0.62   # petite montagne (un peu plus douce)
NIV_D = 0.85   # grande montagne
CHAINE = "ountAIn"
NIV_TXT = [0.55, 0.55, 0.55, 0.55, 1.0, 1.0, 0.55]  # « AI » ressort
TXT_Y = 3.0
LOGO_PETIT = 0.62
VITESSE = 11.0  # LEDs par seconde pendant le défilement

# Timeline (s)
T_HORIZON = (0.3, 1.0)
T_G = (0.8, 2.2)
T_D = (1.5, 3.0)
T_REFLET = (3.2, 4.2)
T_ETOILE = (4.0, 4.9)
T_TENUE = 5.6
T_REDUC = (5.6, 6.5)
random.seed(7)
ORDRE = {}  # ordre d'apparition aléatoire pour la fin (dissolution)
for y in range(N):
    for x in range(N):
        ORDRE[(x, y)] = random.random()


LOGO_X = 1.0  # colonne du logo pixel au début du défilement
TX_P, TY_P, SC_P = 0.67, -1.0, 0.82  # grand logo réduit, calé sur le logo pixel
DEBUT_TXT = LOGO_X + len(LOGO_PIX[0]) + 1.0
DISTANCE = DEBUT_TXT + largeur(CHAINE) + 1.0
T_DEFIL = (6.7, 6.7 + DISTANCE / VITESSE)
T_FIN0 = T_DEFIL[1] + 0.2
T_RETOUR = (T_FIN0, T_FIN0 + 1.1)
T_FIN_TENUE = T_RETOUR[1] + 1.3
T_FONDU = (T_FIN_TENUE, T_FIN_TENUE + 1.2)
DUREE = T_FONDU[1] + 0.4


def image(t):
    hr = np.zeros((N * S, N * S))
    out_extra = np.zeros((N, N))

    if t < T_REDUC[0]:
        # --- Lever des montagnes ---
        pg = ease_out(prog(t, *T_G))
        pd = ease_out(prog(t, *T_D))
        g, d = logo(dy_g=(1 - pg) * 7.0, dy_d=(1 - pd) * 10.5,
                    gauche=NIV_G * clamp(pg * 1.6), droite=NIV_D * clamp(pd * 1.6))
        # dy négatif = descend (le logo est échantillonné plus haut)
        hr = np.maximum(g, d)
        # reflet diagonal qui balaie le logo
        pr = prog(t, *T_REFLET)
        if 0 < pr < 1:
            pos = -4 + pr * 22  # position de la bande sur l'axe x+y/2
            band = np.exp(-((X + Y * 0.55 - pos) ** 2) / 2.2)
            hr = np.where(hr > 0, np.minimum(1.0, hr + band * 0.6 * (hr > 0)), hr)
        # respiration pendant la tenue
        if t > T_ETOILE[1]:
            k = 0.92 + 0.08 * math.cos((t - T_ETOILE[1]) * 2 * math.pi / 1.4)
            hr = hr * k
        # horizon : une ligne qui s'ouvre depuis le centre puis s'éteint quand le logo est levé
        ph = ease_in_out(prog(t, *T_HORIZON))
        fade_h = 1 - prog(t, 2.6, 3.3)
        if ph > 0 and fade_h > 0:
            demi = ph * 6.5
            line = ((np.abs(X - 6.5) < demi) & (np.abs(Y - 11.0) < 0.5)).astype(float)
            line *= np.clip(1 - np.abs(X - 6.5) / 7.0, 0.25, 1)  # plus fort au centre
            hr = np.maximum(hr, line * 0.45 * fade_h)
        f = reduire(hr)
        # étoile au sommet de la grande montagne
        pe = prog(t, *T_ETOILE)
        if 0 < pe < 1:
            k = math.sin(pe * math.pi)
            sx, sy = 7, 1
            out_extra[sy, sx] = max(out_extra[sy, sx], k * 1.0)
            for dx, dy in ((-1, 0), (1, 0), (0, -1)):
                if 0 <= sy + dy < N:
                    out_extra[sy + dy, sx + dx] = max(out_extra[sy + dy, sx + dx], k * 0.35)
            f = np.where(f > 0.05, np.minimum(1, f + k * 0.15), f)
        f = np.maximum(f, out_extra)
    elif t < T_DEFIL[1] + 0.2:
        # --- Réduction, le logo devient la 1re lettre, puis défilement « MountAIn » ---
        pr = ease_in_out(prog(t, *T_REDUC))
        decal = 0.0
        if t >= T_DEFIL[0]:
            u = t - T_DEFIL[0]
            acc = 0.5  # démarrage doux (accélération sur 0,5 s)
            decal = VITESSE * (u * u / (2 * acc) if u < acc else u - acc / 2)
            decal = float(math.floor(decal))  # défilement LED par LED : texte net
        mix = ease_in_out(prog(t, T_REDUC[0] + 0.55, T_REDUC[1]))  # vectoriel -> pixel
        hr = np.zeros((N * S, N * S))
        if mix < 1:
            g, d = logo(tx=TX_P * pr, ty=TY_P * pr, sc=1 + (SC_P - 1) * pr, gauche=NIV_G, droite=NIV_D)
            hr = np.maximum(g, d) * math.sqrt(1 - mix)
        if mix > 0:
            hr = np.maximum(hr, logo_pixel(LOGO_X - decal, TXT_Y, math.sqrt(mix)))
        a_txt = ease_in_out(prog(t, T_REDUC[0] + 0.5, T_DEFIL[0] + 0.2))
        if a_txt > 0:
            glisse = (1 - a_txt) * 3.0
            hr = np.maximum(hr, texte(CHAINE, DEBUT_TXT + glisse - decal, TXT_Y,
                                      [n * a_txt for n in NIV_TXT]))
        f = reduire(hr)
    else:
        # --- Retour du logo en scintillement, tenue, fondu final ---
        pr = prog(t, *T_RETOUR)
        g, d = logo(gauche=NIV_G, droite=NIV_D)
        f = reduire(np.maximum(g, d))
        if pr < 1:
            seuil = pr * 1.25
            m = np.zeros((N, N))
            for (x, y), o in ORDRE.items():
                k = clamp((seuil - o) / 0.25)
                # petit flash à l'apparition
                flash = 1 + 0.6 * math.sin(k * math.pi) if 0 < k < 1 else 1
                m[y, x] = k * flash
            f = np.minimum(1, f * m)
        else:
            k = 0.92 + 0.08 * math.cos((t - T_RETOUR[1]) * 2 * math.pi / 1.4)
            f = f * k
        pf = prog(t, *T_FONDU)
        if pf > 0:
            f = f * (1 - ease_in_out(pf))
    f = np.where(ROND, f, 0)
    return np.clip(np.round(f * 255), 0, 255).astype(int)


def images():
    n = int(round(DUREE * FPS))
    frames = [image(i / FPS) for i in range(n)]
    # fusionne les images identiques consécutives
    out = []
    for fr in frames:
        if out and np.array_equal(out[-1][0], fr):
            out[-1][1] += DT
        else:
            out.append([fr, DT])
    return out


def kotlin(out, chemin):
    lignes = []
    for fr, ms in out:
        hexa = "".join("%02x" % v for v in fr.flatten())
        lignes.append(f'        "{ms}:{hexa}",')
    src = f'''package fr.niakimbo.verso.generateur

/**
 * Images de l'animation « MountAIn », générées par outils/gen_mountain.py (ne pas modifier à la main).
 * Format : « durée en ms:169 pixels en hexa (00-ff) », ligne par ligne. {len(out)} images, {sum(m for _, m in out) / 1000:.1f} s.
 */
internal object MountainImages {{
    val IMAGES = listOf(
{chr(10).join(lignes)}
    )
}}
'''
    open(chemin, "w").write(src)


def apercu(out, chemin):
    data = [[fr.flatten().tolist(), ms] for fr, ms in out]
    rond = ROND.flatten().astype(int).tolist()
    html = APERCU.replace("__DATA__", json.dumps(data)).replace("__ROND__", json.dumps(rond))
    open(chemin, "w").write(html)


APERCU = r"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MountAIn — aperçu Glyph Matrix</title>
<style>
html,body{margin:0;height:100%;background:#0b0b0b;color:#eee;font-family:ui-monospace,Menlo,monospace}
.w{min-height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:22px;padding:24px;box-sizing:border-box}
.dos{width:min(78vw,380px);aspect-ratio:1;border-radius:50%;background:radial-gradient(circle at 50% 40%,#1c1c1c,#111 70%);
 box-shadow:0 0 0 10px #161616,0 0 0 11px #2a2a2a,0 30px 80px #000;display:flex;align-items:center;justify-content:center}
canvas{width:86%;height:86%}
.b{display:flex;gap:10px;align-items:center;font-size:13px;color:#888}
button{background:#1d1d1d;color:#eee;border:1px solid #333;border-radius:20px;padding:8px 16px;font:inherit;cursor:pointer}
input{accent-color:#d71921;width:180px}
h1{font-size:14px;letter-spacing:.3em;font-weight:400;color:#bbb;margin:0}
</style></head><body><div class="w">
<h1>MOUNTAIN · 13×13</h1>
<div class="dos"><canvas id="c" width="520" height="520"></canvas></div>
<div class="b"><button id="p">⏸</button><input id="s" type="range" min="0" max="1000" value="0"><span id="t">0.0 s</span></div>
</div>
<script>
const D=__DATA__,R=__ROND__,N=13,c=document.getElementById('c'),x=c.getContext('2d');
let tot=0;const st=D.map(d=>{const s=tot;tot+=d[1];return s});
function dessiner(px){x.clearRect(0,0,520,520);const p=40;
for(let i=0;i<169;i++){if(!R[i])continue;const cx=(i%N)*p+p/2,cy=Math.floor(i/N)*p+p/2,v=px[i]/255;
x.beginPath();x.arc(cx,cy,15,0,7);x.fillStyle='#1b1b1b';x.fill();
if(v>0){const g=Math.pow(v,0.8);x.shadowColor=`rgba(255,255,255,${g*0.7})`;x.shadowBlur=18*g;
x.beginPath();x.arc(cx,cy,15,0,7);x.fillStyle=`rgba(255,255,255,${g})`;x.fill();x.shadowBlur=0}}}
let t0=performance.now(),pause=false,off=0;
const s=document.getElementById('s'),tt=document.getElementById('t');
function boucle(now){let t=pause?off:((now-t0)%tot);
let i=st.findIndex((v,k)=>t>=v&&t<v+D[k][1]);if(i<0)i=0;dessiner(D[i][0]);
if(!pause){s.value=Math.round(t/tot*1000)}tt.textContent=(t/1000).toFixed(1)+' s';requestAnimationFrame(boucle)}
requestAnimationFrame(boucle);
document.getElementById('p').onclick=e=>{if(pause){t0=performance.now()-off;pause=false;e.target.textContent='⏸'}
else{off=(performance.now()-t0)%tot;pause=true;e.target.textContent='▶'}};
s.oninput=()=>{pause=true;document.getElementById('p').textContent='▶';off=s.value/1000*tot};
</script></body></html>"""


if __name__ == "__main__":
    out = images()
    print(f"{len(out)} images, {sum(m for _, m in out) / 1000:.1f} s", file=sys.stderr)
    for i, a in enumerate(sys.argv):
        if a == "--kotlin":
            kotlin(out, sys.argv[i + 1])
        if a == "--apercu":
            apercu(out, sys.argv[i + 1])
        if a == "--png":
            # planche de contrôle
            from PIL import Image
            dossier = sys.argv[i + 1]
            temps = [0.9, 1.6, 2.2, 3.0, 3.6, 4.4, 5.2, 6.0, 6.5, 7.2, 8.0, 9.0, 10.0, T_RETOUR[0] + 0.5, T_FIN_TENUE, T_FONDU[0] + 0.6]
            planche = Image.new("L", (len(temps) * 14 * 12, 13 * 12), 30)
            for k, tps in enumerate(temps):
                f = image(tps)
                for y in range(N):
                    for x_ in range(N):
                        v = int(f[y, x_]) if ROND[y, x_] else 0
                        for a_ in range(10):
                            for b_ in range(10):
                                planche.putpixel((k * 14 * 12 + x_ * 12 + a_, y * 12 + b_), v if ROND[y, x_] else 10)
            planche.save(dossier)
