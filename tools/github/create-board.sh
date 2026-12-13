#!/usr/bin/env bash
# Copyright 2026 The weightstamp Authors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# create-board.sh - create the GitHub Projects board "weightstamp", or bring
# it up to date.
#
# NOT YET RUN AGAINST GITHUB. This script was written in a session whose
# token lacks the `project` scope. Its `gh project` sub-commands and flags
# were checked against `gh project <sub-command> --help` of gh 2.89.0, the
# JSON it reads was checked against the source of that release, and its
# logic was exercised against a stand-in for `gh`. Its first real run is the
# owner's: start with `--dry-run`, which changes nothing.
#
# Run by the project owner, never in CI: once to create the board, then
# again at each milestone report to bring it up to date (docs/plan.md,
# section 9).
#
#     gh auth refresh -s project      # once: add the scope the board needs
#     tools/github/create-board.sh --dry-run
#     tools/github/create-board.sh
#
# What it does, in order. Running it again repeats nothing already done.
#
# 1. Finds the open project titled "weightstamp" that the owner's account
#    owns, or creates it.
# 2. Makes sure the single-select fields exist: Priority (P0, P1, P2) and
#    Workstream (Build, Assurance, Upstream, Outreach). Status is built in.
#    An existing field that lacks an option stops the script: gh cannot add
#    an option to a field, so that is done in the board's settings.
# 3. Adds every issue of the repository, open or closed, that is not on the
#    board yet.
# 4. Sets, for each issue:
#    * Priority from its label `priority: P0`, `priority: P1` or
#      `priority: P2`;
#    * Workstream from its label `workstream: build`, `workstream:
#      assurance`, `workstream: upstream` or `workstream: outreach`;
#    * Status from its state: Done if the issue is closed; Todo if it is
#      open and its Status is empty or Done. An open issue with any other
#      Status, such as In Progress, keeps it.
#    Capital and small letters in a label are not told apart. An issue
#    without one of the labels, or with two of a kind, is reported and that
#    field is left as it is. Labels are the source: a value set by hand on
#    the board is overwritten when the label says otherwise.
#
# It stops with a message and a non-zero status at the first thing that
# goes wrong. It deletes nothing and removes no item from the board.
#
# Needs: bash 3.2 or later, awk, and gh 2.89.0 or later, signed in with the
# `project` scope.
#
# Environment, all optional:
#   BOARD_OWNER  login that owns the board   (default: andreasch86)
#   BOARD_REPO   repository, OWNER/NAME      (default: andreasch86/weightstamp)
#   BOARD_TITLE  title of the board          (default: weightstamp)
#   BOARD_LIMIT  most issues, items or projects to read (default: 500)

set -euo pipefail

readonly OWNER="${BOARD_OWNER:-andreasch86}"
readonly REPO="${BOARD_REPO:-andreasch86/weightstamp}"
readonly TITLE="${BOARD_TITLE:-weightstamp}"
readonly LIMIT="${BOARD_LIMIT:-500}"

readonly PRIORITY_OPTIONS="P0,P1,P2"
readonly WORKSTREAM_OPTIONS="Build,Assurance,Upstream,Outreach"
readonly SINGLE_SELECT="ProjectV2SingleSelectField"
readonly TAB=$'\t'

DRY_RUN=0
PROJECT_NUMBER=""
PROJECT_ID=""
PROJECT_URL=""
FIELDS=""
ITEMS=""
ADDED=0
CHANGED=0
UNCHANGED=0
WARNINGS=0

die() {
  printf 'create-board: error: %s\n' "$*" >&2
  exit 1
}

note() {
  printf 'create-board: %s\n' "$*"
}

warn() {
  WARNINGS=$((WARNINGS + 1))
  printf 'create-board: warning: %s\n' "$*" >&2
}

usage() {
  cat <<'USAGE'
Usage: tools/github/create-board.sh [--dry-run]

Creates the GitHub Projects board "weightstamp" or brings it up to date:
the fields Priority and Workstream, every issue of the repository, and each
issue's Priority, Workstream and Status.

  --dry-run   read only: print what would be created, added or set
  -h, --help  show this text

The header of this file says what the script does and what it needs.
USAGE
}

# Prints the number of non-empty lines in the text given as $1.
count_lines() {
  printf '%s\n' "$1" | awk 'NF { n++ } END { print n + 0 }'
}

# FIELDS holds one line per field, "F <name> <id> <type>", and one line per
# option of a single-select field, "O <field name> <option name> <id>",
# separated by tabs.
#
# The awk programs below read their input to the end instead of leaving at
# the first match: with `pipefail`, leaving early could end the writer with
# a broken pipe and stop the script without a message.

