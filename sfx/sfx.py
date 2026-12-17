"""Orpheus SFX pipeline - one entry point for everything.

Commands that work on a project take -p <name> (optional when there is only one
project in projects/).

    python sfx/sfx.py projects             # list projects
    python sfx/sfx.py new-project <name>   # create projects/<name>/ from the template
    python sfx/sfx.py list                 # every sound and its status
    python sfx/sfx.py check [ID ...]       # validate manifest + recipes, no rendering
    python sfx/sfx.py build [ID ...]       # render + process + QA + audition page
    python sfx/sfx.py build --all          # also rebuild approved sounds
    python sfx/sfx.py audition [--open]    # regenerate (and open) the listening page
    python sfx/sfx.py demo                 # hear the example sounds (nothing in the game changes)
    python sfx/sfx.py selftest             # check the tools themselves still work

`build` with no IDs builds every sound that has a recipe and is not approved.
Exit code is 1 if anything failed, so agents can rely on it.
See docs/workflow.md for the full loop.
"""

import argparse
import re
import shutil
import sys
import webbrowser

from tools import audition
from tools.project import (PROJECTS, REPO, SFX, Project, ProjectError,
                           list_projects, resolve_project_dir)


def rel(p):
    try:
        return p.resolve().relative_to(REPO).as_posix()
    except ValueError:
        return str(p)


def cmd_list(project, args):
    sounds = project.sounds()
    if not sounds:
        print("No sounds in the manifest yet.")
        return 0
    w = max(len(s["id"]) for s in sounds)
    for s in sounds:
        recipe = "recipe" if project.recipe_path(s["id"]).exists() else "no recipe"
        report = project.load_report(s["id"])
        qa = report["result"] if report else "not built"
        print(f"{s['id']:<{w}}  {s['category']:<9} {s['status']:<10} {recipe:<10} QA: {qa}")
    return 0


def pick(project, ids, include_approved):
    sounds = project.sounds()
    if ids:
        known = {s["id"]: s for s in sounds}
        missing = [i for i in ids if i not in known]
        if missing:
            raise ProjectError(f"not in manifest: {', '.join(missing)}")
        return [known[i] for i in ids]
    return [s for s in sounds
            if project.recipe_path(s["id"]).exists()
            and (include_approved or s["status"] != "approved")]


def cmd_check(project, args):
    bad = 0
    for s in pick(project, args.ids, include_approved=True):
        _, errors = project.load_recipe(s["id"])
        if errors:
            bad += 1
            print(f"{s['id']}:")
            for e in errors:
                print(f"  - {e}")
        else:
            print(f"{s['id']}: OK")
    return 1 if bad else 0


def cmd_build(project, args):
    sounds = pick(project, args.ids, include_approved=args.all)
    if not sounds:
        print("Nothing to build (no unapproved sounds with a recipe).")
    failed = False
    for s in sounds:
        try:
            r = project.build(s)
        except ProjectError as e:
            print(f"ERROR {e}")
            failed = True
            continue
        files = ", ".join(v["file"] for v in r["variations"])
        print(f"{r['result']:<4}  {s['id']}  -> {files}")
        for v in r["variations"]:
            for c in v["checks"]:
                if c["status"] != "PASS":
                    print(f"      {c['status']} {v['file']} {c['check']}: {c['detail']}")
        print(f"      report: {rel(project.report_path(s['id']).with_name('report.md'))}")
        if s["status"] == "approved" and r["changed"]:
            print("      NOTE: this sound was approved but its audio changed. "
                  "Set its status back to draft so it gets listened to again.")
        failed |= r["result"] == "FAIL"
    page = audition.generate(project)
    print(f"\nAudition page: {rel(page)}")
    if args.open:
        webbrowser.open(page.resolve().as_uri())
    return 1 if failed else 0


def cmd_audition(project, args):
    page = audition.generate(project)
    print(f"Audition page: {rel(page)}")
    if args.open:
        webbrowser.open(page.resolve().as_uri())
    return 0


def cmd_demo(args):
    """Build the example sounds into build/examples/ and open their page."""
    ex = Project.load(SFX / "examples", output_dir=REPO / "build" / "examples" / "wav")
    for s in ex.sounds():
        r = ex.build(s)
        print(f"{r['result']:<4}  {s['id']}")
    page = audition.generate(ex)
    print(f"\nAudition page: {rel(page)}")
    if not args.no_open:
        webbrowser.open(page.resolve().as_uri())
    return 0


def cmd_selftest(_args):
    from tools import selftest
    return selftest.run()


def cmd_projects(_args):
    names = list_projects()
    if not names:
        print("No projects yet. Create one with: sfx.py new-project <name>")
    for n in names:
        project = Project.load(PROJECTS / n)
        print(f"{n:<16} {project.config.get('description', '')}")
    return 0


def cmd_new_project(args):
    name = args.name
    if not re.fullmatch(r"[a-z0-9_-]+", name):
        raise ProjectError("project name: lowercase letters, digits, - and _ only")
    dest = PROJECTS / name
    if dest.exists():
        raise ProjectError(f"{rel(dest)} already exists")
    shutil.copytree(SFX / "templates" / "project", dest)
    for f in ("project.yaml", "STYLE.md"):
        path = dest / f
        path.write_text(path.read_text(encoding="utf-8").replace("__NAME__", name), encoding="utf-8")
    print(f"Created {rel(dest)}/. Next: fill in STYLE.md and project.yaml there.")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sfx", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def with_project(p):
        p.add_argument("-p", "--project", help="project name (optional when there is only one)")
        return p

    with_project(sub.add_parser("list", help="list sounds and their status"))
    p = with_project(sub.add_parser("check", help="validate recipes without rendering"))
    p.add_argument("ids", nargs="*")
    p = with_project(sub.add_parser("build", help="render, process, QA, refresh audition page"))
    p.add_argument("ids", nargs="*")
    p.add_argument("--all", action="store_true", help="include approved sounds")
    p.add_argument("--open", action="store_true", help="open the audition page afterwards")
    p = with_project(sub.add_parser("audition", help="regenerate the audition page"))
    p.add_argument("--open", action="store_true")
    sub.add_parser("projects", help="list projects")
    p = sub.add_parser("new-project", help="create a project folder from the template")
    p.add_argument("name")
    p = sub.add_parser("demo", help="build the example sounds and open their page")
    p.add_argument("--no-open", action="store_true")
    sub.add_parser("selftest", help="check the pipeline tools work")
    args = ap.parse_args(argv)

    project_cmds = {"list": cmd_list, "check": cmd_check, "build": cmd_build,
                    "audition": cmd_audition}
    other_cmds = {"projects": cmd_projects, "new-project": cmd_new_project,
                  "demo": cmd_demo, "selftest": cmd_selftest}
    try:
        if args.cmd in project_cmds:
            project = Project.load(resolve_project_dir(args.project))
            return project_cmds[args.cmd](project, args)
        return other_cmds[args.cmd](args)
    except ProjectError as e:
        print(f"ERROR {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
