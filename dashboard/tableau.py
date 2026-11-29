#!/usr/bin/env python3
"""Tableau de bord Vesuvius (PHerc0358) - sans Claude.
Lance par Tableau-Vesuvius.bat -> http://localhost:8765
Tout ce qui est fait ici est note dans equipe/JOURNAL.md (Claude le relit a la reprise)."""
import glob
import html
import os
import re
import subprocess
import urllib.parse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DESK = "/mnt/c/Users/adrie/Desktop/Vesuvius Challenge"
R = DESK + "/relance"
JOURNAL = DESK + "/equipe/JOURNAL.md"
ENV = os.path.expanduser("~/fl/envs/inksdk/bin/python")
PORT = int(os.environ.get("PORT", "8765"))
PAT = "'[r]elance4.sh' '[r]elance5.sh' '[r]elance6.sh' '[s]pirale.sh' '[f]it_spiral' '[f]it.py' '[s]nap_meshes' '[v]c_render' '[i]nk-sdk' '[i]nk_detection' '[a]nalyse_battery'"


def sh(cmd, timeout=30):
    try:
        return subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=timeout).stdout
    except Exception as e:
        return str(e)


def journal(txt):
    os.makedirs(os.path.dirname(JOURNAL), exist_ok=True)
    with open(JOURNAL, "a", encoding="utf-8") as f:
        f.write(f"- {datetime.now():%d/%m %H:%M} {txt}\n")


def tail(p, n=25):
    return sh(f"tail -n {n} {repr(p)} 2>/dev/null")


def en_cours():
    return sh("pgrep -fa '[r]elance[456].sh|[s]pirale.sh|[i]nk-sdk battery|[a]nalyse_battery' | cut -c1-160")


def etat_battery():
    lignes = []
    for d in sorted(glob.glob(R + "/battery/*")):
        log = d + "/battery.log"
        last = sh(f"grep '^\\[' {repr(log)} 2>/dev/null | tail -1").strip()
        ok = "TERMINE" if os.path.exists(d + "/.ok") else ""
        ana = "analyse faite" if os.path.exists(d + "/analyse/classement.tsv") else ""
        m = re.search(r"\[(\d+)/(\d+)\]", last)
        f = 1.0 if ok else ((int(m.group(1)) - 1) / int(m.group(2)) if m else 0.0)
        lignes.append(f"<tr><td>{os.path.basename(d)}</td><td style='width:50%'>{barre(f, 'terminé' if ok else last[:45])}</td><td>{ok} {ana}</td></tr>")
    return "<table>" + "".join(lignes) + "</table>"


def lancer(cmd, nom):
    subprocess.Popen(["bash", "-c", f"nohup {cmd} >> {repr(R + '/' + nom + '.out')} 2>&1 &"])


ACTIONS = {
    "nuit": ("Lancer / reprendre la nuit (HerculeX P1-P4 puis w058, w060)",
             lambda f: None if sh("pgrep -f '[r]elance[45].sh|[s]pirale.sh'").strip() else lancer(f"bash {repr(R + '/relance4.sh')} nuit", "nuit")),
    "agrandir": ("Agrandir la zone cible (bande z4400-5400 + w058-w060, ~4-5 h)",
                 lambda f: None if sh("pgrep -f '[r]elance[45].sh|[s]pirale.sh'").strip() else lancer(f"bash {repr(R + '/relance5.sh')} agrandir", "agrandir")),
    "profondeurs": ("Profondeurs etendues autour de A (w059 et z4400_w060 a -7/-6/+6/+7, ~1 h)",
                    lambda f: None if sh("pgrep -f '[r]elance[456].sh|[s]pirale.sh'").strip() else lancer(f"bash {repr(R + '/relance6.sh')} profondeurs", "profondeurs")),
    "agrandir_bas": ("Agrandir VERS LE BAS (bande z5600-6600 : verifier les lignes sous A, ~4-5 h)",
                     lambda f: None if sh("pgrep -f '[r]elance[456].sh|[s]pirale.sh'").strip() else lancer(f"env AZ0=5600 AZ1=6600 bash {repr(R + '/relance6.sh')} agrandir", "agrandir_bas")),
    "pause": ("Pause (pour jouer)", lambda f: sh(f"for p in {PAT}; do pkill -STOP -f \"$p\"; done; true")),
    "reprise": ("Reprise apres pause", lambda f: sh(f"for p in {PAT}; do pkill -CONT -f \"$p\"; done; true")),
    "stop": ("Arreter tout (le morceau en cours sera refait)",
             lambda f: sh(f"for p in {PAT}; do pkill -CONT -f \"$p\"; pkill -f \"$p\"; done; true")),
}


