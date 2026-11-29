#!/usr/bin/env bash
# Relance de la recherche d'encre sur PHerc0358 avec les outils de la communaute (novembre 2026).
#   wsl bash "/mnt/c/Users/adrie/Desktop/Vesuvius Challenge/relance/relance.sh" outils     # ink-sdk + modeles + ink-viewer
#   wsl bash ".../relance.sh" herculex   # telecharge la feuille HerculeX de PHerc0358 (3,2 Go)
#   wsl bash ".../relance.sh" tout       # les deux
# Log : relance/relance-log.txt (sur le Bureau)
set -u
DESK="/mnt/c/Users/adrie/Desktop/Vesuvius Challenge"
R="$DESK/relance"; mkdir -p "$R"
LOG="$R/relance-log.txt"
FL=$HOME/fl; T=$FL/outils; mkdir -p "$T"
ENV=$FL/envs/inksdk
log() { echo "[$(date '+%d/%m %H:%M')] $*" | tee -a "$LOG"; }
source "$HOME/.local/bin/env" 2>/dev/null
export UV_HTTP_TIMEOUT=600

clone() {  # clone URL DIR
  if [ -d "$2/.git" ]; then git -C "$2" pull -q --ff-only || true; else git clone -q --depth 1 "$1" "$2"; fi
}

e_outils() {
  log "== outils : ink-sdk, ink-or-hallucination, ink-viewer"
  clone https://github.com/LimeGS/ink-sdk.git "$T/ink-sdk" || { log "clone ink-sdk rate"; return 1; }
  clone https://github.com/pscamillo/ink-or-hallucination.git "$T/ink-or-hallucination" || log "clone ink-or-hallucination rate (non bloquant)"
  clone https://github.com/LimeGS/ink-viewer.git "$T/ink-viewer" || log "clone ink-viewer rate (non bloquant)"
  [ -x "$ENV/bin/python" ] || uv venv -q --python 3.11 "$ENV" || return 1
  log "   torch CUDA 12.8"
  uv pip install -q --python "$ENV/bin/python" torch --index-url https://download.pytorch.org/whl/cu128 || return 1
  log "   ink-sdk [all]"
  (cd "$T/ink-sdk" && uv pip install -q --python "$ENV/bin/python" -e '.[all]') || return 1
  uv pip install -q --python "$ENV/bin/python" huggingface_hub tifffile zarr numpy pillow || return 1
  [ -d "$T/ink-viewer" ] && (cd "$T/ink-viewer" && uv pip install -q --python "$ENV/bin/python" -e ".[crop]") || log "   ink-viewer : install ratee (non bloquant)"
  "$ENV/bin/python" -c "import torch;print('cuda',torch.cuda.is_available(),torch.cuda.get_device_name(0))" 2>&1 | tee -a "$LOG"
  log "   poids de tous les modeles (ink-sdk fetch)"
  (cd "$T/ink-sdk" && VILLA=$HOME/villa "$ENV/bin/ink-sdk" fetch) >> "$LOG" 2>&1 || log "   fetch : erreurs (voir log)"
  (cd "$T/ink-sdk" && "$ENV/bin/ink-sdk" models) > "$R/modeles.txt" 2>&1
  (cd "$T/ink-sdk" && "$ENV/bin/ink-sdk" models --json) > "$R/modeles.json" 2>&1
  (cd "$T/ink-sdk" && VILLA=$HOME/villa "$ENV/bin/ink-sdk" doctor) > "$R/doctor.txt" 2>&1
  for c in infer render battery; do (cd "$T/ink-sdk" && "$ENV/bin/ink-sdk" $c --help) > "$R/aide-$c.txt" 2>&1; done
  cp "$T/ink-sdk/README.md" "$R/ink-sdk-README.md" 2>/dev/null
  log "== outils OK (liste : relance/modeles.txt)"
}

