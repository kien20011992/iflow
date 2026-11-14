#!/usr/bin/env bash
# tests/cad.sh — the free checks for the cad plugin (/cad:project, /cad:draw):
# no API call, a few seconds.
#   1. the two skills' files and the plugin's manifest entry keep the
#      contracts the eval fixtures and the maintainers' notes in CLAUDE.md
#      rely on;
#   2. every cross-file pointer resolves (check-pointers.sh);
#   3. the DXF checker still names each planted defect (needs uv or ezdxf);
#   4. the number-table checker passes the three sample tables and names
#      each planted defect;
#   5. the table-against-drawing checker passes a sound drawing and names
#      each planted defect (needs uv or ezdxf);
#   6. the drawing library matches hand-worked numbers, and a floor it builds
#      through CADCraft passes both DXF checkers (skipped without cadcraft-cli);
#   7. the input door accepts the sample brief, turns away each planted defect,
#      judges input DXF files, and turns away images and PDFs (needs uv or ezdxf).
#   8. the law checker reads its rules table and names each planted defect;
#   9. the machine part of the common rubric (tests/cad/loop/diem_may.py)
#      scores a sound drawing and docks each planted defect from its own item.
#  10. each sheet step's own test, tests/cad/<step>_test.py, found by name:
#      a new step adds its test file, not a line here.
#  11. the data by building type: the lookup order, model picks only where
#      the rules allow them, every key the steps read, and every "Loại"
#      column of the rules and craft files matching the data's `kind`.
# Prints one line per check. Exit 0 = nothing failed.
set -u
root="$(cd "$(dirname "$0")/.." && pwd)"
cad="$root/plugins/cad"          # the shared lib/, scripts/, assets/, references/
project="$cad/skills/project"    # /cad:project
draw="$cad/skills/draw"          # /cad:draw
evals="$cad/evals"
pass=0; fail=0; skipped=0
ok()   { printf 'ok    %s\n' "$1"; pass=$((pass + 1)); }
bad()  { printf 'FAIL  %s\n' "$1"; fail=$((fail + 1)); }
skip() { printf 'skip  %s\n' "$1"; skipped=$((skipped + 1)); }
has()   { if grep -qE -- "$2" "$1"; then ok "$3"; else bad "$3"; fi; }
lacks() { if grep -qE -- "$2" "$1"; then bad "$3"; else ok "$3"; fi; }
# statuses_ok FILE LABEL — the product rows of a fixture use only the five status words.
statuses_ok() {
  local odd rows
  rows=$(grep -E '^\| [0-9] \| ' "$1")
  odd=$(printf '%s\n' "$rows" | awk -F'|' 'NF > 3 { gsub(/ /, "", $4); print $4 }' |
    grep -vxE 'missing|done|approved|recheck|skipped')
  if [ -n "$rows" ] && [ -z "$odd" ]; then ok "$2 uses only the five statuses"
  else bad "$2 has no product rows or unknown statuses: $odd"; fi
}

tmp="$(mktemp -d)"; trap '/bin/rm -rf "$tmp"' EXIT
# --- the two skills' own files
for dir in "$project" "$draw"; do
  name=$(basename "$dir")
  awk '/^---$/ { n++; next } n == 1' "$dir/SKILL.md" > "$tmp/frontmatter"
  has   "$tmp/frontmatter" "^name: $name\$" "$name/SKILL.md is named $name"
  has   "$tmp/frontmatter" '^disable-model-invocation: true$' "$name/SKILL.md is user-invoked only"
  lacks "$tmp/frontmatter" '^(context|allowed-tools):' "$name/SKILL.md runs in the main conversation, with no tool pre-grant"
  size=$(wc -c < "$dir/SKILL.md")
  if [ "$size" -le 18000 ]; then ok "$name/SKILL.md is $size bytes, under the 18000 kept after a compaction"
  else bad "$name/SKILL.md is $size bytes, over 18000: its tail is cut after a compaction"; fi
  for label in 'Next action:' 'Drawing tool:'; do
    has "$dir/SKILL.md" "$label" "$name/SKILL.md uses the state label $label"
  done
  # Every path a skill gives from its own folder, ${CLAUDE_SKILL_DIR}/…, lands on a real file.
  for rel in $(grep -oE '\$\{CLAUDE_SKILL_DIR\}/[A-Za-z0-9_./-]+' "$dir/SKILL.md" | sed 's/^\${CLAUDE_SKILL_DIR}\///' | sort -u); do
    if [ -e "$dir/$rel" ]; then ok "$name/SKILL.md: \${CLAUDE_SKILL_DIR}/$rel exists"
    else bad "$name/SKILL.md: \${CLAUDE_SKILL_DIR}/$rel resolves to nothing"; fi
  done