def analyser(nom):
    lancer(f"{ENV} {repr(R + '/analyse_battery.py')} {repr(R + '/battery/' + nom)}", "analyse_" + nom)


def page(msg=""):
    imgs = sorted(glob.glob(R + "/battery/*/analyse/top_*.png") + glob.glob(R + "/test/*.png"),
                  key=os.path.getmtime, reverse=True)[:24]
    bat = [os.path.basename(d) for d in sorted(glob.glob(R + "/battery/*"))]
    e = html.escape
    boutons = "".join(f'<form method=post action="/a/{k}"><button>{e(v[0])}</button></form>' for k, v in ACTIONS.items())
    ana = "".join(f'<form method=post action="/analyse/{b}"><button>Analyser {b}</button></form>' for b in bat)
    galerie = "".join(f'<figure><a href="/img?p={urllib.parse.quote(p)}" target=_blank><img src="/img?p={urllib.parse.quote(p)}"></a>'
                      f'<figcaption>{e(p.replace(R + "/", ""))}</figcaption></figure>' for p in imgs)
    return f"""<!doctype html><html lang=fr><meta charset=utf-8><meta http-equiv=refresh content=60>
<title>Vesuvius PHerc0358</title><style>
body{{font:15px system-ui;margin:20px;background:#111;color:#ddd}} h1{{font-size:20px}} h2{{font-size:16px;margin-top:24px}}
pre{{background:#1b1b1b;padding:10px;overflow:auto;font-size:12px;max-height:340px}} form{{display:inline-block;margin:4px}}
button{{padding:8px 12px;background:#2d4f7c;color:#fff;border:0;border-radius:6px;cursor:pointer}}
textarea{{width:100%;height:70px;background:#1b1b1b;color:#ddd}} .msg{{background:#24452b;padding:8px}}
table{{width:100%;border-collapse:collapse}} td{{padding:3px 6px;vertical-align:middle}}
.bar{{position:relative;background:#2a2a2a;border-radius:6px;height:22px;overflow:hidden;margin:4px 0}}
.bar div{{background:#3c7d4a;height:100%}} .bar span{{position:absolute;left:8px;top:2px;font-size:12px}}
.ok{{background:#24452b;padding:8px}} .ko{{background:#5a2a2a;padding:8px}}
figure{{display:inline-block;width:31%;margin:4px;vertical-align:top}} img{{width:100%}} figcaption{{font-size:11px;color:#999}}
</style><h1>Vesuvius - PHerc0358 - tableau de bord</h1>
{'<p class=msg>' + e(msg) + '</p>' if msg else ''}
<h2>Commandes</h2>{boutons}
<h2>Analyses (apres une battery terminee)</h2>{ana}
<h2>Progression de l'agrandissement (bande z{ZAG})</h2>{bloc_agrandir()}
<h2>Processus actifs (technique)</h2><pre>{e(en_cours()) or 'rien'}</pre>
<h2>Batteries</h2>{etat_battery()}
<h2>Journal du calcul (relance-log.txt)</h2><pre>{e(tail(R + '/relance-log.txt'))}</pre>
<h2>Bande en cours de fit (spirale)</h2><pre>{e(sh("tail -n 8 " + repr(DESK) + "/chasse/PHerc0358/spirale_z4400/spirale-log.txt 2>/dev/null"))}</pre>
<h2>GPU</h2><pre>{e(sh('nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv 2>/dev/null'))}</pre>
<h2>Note pour le journal (Claude la lira a la reprise)</h2>
<form method=post action=/note style="width:100%"><textarea name=t placeholder="ce que tu as vu, fait, pense..."></textarea><br><button>Ajouter au journal</button></form>
<h2>Dernieres images</h2>{galerie}
<h2>Journal (equipe/JOURNAL.md)</h2><pre>{e(tail(JOURNAL, 30))}</pre></html>"""