e_herculex() {
  log "== herculex : telechargement de la feuille PHerc0358 (broekzak/herculex_sheets, ~3,2 Go)"
  local D=$R/herculex
  mkdir -p "$D"
  "$ENV/bin/python" - "$D" <<'PY' >> "$LOG" 2>&1 || return 1
import sys
from huggingface_hub import snapshot_download
p = snapshot_download("broekzak/herculex_sheets", repo_type="dataset",
                      allow_patterns=["PHerc0358/*", "README.txt"], local_dir=sys.argv[1], max_workers=4)
print("ok", p)
PY
  ls -laR "$D" | head -40 >> "$LOG"
  log "== herculex OK -> relance/herculex/PHerc0358/"
}

BANDE_DIR="$DESK/chasse/PHerc0358/spirale_z5200"
villa_py() { (cd "$HOME/villa/vesuvius" && uv run -q --extra models python -c 'import sys;print(sys.executable)' 2>/dev/null) | tail -1; }

# relance.sh battery w059 [w060 ...]   (variables : CENTRES, PROFILS="p1 p2", BANDE_DIR)
e_battery() {
  local VP; VP=$(villa_py); [ -x "$VP" ] || { log "python de villa introuvable"; return 1; }
  "$VP" -c "import vc_reader" 2>/dev/null || log "   attention : vc_reader absent du python de villa ($VP)"
  cp "$T/ink-or-hallucination/README.md" "$R/ink-or-hallucination-README.md" 2>/dev/null
  while pgrep -f "spirale.sh.*cibles" >/dev/null; do log "   attente : la chasse des cibles utilise encore le GPU"; sleep 300; done
  local pargs=(); for p in ${PROFILS:-}; do pargs+=(-p "$p"); done
  for w in "$@"; do
    local SV=$BANDE_DIR/rendus/$w.zarr O=$R/battery/${TAG:-}$w
    [ -f "$BANDE_DIR/rendus/$w.zarr/.done" ] || { log "   $w : pas de rendu dans $BANDE_DIR/rendus (lancer cibles)"; continue; }
    [ -f "$O/.ok" ] && { log "   $w : battery deja faite"; continue; }
    mkdir -p "$O"
    local A=(--surface-volume "$SV" --voxel-um 9.362 --centres="${CENTRES:--4,-2,0,2,4}" --steps 1
             --ensemble reverse --villa "$HOME/villa" --python "$VP" --out "$O" "${pargs[@]}")
    "$ENV/bin/ink-sdk" battery "${A[@]}" --dry-run > "$O/plan.txt" 2>&1
    log "   $w : battery ($(grep -c . "$O/plan.txt") lignes de plan, voir battery/$w/plan.txt)"
    "$ENV/bin/ink-sdk" battery "${A[@]}" > "$O/battery.log" 2>&1 || { log "   $w : battery ratee (battery/$w/battery.log)"; continue; }
    [ -f "$T/ink-or-hallucination/from_battery.py" ] && "$ENV/bin/python" "$T/ink-or-hallucination/from_battery.py" "$O" > "$O/ink-or-hallucination.txt" 2>&1
    touch "$O/.ok"; log "   $w : battery OK -> relance/battery/$w/"
  done
}

# relance.sh ct w059 [...] : couches CT du rendu en PNG pleine resolution (pour le crack test), dans relance/ct/
e_ct() {
  mkdir -p "$R/ct"
  for w in "$@"; do
    "$ENV/bin/python" - "$BANDE_DIR/rendus/$w.zarr" "$R/ct/${TAG:-}$w" <<'PY2' >> "$LOG" 2>&1 && log "   ${TAG:-}$w : CT exporte"
import sys, zarr, numpy as np
from PIL import Image
a = zarr.open(sys.argv[1], mode="r")["0"]
for c in (-4, -2, 0, 2, 4):
    k = a.shape[0] // 2 + c
    Image.fromarray(np.asarray(a[k])).save(f"{sys.argv[2]}_c{c:+d}.png")
m = a.shape[0] // 2
Image.fromarray(np.asarray(a[m-2:m+3]).mean(0).astype(np.uint8)).save(f"{sys.argv[2]}_moy.png")
PY2
  done
}

