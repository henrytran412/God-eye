# same_inputs FOLDER file ...: a work folder belongs to one set of inputs. The first call writes their hashes to FOLDER/INPUTS.sha256, every later
# one is refused if they differ. Finished files are skipped when a run goes on, so without this old and new boxes could get mixed. Sourced.
same_inputs(){
  local d=$1; shift; mkdir -p "$d"; sha256sum "$@" > "$d/inputs.now"; [ -e "$d/INPUTS.sha256" ] || cp "$d/inputs.now" "$d/INPUTS.sha256"
  diff "$d/INPUTS.sha256" "$d/inputs.now" || { echo "refused: $d was made with other code or another set-up. Take a new folder"; exit 1; }; }