# ---------- suivi de l'agrandissement (barre de progression) ----------
ZAG = "5600" if os.path.isdir(DESK + "/chasse/PHerc0358/spirale_z5600") else "4400"
AG = DESK + "/chasse/PHerc0358/spirale_z" + ZAG
ETAPES = [  # (cle, nom affiche, explication, poids, duree typique en min)
    ("donnees", "Données", "téléchargement des pistes, normales, prédiction de surface", 6, 15),
    ("fit", "Ajustement de la spirale", "le programme trouve la forme de la spirale sur z 4400-5400 (pas de % interne, ~1h30)", 25, 90),
    ("snap", "Collage", "chaque enroulement est collé sur la feuille de papyrus", 4, 5),
    ("enroulements", "12 enroulements", "aplatissement + rendu 31 couches + 3 modèles d'encre, ~10 min chacun", 30, 120),
    ("planche", "Planche", "image récapitulative de la bande", 1, 1),
    ("cibles", "w058, w059, w060", "les 3 enroulements autour de la zone cible", 10, 30),
    ("battery", "5 modèles x 5 profondeurs", "recherche d'encre sur w059, w058, w060 de la bande (25 calculs chacun)", 22, 100),
    ("ct", "Export CT", "images du scan pour le crack test", 2, 2),
]


def _lire(p):
    try:
        return open(p, encoding="utf-8", errors="replace").read().splitlines()
    except OSError:
        return []


def etat_agrandir():
    global ZAG, AG
    ZAG = "5600" if os.path.isdir(DESK + "/chasse/PHerc0358/spirale_z5600") else "4400"
    AG = DESK + "/chasse/PHerc0358/spirale_z" + ZAG
    L = _lire(AG + "/spirale-log.txt")
    if not L:
        return None
    fait = set()
    debuts = {}
    for l in L:
        m = re.search(r"== (\w+) : (OK|deja fait)", l)
        if m:
            fait.add(m.group(1))
        m = re.search(r"\[(\d\d:\d\d):\d\d\] == (\w+) : debut", l)
        if m:
            debuts[m.group(2)] = m.group(1)
    frac = {k: (1.0 if k in fait else 0.0) for k, *_ in ETAPES}
    enr = [m for m in (re.search(r"-- enroulement (w\d+) \((\d+)/(\d+)\)", l) for l in L) if m]
    if enr and "enroulements" not in fait:
        frac["enroulements"] = (int(enr[-1].group(2)) - 1) / max(int(enr[-1].group(3)), 1)
    C = _lire(AG + "/cibles-log.txt")
    nc = sum("-- cible" in l for l in C)
    if any("cibles OK" in l for l in C):
        frac["cibles"] = 1.0
    elif nc:
        frac["cibles"] = (nc - 1) / 3
    RL = _lire(R + "/relance-log.txt")
    bt = 0.0
    for w in ("w059", "w058", "w060"):
        d = f"{R}/battery/z{ZAG}_{w}"
        if os.path.exists(d + "/.ok"):
            bt += 1
        else:
            m = [x for x in (re.search(r"\[(\d+)/(\d+)\]", l) for l in _lire(d + "/battery.log")) if x]
            if m:
                bt += (int(m[-1].group(1)) - 1) / int(m[-1].group(2))
    frac["battery"] = bt / 3
    frac["ct"] = min(1.0, sum((f"z{ZAG}_" in l and "CT exporte" in l) for l in RL) / 3)
    if any(f"agrandir termine : battery/z{ZAG}_" in l for l in RL):
        frac = {k: 1.0 for k in frac}
    pct = sum(frac[k] * w for k, _, _, w, _ in ETAPES) / sum(e[3] for e in ETAPES)
    cur = next((e for e in ETAPES if frac[e[0]] < 1.0), None)
    reste = int(sum((1 - frac[k]) * d for k, _, _, _, d in ETAPES))
    return pct, frac, cur, debuts, reste