RENDER=$(ls "$DESK"/VC3D/*/bin/vc_render_tifxyz.exe 2>/dev/null | head -1)
VOLURL=https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0358/volumes/20250821151737-9.362um-1.2m-113keV-masked.zarr/
RAPIDES="ink_9um@reader-v3 ink_9um@jeff-0846a-sub8 ink_9um@rectina-m4 ink_9um@argus-v3 ink_9um@trace-v3b-step5000"

e_rendu_hx() {  # rend les morceaux HerculeX decoupes autour de la zone cible (41 couches)
  mkdir -p "$R/herculex/rendus"
  for d in "$R"/herculex/crops/P*; do
    local n=hx_$(basename "$d") Z="$R/herculex/rendus/hx_$(basename "$d").zarr"
    [ -f "$Z/.done" ] && continue
    log "   $n : rendu 41 couches"
    rm -rf "$Z"
    timeout 7200 "$RENDER" -v "$VOLURL" -s "$(wslpath -w "$d")" -n 41 --scale 1 -g 0 \
      --zarr-output "$(wslpath -w "$Z")" --pyramid false >> "$R/rendu_hx.log" 2>&1
    [ -d "$Z" ] && touch "$Z/.done" && log "   $n : rendu OK" || log "   $n : rendu rate (relance/rendu_hx.log)"
  done
}

e_nuit() {
  log "== nuit : rendu HerculeX, puis modeles rapides sur HerculeX et w058/w060"
  e_rendu_hx
  while [ ! -f "$R/battery/w059/.ok" ] && pgrep -f "ink-sdk battery" >/dev/null; do log "   attente de la fin de w059"; sleep 600; done
  pkill -f "relance.sh battery" 2>/dev/null; sleep 2; pkill -f "ink-sdk battery" 2>/dev/null; pkill -f "ink_detection.inference" 2>/dev/null; sleep 10
  log "   ancienne file (w058/w060 avec tous les modeles) arretee"
  export PROFILS="$RAPIDES"
  BANDE_DIR="$R/herculex"
  CENTRES="-6,-4,-2,0,2" e_battery hx_P1 hx_P2 hx_P4 hx_P3
  BANDE_DIR="$DESK/chasse/PHerc0358/spirale_z5200"
  rm -rf "$R/battery/w058" "$R/battery/w060"
  CENTRES="-4,-2,0,2,4" e_battery w058 w060
  BANDE_DIR="$R/herculex"; e_ct hx_P1 hx_P2 hx_P3 hx_P4
  BANDE_DIR="$DESK/chasse/PHerc0358/spirale_z5200"; e_ct w058 w060
  log "== nuit terminee"
}

# agrandir la zone cible : bande z 4400-5400, enroulements w058-w060
e_agrandir() {
  local Z0=${AZ0:-4400} Z1=${AZ1:-5400}
  log "== agrandir : bande z $Z0-$Z1 (fit + 12 enroulements), puis cibles w058,w059,w060, puis modeles rapides"
  bash "$DESK/spirale/spirale.sh" bande $Z0 $Z1 || { log "   bande z$Z0 ratee (voir chasse/PHerc0358/spirale_z$Z0/)"; return 1; }
  bash "$DESK/spirale/spirale.sh" bande $Z0 $Z1 cibles w058,w059,w060 || log "   cibles en echec (voir cibles-log.txt)"
  export PROFILS="$RAPIDES" TAG="z${Z0}_"
  BANDE_DIR="$DESK/chasse/PHerc0358/spirale_z$Z0"
  CENTRES="-4,-2,0,2,4" e_battery w059 w058 w060
  e_ct w059 w058 w060
  log "== agrandir termine : battery/z${Z0}_w059 ... (bouton Analyser du tableau)"
}

# profondeurs etendues autour de la zone cible (l'encre est souvent au-dela de -4/+4)
e_profondeurs() {
  # (bouton "Profondeurs etendues" reutilise) : ensemble des 14 checkpoints scrollprize/ink_9um
  log "== ensemble14 : telechargement des 12 checkpoints scrollprize/ink_9um manquants + profils ink-sdk"
  local PD=$FL/ink-profiles; mkdir -p "$PD"
  "$ENV/bin/python" - "$PD" <<'PY' >> "$LOG" 2>&1 || { log "   ensemble14 : preparation ratee (voir log)"; return 1; }
import sys, os, re, glob, hashlib, pathlib, shutil
import ink_sdk
from huggingface_hub import hf_hub_download
PD = pathlib.Path(sys.argv[1])
MR = pathlib.Path(os.environ.get("INK_SDK_MODELS", str(pathlib.Path.home() / ".cache/ink-sdk/models")))
prof = pathlib.Path(ink_sdk.__file__).parent / "profiles"
tpl = [f for f in glob.glob(str(prof) + "/*.toml") if "seed42/step-075000" in open(f).read()]
print("template", tpl); txt = open(tpl[0]).read()
for s in (42, 43):
    for st in ("010000", "020000", "030000", "040000", "050000", "060000"):
        rel = f"hybrid_3d2d-seed{s}/step-{st}.pth"
        dst = MR / "ink_9um" / rel
        if not dst.exists():
            p = hf_hub_download("scrollprize/ink_9um", rel)
            dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy(p, dst)
        b = dst.read_bytes(); sha = hashlib.sha256(b).hexdigest()
        new = txt.replace("seed42/step-075000", f"seed{s}/step-{st}")
        new = re.sub(r'(?m)^id\s*=.*$', f'id = "ink_9um@scrollprize-seed{s}-step{int(st)}"', new, count=1)
        new = re.sub(r'(?m)^(\s*)sha256\s*=.*$', lambda m: f'{m.group(1)}sha256 = "{sha}"', new, count=1)
        new = re.sub(r'(?m)^(\s*)bytes\s*=.*$', lambda m: f'{m.group(1)}bytes = {len(b)}', new, count=1)
        (PD / f"scrollprize-seed{s}-step{st}.toml").write_text(new)
        print("ok", rel, len(b))
PY
  export INK_SDK_PROFILES=$PD
  (cd "$T/ink-sdk" && "$ENV/bin/ink-sdk" models) > "$R/modeles14.txt" 2>&1
  local P="ink_9um@scrollprize-seed42-step75000 ink_9um@scrollprize-seed43-step75000"
  for s in 42 43; do for st in 10000 20000 30000 40000 50000 60000; do P="$P ink_9um@scrollprize-seed$s-step$st"; done; done
  log "   profils : $(grep -c scrollprize "$R/modeles14.txt") lignes scrollprize dans relance/modeles14.txt"
  PROFILS="$P" TAG="e14_" BANDE_DIR="$DESK/chasse/PHerc0358/spirale_z5200" CENTRES="-4,-2,0" e_battery w059
  rm -rf "$R/battery/e14_w059/_windows"; find "$R/battery/e14_w059" \( -name preview.tif -o -name probability_mean.npy \) -delete 2>/dev/null
  log "== ensemble14 termine : battery/e14_w059"
}

case "${1:-tout}" in
  outils) e_outils ;;
  herculex) e_herculex ;;
  battery) shift; e_battery "$@" ;;
  ct) shift; e_ct "$@" ;;
  nuit) e_nuit ;;
  agrandir) e_agrandir ;;
  profondeurs) e_profondeurs ;;
  rendu_hx) e_rendu_hx ;;
  tout) e_outils && e_herculex ;;
  *) echo "usage: relance.sh outils|herculex|tout|battery wNNN..."; exit 1 ;;
esac
log "== fin : ${1:-tout}"