# Prints column $2 (3: id, 4: type) of the field named $1, or nothing.
field_column() {
  printf '%s\n' "${FIELDS}" | awk -F "${TAB}" -v name="$1" -v column="$2" \
    '$1 == "F" && $2 == name && !found { print $column; found = 1 }'
}

# Prints the id of option $2 of the field named $1, or nothing.
option_id() {
  printf '%s\n' "${FIELDS}" | awk -F "${TAB}" -v field="$1" -v option="$2" \
    '$1 == "O" && $2 == field && $3 == option && !found {
       print $4; found = 1 }'
}

# ITEMS holds one line per item of the board, "I <issue URL> <item id>
# <status> <priority> <workstream>", separated by tabs, with "-" for a value
# that is not set.

# Prints column $2 (3: item id, 4: status, 5: priority, 6: workstream) of
# the item for the issue whose URL is $1, or "-" if there is none.
item_column() {
  local value
  value="$(printf '%s\n' "${ITEMS}" | awk -F "${TAB}" -v url="$1" \
    -v column="$2" \
    '$1 == "I" && $2 == url && !found { print $column; found = 1 }')"
  printf '%s\n' "${value:--}"
}

read_fields() {
  FIELDS="$(gh project field-list "${PROJECT_NUMBER}" --owner "${OWNER}" \
    --limit 100 --format json --jq '
      .fields[]
      | (["F", .name, .id, .type] | @tsv),
        (. as $field
         | (.options // [])[]
         | ["O", $field.name, .name, .id]
         | @tsv)
    ' </dev/null)" \
    || die "could not list the fields of project ${PROJECT_NUMBER}"
  [ -n "${FIELDS}" ] \
    || die "gh listed no fields for project ${PROJECT_NUMBER}; even a new project has some, so its answer was not understood"
}

# Makes sure the single-select field $1 exists. $2 lists its options,
# separated by commas.
ensure_field() {
  local name="$1" options="$2" type
  type="$(field_column "${name}" 4)"
  if [ -z "${type}" ]; then
    if [ "${DRY_RUN}" -eq 1 ]; then
      note "would create the field ${name} with the options ${options}"
      return 0
    fi
    gh project field-create "${PROJECT_NUMBER}" --owner "${OWNER}" \
      --name "${name}" --data-type SINGLE_SELECT \
      --single-select-options "${options}" >/dev/null </dev/null \
      || die "could not create the field ${name}"
    note "created the field ${name} with the options ${options}"
  elif [ "${type}" != "${SINGLE_SELECT}" ]; then
    die "the board has a field named ${name} that is not a single-select field (${type}); rename or remove it in the board's settings and run this again"
  fi
}

# Stops unless the field $1 has every option listed in $2 (commas). In a
# dry run a field that does not exist yet is passed over.
require_options() {
  local name="$1" options="$2" option rest
  if [ -z "$(field_column "${name}" 3)" ]; then
    [ "${DRY_RUN}" -eq 1 ] && return 0
    die "the board has no field named ${name}"
  fi
  rest="${options},"
  while [ -n "${rest}" ]; do
    option="${rest%%,*}"
    rest="${rest#*,}"
    [ -n "$(option_id "${name}" "${option}")" ] \
      || die "the field ${name} has no option \"${option}\"; add it in the board's settings (gh cannot add an option to a field) and run this again"
  done
}

# Sets the single-select field $3 of item $2 (issue number $1) to the
# option named $4, unless $5, its value now, is already that.
set_field() {
  local number="$1" item="$2" field="$3" value="$4" current="$5"
  local field_id option
  if [ "${current}" = "${value}" ]; then
    UNCHANGED=$((UNCHANGED + 1))
    return 0
  fi
  if [ "${DRY_RUN}" -eq 1 ]; then
    note "would set ${field} of #${number} to ${value} (now: ${current})"
    return 0
  fi
  field_id="$(field_column "${field}" 3)"
  option="$(option_id "${field}" "${value}")"
  [ -n "${item}" ] && [ -n "${field_id}" ] && [ -n "${option}" ] \
    || die "no id for item, field or option while setting ${field} of #${number} to ${value}"
  gh project item-edit --id "${item}" --project-id "${PROJECT_ID}" \
    --field-id "${field_id}" --single-select-option-id "${option}" \
    >/dev/null </dev/null \
    || die "could not set ${field} of #${number} to ${value}"
  note "#${number}: ${field} set to ${value} (was: ${current})"
  CHANGED=$((CHANGED + 1))
}

# --- arguments -----------------------------------------------------------

if [ "$#" -gt 1 ]; then
  usage >&2
  exit 2
fi
case "${1:-}" in
  "") ;;
  --dry-run) DRY_RUN=1 ;;
  -h | --help)
    usage
    exit 0
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac

case "${LIMIT}" in
  "" | *[!0-9]* | 0*) die "BOARD_LIMIT must be a whole number above zero, not \"${LIMIT}\"" ;;
