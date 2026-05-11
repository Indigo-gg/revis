from __future__ import annotations

import argparse
from pathlib import Path

from scivis_agent.agent.control_plane import initialize_state
from scivis_agent.agent.factory import build_runtime
from scivis_agent.agent.state import UserInput


def main() -> None:
    parser = argparse.ArgumentParser(description="Run SciVis Agent with the OpenAI SDK.")
    parser.add_argument("--request", required=True, help="User request.")
    parser.add_argument("--image", help="Reference image local path.")
    parser.add_argument("--data", help="Data file local path for template generation.")
    parser.add_argument("--code", help="Existing VTK.js code file for migration.")
    parser.add_argument("--model", default="gpt-4.1-mini", help="OpenAI or OpenAI-compatible model id.")
    parser.add_argument("--workdir", default=".", help="Workspace directory.")
    args = parser.parse_args()

    workdir = Path(args.workdir).resolve()
    state = initialize_state(
        UserInput(
            user_request=args.request,
            reference_image=args.image,
            data_file=args.data,
            code_file=args.code,
        ),
        model=args.model,
        workdir=workdir,
    )
    runtime = build_runtime(workdir=workdir)
    final_state = runtime.run(state)

    print(f"mode: {final_state.mode}")
    print(f"phase: {final_state.phase}")
    print(f"transition: {final_state.transition_reason}")
    if final_state.pending_approval and final_state.migration_plan:
        from scivis_agent.agent.approvals import render_plan_for_user

        print(render_plan_for_user(final_state))
    elif final_state.messages:
        print(final_state.messages[-1].get("content", ""))
    if final_state.warnings:
        print("warnings:")
        for warning in final_state.warnings:
            print(f"- {warning}")


if __name__ == "__main__":
    main()