done
# The shared references are read from either skill, so their ${CLAUDE_SKILL_DIR}/… paths
# must land on a real file from a skill's folder too.
for rel in $(grep -ohE '\$\{CLAUDE_SKILL_DIR\}/[A-Za-z0-9_./-]+' "$cad"/references/*.md "$cad"/references/khau/*.md |
             sed 's/^\${CLAUDE_SKILL_DIR}\///' | sort -u); do
  if [ -e "$project/$rel" ]; then ok "references: \${CLAUDE_SKILL_DIR}/$rel exists from a skill's folder"
  else bad "references: \${CLAUDE_SKILL_DIR}/$rel resolves to nothing from a skill's folder"; fi
done
for label in 'Next action:' 'Drawing tool:'; do
  has "$cad/references/ho-so.md" "^$label" "the project template carries $label"
done

rows=$(grep -cE '^\| [1-7] \| ' "$project/SKILL.md")
if [ "$rows" -eq 7 ]; then ok 'project/SKILL.md lists seven products'
else bad "project/SKILL.md lists $rows products, expected seven"; fi
for word in missing done approved recheck skipped; do
  has "$project/SKILL.md" "\`$word\`" "project/SKILL.md names the status $word"
done

# Each skill points at the layers below it that it uses, and each file it points at exists.
for pair in project:scripts/cua_vao.py project:scripts/params_check.py draw:scripts/dxf_check.py \
            draw:scripts/plan_check.py draw:scripts/luat_check.py draw:lib/build_mau.py; do
  name=${pair%%:*}; tool=${pair#*:}
  if grep -q "$tool" "$cad/skills/$name/SKILL.md" && [ -f "$cad/$tool" ]
  then ok "$name/SKILL.md points at $tool, and it exists"
  else bad "$name/SKILL.md and $tool no longer match"; fi
done

# The marketplace offers the plugin from its own folder.
if python3 - "$root/.claude-plugin/marketplace.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
sys.exit(0 if any(p.get("name") == "cad" and p.get("source") == "./plugins/cad" for p in d["plugins"]) else 1)
PY
then ok 'marketplace.json lists the cad plugin at ./plugins/cad'
else bad 'marketplace.json does not list the cad plugin at ./plugins/cad'; fi

# The asking rules: the number table and walk-through come at station 6, after station 5 has
# settled what they rest on; a message has its three-line form and its presentation page.
rules="$cad/references/luat-hoi.md"
row4=$(grep -E '^\| 4\. ' "$rules"); row6=$(grep -E '^\| 6\. ' "$rules")
if printf '%s' "$row6" | grep -q '5 Bảng số' && printf '%s' "$row6" | grep -q '6 Đi thử' &&
   ! printf '%s' "$row4" | grep -q 'Bảng số'
then ok 'luat-hoi.md builds the number table and walk-through at station 6, not station 4'
else bad 'luat-hoi.md: the number table or walk-through is not at station 6 alone'; fi
has "$rules" '^\*\*Thắc mắc nhỏ giữa phiên\*\*' 'luat-hoi.md has the three-line form for a small question mid-session'
has "$rules" '^\*\*Trang trình\.\*\*' 'luat-hoi.md has the presentation page'

if grep -q '§' "$project/SKILL.md" "$draw/SKILL.md" "$cad"/references/*.md; then
  bad 'a cad file points with §N, which check-pointers.sh reads as a numbered heading'
else ok 'no cad file points with §N'; fi

# Every row of the two tables of known CADCraft facts says where the fact came from.
unlabelled=$(awk '
  /^## / { on = ($0 ~ /^## (Bẫy đã biết|Rủi ro khi mở trong AutoCAD)/) }
  on && /^\| / && !/^\| Thứ / && !/^\|---/ && !/\[(tài liệu|bản [0-9.]+|chưa thử)/ { print }
' "$cad/references/cadcraft.md")
if [ -z "$unlabelled" ]; then ok 'every known-fact row in cadcraft.md carries its source label'
else bad "cadcraft.md has rows without a source label: $unlabelled"; fi

# --- the eval cases
fixture="$evals/cad-late-fact/fixture.sh"
has "$fixture" '^Next action:' 'the eval fixture carries Next action:'
has "$fixture" '^Drawing tool:' 'the eval fixture carries Drawing tool:'
statuses_ok "$fixture" 'the eval fixture'
awk "/params.json\" <<'JSON'/{f=1; next} /^JSON\$/{f=0} f" "$fixture" > "$tmp/fixture-params.json"
if out=$(python3 "$cad/scripts/params_check.py" "$tmp/fixture-params.json" 2>&1)
then ok "the eval fixture's number table passes params_check.py"
else printf '%s\n' "$out" | sed 's/^/      /'; bad "the eval fixture's number table fails params_check.py"; fi
for copy in cad-what-if cad-draw-not-ready; do
  if diff <(grep -v 'fixture.sh is' "$fixture") <(grep -v 'fixture.sh is' "$evals/$copy/fixture.sh") > /dev/null
  then ok "cad-late-fact/fixture.sh and $copy/fixture.sh are the same"
  else bad "cad-late-fact/fixture.sh and $copy/fixture.sh have drifted apart"; fi
done
# The ready-to-draw fixture: the same project with products 1–6 approved.
ready="$evals/cad-draw-ready/fixture.sh"
statuses_ok "$ready" 'the ready-to-draw fixture'
open=$(grep -E '^\| [1-6] \| ' "$ready" | awk -F'|' '{ gsub(/ /, "", $4); print $4 }' | grep -vxE 'approved|skipped')
if [ -z "$open" ]; then ok 'the ready-to-draw fixture has products 1–6 approved or skipped'
else bad "the ready-to-draw fixture still has products 1–6 open: $open"; fi
# Past its header, it is the original with rows 2 and 6 approved and nothing else changed.
body() { awk '!seen && /^# / { next } { print } /^set -e$/ { seen = 1 }' "$1"; }
if diff <(body "$fixture") <(body "$ready" | sed -E 's/^(\| [26] \| [^|]*\| )approved \|/\1done |/') > /dev/null
then ok 'the ready-to-draw fixture is the original with products 2 and 6 approved'
else bad 'cad-draw-ready/fixture.sh has drifted from cad-late-fact/fixture.sh beyond products 2 and 6'; fi
awk "/params.json\" <<'JSON'/{f=1; next} /^JSON\$/{f=0} f" "$ready" > "$tmp/ready-params.json"
if out=$(python3 "$cad/scripts/params_check.py" "$tmp/ready-params.json" 2>&1)
then ok "the ready-to-draw fixture's number table passes params_check.py"
else printf '%s\n' "$out" | sed 's/^/      /'; bad "the ready-to-draw fixture's number table fails params_check.py"; fi
# The hotel stopped right after its layout was chosen.
hotel="$evals/cad-hotel-before-table/fixture.sh"
statuses_ok "$hotel" 'the hotel fixture'
for label in 'Next action:' 'Drawing tool:'; do
  has "$hotel" "^$label" "the hotel fixture carries $label"
done
for prompt in "$evals"/cad-*/prompt.md; do
  case_name=$(basename "$(dirname "$prompt")")
  # A case that cannot write passes "no file" graders for the wrong reason.
  has "$prompt" '^allowed_tools: .*Write.*Edit' "$case_name may write and edit"
done

# --- pointers
for dir in "$project" "$draw" "$cad"; do
  if out=$(bash "$root/skills/flow/scripts/check-pointers.sh" "$dir" 2>&1); then ok "${dir#"$root"/}: $out"
  else bad "${dir#"$root"/}: $out"; fi
done

# --- the two DXF-reading checkers against planted defects (need uv or ezdxf)
ezdxf_selftest() {  # $1 = label, $2 = self-test script
  local runner
  if command -v uv > /dev/null 2>&1; then runner=(uv run -q "$2")
  elif python3 -c 'import ezdxf' 2> /dev/null; then runner=(python3 "$2")
  else skip "$1 self-test: needs uv, or a python3 with ezdxf"; return; fi
  out=$("${runner[@]}" 2>&1); local code=$?
  if [ "$code" -eq 77 ]; then
    skip "$1: $(printf '%s\n' "$out" | tail -1)"
  elif [ "$code" -eq 0 ]; then
    ok "$1 self-test: $(printf '%s\n' "$out" | tail -1)"
  else
    printf '%s\n' "$out" | sed 's/^/      /'
    bad "$1 self-test"
  fi
}
ezdxf_selftest 'DXF checker' "$root/tests/cad/dxf_check_selftest.py"
ezdxf_selftest 'table-against-drawing checker' "$root/tests/cad/plan_check_selftest.py"
ezdxf_selftest 'drawing library built through CADCraft' "$root/tests/cad/lib_build_test.py"
for t in "$root"/tests/cad/*_test.py; do
  case $t in */lib_build_test.py) ;; *) ezdxf_selftest "step $(basename "$t" _test.py)" "$t" ;; esac
