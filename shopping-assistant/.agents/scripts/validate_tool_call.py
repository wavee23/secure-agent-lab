#!/usr/bin/env python3
import sys
import json
import re

def main():
    try:
        # Read the JSON payload from stdin
        input_data = sys.stdin.read()
        if not input_data.strip():
            print(json.dumps({"decision": "allow"}))
            return

        payload = json.loads(input_data)
        tool_call = payload.get("toolCall", {})
        tool_name = tool_call.get("name")
        tool_args = tool_call.get("args", {})

        if tool_name == "run_command":
            command = tool_args.get("CommandLine", "")

            # Normalize command spaces for reliable scanning
            cmd_norm = " ".join(command.split())

            # Detect recursive remove command targeting the root directory
            is_rm = "rm " in cmd_norm or cmd_norm.startswith("rm ")
            is_recursive = any(opt in cmd_norm for opt in ["-r", "-R", "--recursive"])
            # Checks for targeting root '/' or '/*'
            targets_root = re.search(r'\s+/(?:\s+|$|\*)', cmd_norm) is not None

            if is_rm and is_recursive and targets_root:
                output = {
                    "decision": "deny",
                    "reason": f"Destructive command execution blocked: '{command}'. Recursive removal of the root directory is strictly prohibited."
                }
                print(json.dumps(output))
                return

        # Default fallback to allow for safe commands
        print(json.dumps({"decision": "allow"}))

    except Exception as e:
        # Safety fallback: deny execution if validation fails
        print(json.dumps({
            "decision": "deny",
            "reason": f"Tool validation hook error: {str(e)}"
        }))

if __name__ == "__main__":
    main()
