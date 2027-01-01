# same_inputs FOLDER file ...: a work folder belongs to one set of inputs. The first call writes their hashes to FOLDER/INPUTS.sha256, every later
# one is refused if they differ. Finished files are skipped when a run goes on, so without this old and new boxes could get mixed. Sorted, because host and container list files in another order. Sourced.
same_inputs(){
  local d=$1; shift; mkdir -p "$d"; sha256sum "$@" | LC_ALL=C sort -k 2 > "$d/inputs.now"; [ -e "$d/INPUTS.sha256" ] || cp "$d/inputs.now" "$d/INPUTS.sha256"
  diff "$d/INPUTS.sha256" "$d/inputs.now" || { echo "refused: $d was made with other code or another set-up. Take a new folder"; exit 1; }; }

# unchanged FOLDER: a folder of convert.py is still, file by file, what convert.py wrote
unchanged(){
  (cd "$1" && [ "$(sha256sum < files.sha256 | cut -c1-64)" = "$(python3 -c "import json; print(json.load(open('site.json'))['files'])")" ] && sha256sum -c --quiet files.sha256) || { echo "refused: $1 is not as convert.py wrote it"; exit 1; }; }
