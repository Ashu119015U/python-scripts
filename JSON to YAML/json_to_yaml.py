# script to convert json to yaml
#
# Usage: python3 json_to_yaml.py <source.json> [target.yaml]
#   With no target the YAML is printed; an existing target is never overwritten (exit 1).
# The result depends only on the arguments, the source file and PyYAML's yaml.dump defaults
# (keys sorted, block style, non-ASCII written as escapes such as "Zo\xEB"). The JSON is read
# as UTF-8, so the computer's default encoding does not matter, and nothing uses the clock,
# randomness, the network or user input: the same input always gives the same YAML.
# Example: {"b": 1, "a": [true, null]} gives the four lines  a:  - true  - null  b: 1
# Checked by JsonToYamlRepeatTest.py (run: python3 work/R35-T005/check.py).
import json
import os
import sys
import yaml
if len(sys.argv) > 1:
    if os.path.exists(sys.argv[1]):
        sourcefile = open(sys.argv[1], "r", encoding="utf-8")  # JSON is UTF-8 on every computer
        contentsource = json.load(sourcefile)
        sourcefile.close()
    else:
        print("ERROR: " + sys.argv[1] + " not found")
        exit(1)
else:
    print("Usage: json2yaml.py <sourcefile.json> [target_file.yaml]")
outs = yaml.dump(contentsource)
if len(sys.argv) < 3:
    print(outs)
elif os.path.exists(sys.argv[2]):
    print("ERROR: " + sys.argv[2] + " already exists")
    exit(1)
else:
    target_file = open(sys.argv[2], "w")
    target_file.write(outs)
    target_file.close()
##end