def barre(f, texte=""):
    return f'<div class=bar><div style="width:{100 * f:.0f}%"></div><span>{html.escape(texte)}</span></div>'


def bloc_agrandir():
    e = etat_agrandir()
    if not e:
        return "<p>Agrandissement pas encore lancé.</p>"
    pct, frac, cur, debuts, reste = e
    actif = bool(sh("pgrep -f '[r]elance5.sh|[s]pirale.sh'").strip())
    if pct >= 0.999:
        tete = "<p class=ok>Agrandissement TERMINÉ — cliquer sur « Analyser z4400_w059 » (puis w058, w060).</p>"
    elif not actif:
        tete = "<p class=ko>Rien ne tourne : arrêté ou en échec. Relancer avec le bouton « Agrandir » (les étapes faites sont sautées).</p>"
    else:
        tete = (f"<p>Étape en cours : <b>{html.escape(cur[1])}</b> — {html.escape(cur[2])}."
                f" Fin estimée dans ~{reste // 60} h {reste % 60:02d}.</p>")
    lignes = []
    for k, nom, expl, w, d in ETAPES:
        f = frac[k]
        sym = "✅" if f >= 1 else ("⏳" if cur and k == cur[0] and actif else "·")
        dep = f" (début {debuts[k]})" if k in debuts and f < 1 else ""
        lignes.append(f"<tr><td>{sym}</td><td>{html.escape(nom)}{dep}</td><td style='width:45%'>{barre(f, f'{100 * f:.0f} %')}</td></tr>")
    return tete + barre(pct, f"Agrandir la zone cible : {100 * pct:.0f} %") + "<table>" + "".join(lignes) + "</table>"


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def envoyer(self, corps, typ="text/html; charset=utf-8", code=200):
        b = corps if isinstance(corps, bytes) else corps.encode()
        self.send_response(code); self.send_header("Content-Type", typ); self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/img":
            p = urllib.parse.parse_qs(u.query).get("p", [""])[0]
            if p.startswith(R) and p.endswith(".png") and os.path.exists(p):
                return self.envoyer(open(p, "rb").read(), "image/png")
            return self.envoyer("non", code=404)
        self.envoyer(page())

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        form = urllib.parse.parse_qs(self.rfile.read(n).decode())
        msg = ""
        if self.path.startswith("/a/"):
            k = self.path[3:]
            if k in ACTIONS:
                ACTIONS[k][1](form); journal(f"[tableau] {ACTIONS[k][0]}"); msg = "Fait : " + ACTIONS[k][0]
        elif self.path.startswith("/analyse/"):
            b = self.path[9:]
            if re.fullmatch(r"[\w-]+", b):
                analyser(b); journal(f"[tableau] analyse lancee sur {b}"); msg = f"Analyse de {b} lancee (2-5 min), les images apparaitront en bas."
        elif self.path == "/note":
            t = form.get("t", [""])[0].strip()
            if t:
                journal("[note] " + t.replace("\n", " / ")); msg = "Note ajoutee au journal."
        self.envoyer(page(msg))


if __name__ == "__main__":
    print(f"Tableau de bord : http://localhost:{PORT}  (Ctrl+C pour fermer)")
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