esac
case "${REPO}" in
  */*) ;;
  *) die "BOARD_REPO must be OWNER/NAME, not \"${REPO}\"" ;;
esac

command -v gh >/dev/null 2>&1 \
  || die "gh, the GitHub command-line tool, was not found on PATH"
command -v awk >/dev/null 2>&1 || die "awk was not found on PATH"

# Never wait for an answer at a prompt.
export GH_PROMPT_DISABLED=1

gh auth status >/dev/null 2>&1 </dev/null \
  || die "gh is not signed in to GitHub; run: gh auth login"

# --- 1. the project ------------------------------------------------------

projects="$(gh project list --owner "${OWNER}" --limit "${LIMIT}" \
  --format json \
  --jq '.projects[] | [(.number | tostring), .id, .url, .title] | @tsv' \
  </dev/null)" \
  || die "could not list the projects of ${OWNER}. The token needs the \"project\" scope; run: gh auth refresh -s project"

matching="$(printf '%s\n' "${projects}" \
  | awk -F "${TAB}" -v title="${TITLE}" '$4 == title')"
case "$(count_lines "${matching}")" in
  0)
    if [ "${DRY_RUN}" -eq 1 ]; then
      note "would create the project \"${TITLE}\" owned by ${OWNER}"
    else
      matching="$(gh project create --owner "${OWNER}" --title "${TITLE}" \
        --format json \
        --jq '[(.number | tostring), .id, .url, .title] | @tsv' \
        </dev/null)" \
        || die "could not create the project \"${TITLE}\" for ${OWNER}"
      note "created the project \"${TITLE}\""
    fi
    ;;
  1) ;;
  *) die "${OWNER} has more than one open project titled \"${TITLE}\"; close or rename all but one and run this again" ;;
esac

if [ -n "${matching}" ]; then
  IFS="${TAB}" read -r PROJECT_NUMBER PROJECT_ID PROJECT_URL _ <<EOF
${matching}
EOF
  case "${PROJECT_NUMBER}" in
    "" | *[!0-9]*) die "gh did not report a project number (got \"${PROJECT_NUMBER}\")" ;;
  esac
  [ -n "${PROJECT_ID}" ] || die "gh did not report the id of project ${PROJECT_NUMBER}"
  note "project ${PROJECT_NUMBER}: ${PROJECT_URL}"
fi

# --- 2. the fields -------------------------------------------------------

if [ -n "${PROJECT_NUMBER}" ]; then
  read_fields
  ensure_field Priority "${PRIORITY_OPTIONS}"
  ensure_field Workstream "${WORKSTREAM_OPTIONS}"
  # Again, for the ids of anything just created.
  read_fields
  require_options Priority "${PRIORITY_OPTIONS}"
  require_options Workstream "${WORKSTREAM_OPTIONS}"
  [ "$(field_column Status 4)" = "${SINGLE_SELECT}" ] \
    || die "the board has no built-in single-select field named Status"
  require_options Status "Todo,Done"
else
  note "would create the field Priority with the options ${PRIORITY_OPTIONS}"
  note "would create the field Workstream with the options ${WORKSTREAM_OPTIONS}"
fi

# --- 3. the issues, and the items already on the board -------------------

issues="$(gh issue list --repo "${REPO}" --state all --limit "${LIMIT}" \
  --json number,url,state,labels --jq '
    .[]
    | [ (.number | tostring),
        .url,
        .state,
        ([.labels[].name | ascii_downcase | select(startswith("priority:"))
          | ltrimstr("priority:") | ltrimstr(" ")]
         | join(",") | if . == "" then "-" else . end),
        ([.labels[].name | ascii_downcase | select(startswith("workstream:"))
          | ltrimstr("workstream:") | ltrimstr(" ")]
         | join(",") | if . == "" then "-" else . end) ]
    | @tsv
  ' </dev/null)" \
  || die "could not list the issues of ${REPO}"
issues="$(printf '%s\n' "${issues}" | sort -t "${TAB}" -k 1,1n)"

issue_count="$(count_lines "${issues}")"
if [ "${issue_count}" -eq 0 ]; then
  note "${REPO} has no issues; nothing to add"
  exit 0
fi
[ "${issue_count}" -lt "${LIMIT}" ] \
  || die "read ${issue_count} issues, which is the limit, so there may be more; set BOARD_LIMIT higher and run this again"

if [ -n "${PROJECT_NUMBER}" ]; then
  listing="$(gh project item-list "${PROJECT_NUMBER}" --owner "${OWNER}" \
    --limit "${LIMIT}" --format json --jq '
      (["T", (.totalCount | tostring)] | @tsv),
      (.items[]
       | [ "I",
           (.content.url // "-"),
           .id,
           (.status // "-"),
           (.priority // "-"),
           (.workstream // "-") ]
       | @tsv)
    ' </dev/null)" \
    || die "could not list the items of project ${PROJECT_NUMBER}"
  total="$(printf '%s\n' "${listing}" \
    | awk -F "${TAB}" '$1 == "T" && !found { print $2; found = 1 }')"
  ITEMS="$(printf '%s\n' "${listing}" | awk -F "${TAB}" '$1 == "I"')"
  item_count="$(count_lines "${ITEMS}")"
  case "${total}" in
    "" | *[!0-9]*) die "gh did not report how many items project ${PROJECT_NUMBER} has (got \"${total}\")" ;;
  esac
  [ "${item_count}" -eq "${total}" ] \
    || die "the board has ${total} items but ${item_count} were read; set BOARD_LIMIT higher and run this again"
  if [ "${item_count}" -gt 0 ]; then
    with_url="$(printf '%s\n' "${ITEMS}" \
      | awk -F "${TAB}" '$2 ~ /^https:\/\// { n++ } END { print n + 0 }')"
    [ "${with_url}" -gt 0 ] \
      || die "none of the ${item_count} items on the board was reported with the address of an issue. Either the board holds only drafts, or gh's answer was not understood; stopping before anything is changed"
  fi
  note "${issue_count} issues in ${REPO}; ${item_count} items on the board"
else
  note "${issue_count} issues in ${REPO} would be added to the new board"
fi

# --- 4. add each issue and set its fields --------------------------------

while IFS="${TAB}" read -r number url state priority workstream <&3; do
  [ -n "${number}" ] || continue
  case "${url}" in
    https://*) ;;
    *) die "issue ${number} was listed without an address (got \"${url}\")" ;;
  esac

  item="$(item_column "${url}" 3)"
  status_now="$(item_column "${url}" 4)"
  priority_now="$(item_column "${url}" 5)"
  workstream_now="$(item_column "${url}" 6)"
  if [ "${item}" = "-" ]; then
    item=""
    if [ "${DRY_RUN}" -eq 1 ]; then
      note "would add #${number} to the board"
    else
      item="$(gh project item-add "${PROJECT_NUMBER}" --owner "${OWNER}" \
        --url "${url}" --format json --jq '.id' </dev/null)" \
        || die "could not add #${number} (${url}) to the board"
      [ -n "${item}" ] \
        || die "gh did not report the id of the item added for #${number}"
      note "#${number}: added to the board"
      ADDED=$((ADDED + 1))
    fi
  fi

  priority="$(printf '%s' "${priority}" | tr '[:lower:]' '[:upper:]')"
  case "${priority}" in
    P0 | P1 | P2)
      set_field "${number}" "${item}" Priority "${priority}" "${priority_now}"
      ;;
    -) warn "#${number} has no label \"priority: P0\", \"priority: P1\" or \"priority: P2\"; Priority left as it is (${priority_now})" ;;
    *) warn "#${number} has priority labels this script cannot use (\"${priority}\"); Priority left as it is (${priority_now})" ;;
  esac

  workstream="$(printf '%s' "${workstream}" | tr '[:upper:]' '[:lower:]')"
  case "${workstream}" in
    build) wanted="Build" ;;
    assurance) wanted="Assurance" ;;
    upstream) wanted="Upstream" ;;
    outreach) wanted="Outreach" ;;
    *) wanted="" ;;
  esac
  if [ -n "${wanted}" ]; then
    set_field "${number}" "${item}" Workstream "${wanted}" "${workstream_now}"
  elif [ "${workstream}" = "-" ]; then
    warn "#${number} has no label \"workstream: build\", \"workstream: assurance\", \"workstream: upstream\" or \"workstream: outreach\"; Workstream left as it is (${workstream_now})"
  else
    warn "#${number} has workstream labels this script cannot use (\"${workstream}\"); Workstream left as it is (${workstream_now})"
  fi

  case "${state}" in
    CLOSED)
      set_field "${number}" "${item}" Status Done "${status_now}"
      ;;
    OPEN)
      case "${status_now}" in
        - | Done)
          set_field "${number}" "${item}" Status Todo "${status_now}"
          ;;
        *) UNCHANGED=$((UNCHANGED + 1)) ;;
      esac
      ;;
    *) die "#${number} is in a state this script does not know: \"${state}\"" ;;
  esac
done 3<<EOF
${issues}
EOF

# --- summary -------------------------------------------------------------

if [ "${DRY_RUN}" -eq 1 ]; then
  note "dry run: nothing was changed; ${UNCHANGED} values are already as wanted; ${WARNINGS} warnings"
else
  note "done: ${ADDED} issues added, ${CHANGED} values set, ${UNCHANGED} already as wanted, ${WARNINGS} warnings"
  note "the board: ${PROJECT_URL}"
fi
