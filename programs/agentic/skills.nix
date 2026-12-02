# The skills under `skills/` as one flat attribute set, name to directory, for the harness modules
# that read `<dir>/<name>/SKILL.md` and nothing deeper (Claude Code, opencode; pi walks the tree
# itself).
#
# The directory is organised by group: `engineering/`, `productivity/`, `tools/`. An entry at the
# root with a `SKILL.md` is a skill under its own name; any other directory is a group, and each of
# its directories with a `SKILL.md` is a skill under its own name. One level, on purpose: a group is
# a place to look, not a namespace, and deeper nesting would be the layout doing a job the names
# should do. Because the group drops out of the deployed name, the same name in two groups would
# shadow silently, so it fails evaluation instead.
{ lib, root ? ./skills }:
let
  directoriesIn = dir:
    lib.attrNames (lib.filterAttrs (_: type: type == "directory") (builtins.readDir dir));

  isSkill = dir: builtins.pathExists (dir + "/SKILL.md");

  skillsIn = dir:
    map (name: { inherit name; value = dir + "/${name}"; })
      (builtins.filter (name: isSkill (dir + "/${name}")) (directoriesIn dir));

  entries = lib.concatMap (name:
    let dir = root + "/${name}"; in
    if isSkill dir then [ { inherit name; value = dir; } ] else skillsIn dir
  ) (directoriesIn root);

  names = map (entry: entry.name) entries;
  duplicated = lib.unique (builtins.filter (name: lib.count (other: other == name) names > 1) names);
in
assert lib.assertMsg (duplicated == [ ])
  "skills named more than once across groups: ${lib.concatStringsSep ", " duplicated}";
lib.listToAttrs entries
