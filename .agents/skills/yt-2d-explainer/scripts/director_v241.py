"""Creative execution CLI. Source documents are authored once; never generate
reviewer judgments or publication approval. Uses existing renderer/contracts."""
import argparse
from pathlib import Path
from episode_schema import load,save,validate,digest
from execution_v241 import compile_project, script_lock, VERSION

def meaning_brief(ep):
    return {"version":VERSION,"script_sha256":script_lock(ep),
            "beats":[{"id":b["id"],"narration":b["text"],"claims":b["claim_ids"]} for b in ep["beats"]],
            "instruction":"Independently identify every required entity, actor, target, action, relation, cause, environmental condition and visible outcome. Do not inspect authored scene plans. Split requirements where needed; explicitly justify representation and report omissions."}

def main():
    p=argparse.ArgumentParser(description=__doc__); sp=p.add_subparsers(dest="cmd",required=True)
    a=sp.add_parser("brief");a.add_argument("episode",type=Path)
    a=sp.add_parser("compile");a.add_argument("spec",type=Path)
    for k in ("analysis","director","meaning","execution","out"):a.add_argument("--"+k,type=Path,required=True)
    a=sp.add_parser("board");a.add_argument("episode",type=Path);a.add_argument("--out",type=Path,required=True)
    a=sp.add_parser("review-board");a.add_argument("episode",type=Path);a.add_argument("--board",type=Path,required=True);a.add_argument("--review",type=Path,required=True)
    a=sp.add_parser("excerpt");a.add_argument("episode",type=Path);a.add_argument("--project",type=Path,required=True);a.add_argument("--out",type=Path,required=True);a.add_argument("--start",type=int,default=0);a.add_argument("--end",type=int)
    a=sp.add_parser("review-render");a.add_argument("episode",type=Path);a.add_argument("--project",type=Path,required=True)
    a=sp.add_parser("verify-excerpt");a.add_argument("episode",type=Path);a.add_argument("--project",type=Path,required=True);a.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.cmd=="brief":
        import json
        print(json.dumps(meaning_brief(load(a.episode)),indent=2));return
    if a.cmd=="compile":
        assignments,ep=compile_project(*[load(x) for x in (a.spec,a.analysis,a.director,a.meaning,a.execution)])
        a.out.mkdir(parents=True,exist_ok=False);save(a.out/"flat_assignments.json",assignments);save(a.out/"episode.json",ep);return
    ep=validate(load(a.episode))
    if "director_v241" not in ep:raise ValueError("Expected V2.4.1")
    if a.cmd=="board":
        from director_v24 import board
        print(board(ep,a.out));return
    if a.cmd=="review-board":
        from review_v241 import board_issues
        issues=board_issues(ep,a.board,load(a.review));print(issues);raise SystemExit(bool(issues))
    if a.cmd=="excerpt":
        from review_v241 import require_board
        require_board(ep,a.project)
        from review_excerpt_v241 import render
        result=render(ep,a.project,a.out,a.start,a.end);print(result);raise SystemExit(result["status"] in ("FAIL","BLOCKED"))
    if a.cmd=="verify-excerpt":
        from review_excerpt_v241 import verify_manifest
        print(verify_manifest(ep,a.project,a.out));return
    if a.cmd=="review-render":
        from review_v241 import production_review_issues
        issues=production_review_issues(ep,a.project);print(issues);raise SystemExit(bool(issues))
if __name__=="__main__":main()
