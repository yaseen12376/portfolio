# From the Hero's finished pictures to the page: his hair steadied, what the near glass shows of him, all of it packed.
#   A=<build/3d/character/P/anim>  P=<the pictures: him set front look wave slip>  [J=3]  bash finish_hero.sh
set -e -o pipefail; J=${J:-3}      # (pipefail: a step that stops halfway stops all of this, though its last line goes through tail)
full(){ a=$(ls $1/f_*.png | wc -l); b=$(ls $2/f_*.png | wc -l); [ $a = $b ] || { echo "STOPPED: $2 has $b pictures of $a"; exit 1; }; }
rm -rf "${P:?}"/him_steady "${P:?}"/thru; python steady.py $P/him $A/hero_wear $P/him_steady --jobs $J | tail -1; full $P/him $P/him_steady
python through.py $A/hero.npz $P/him_steady $P/thru --jobs $J | tail -1; cp $P/thru/f_*.png $P/him_steady/
for n in wave slip; do      # cut to where they move: laid back in their place for this, as the strands are known for the whole picture
  [ -d $P/$n/raw ] || mv $P/$n/him $P/$n/raw; rm -rf "${P:?}"/"${n:?}"/wide "${P:?}"/"${n:?}"/st "${P:?}"/"${n:?}"/him
  b=$(python -c "import json; print(','.join(map(str, json.load(open('$A/hero_more.json'))['$n'])))" | tr -d '\r')
  python crop_clip.py wide $P/$n/raw $P/$n/wide $b; python steady.py $P/$n/wide $A/hero_${n}_wear $P/$n/st --jobs $J | tail -1; python crop_clip.py crop $P/$n/st $P/$n/him $b; full $P/$n/raw $P/$n/him; rm -rf "${P:?}"/"${n:?}"/wide
done
python pack_hero.py $P --him $P/him_steady --width 1920