done
ezdxf_selftest 'input door (brief form, DXF, images)' "$root/tests/cad/cua_vao_selftest.py"
ezdxf_selftest 'law checker' "$root/tests/cad/luat_check_selftest.py"
ezdxf_selftest 'machine part of the common rubric' "$root/tests/cad/diem_may_selftest.py"

# --- the rules table: every row carries what a law check needs to cite it
if out=$(python3 - "$cad/assets/luat/vn.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
need = ("id", "what", "check", "value", "unit", "applies", "doc", "clause", "effective_from", "read_on", "certainty", "source")
bad = [f"{r.get('id')}: thiếu {k}" for r in d["rules"] for k in need if k not in r]
bad += [f"{r['id']}: mức chắc {r['certainty']}" for r in d["rules"]
        if r.get("certainty") not in ("goc", "thuat_lai", "cach_hieu", "dia_phuong")]
ids = [r["id"] for r in d["rules"]]
bad += [f"id trùng: {i}" for i in set(ids) if ids.count(i) > 1]
print("\n".join(bad) or f"{len(ids)} dòng")
sys.exit(1 if bad else 0)
PY
); then ok "rules table: $out, each with its source, clause, dates and certainty"
else printf '%s\n' "$out" | sed 's/^/      /'; bad 'rules table rows are incomplete'; fi

# --- the drawing library's functions, without CADCraft
if out=$(python3 "$root/tests/cad/lib_selftest.py" 2>&1); then
  ok "drawing library self-test: $(printf '%s\n' "$out" | tail -1)"
else
  printf '%s\n' "$out" | sed 's/^/      /'
  bad 'drawing library self-test'
fi

# --- the number-table checker against the samples and planted defects
if out=$(python3 "$root/tests/cad/params_check_selftest.py" 2>&1); then
  ok "number-table checker self-test: $(printf '%s\n' "$out" | tail -1)"
else
  printf '%s\n' "$out" | sed 's/^/      /'
  bad 'number-table checker self-test'
fi

# --- the data by building type against the rules and the steps
if out=$(python3 "$root/tests/cad/du_lieu_selftest.py" 2>&1); then
  ok "data by building type self-test: $(printf '%s\n' "$out" | tail -1)"
else
  printf '%s\n' "$out" | sed 's/^/      /'
  bad 'data by building type self-test'
fi

printf '%d passed, %d failed, %d skipped\n' "$pass" "$fail" "$skipped"
[ "$fail" -eq 0 ]
