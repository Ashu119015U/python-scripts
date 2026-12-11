# R35-T005 evidence: JSON to YAML repeatability tests

- Run: baseline, before json_to_yaml.py was edited
- Command: `python3 work/R35-T005/check.py --baseline`
- Date (UTC): 2026-12-11 14:20:31
- Tests run: 10, passed: 8, failures: 2, errors: 0 -> **FAIL**

## Tool versions

| tool | version |
|---|---|
| python | 3.13.18 |
| platform | Linux-6.18.44-fc-v1523-x86_64-with-glibc2.39 |
| PyYAML | 6.0.3 |
| this computer's default text encoding | UTF-8 |

## Observable dependencies and how the tests control them

```
  1. the command-line arguments (sys.argv)              -> set by each test
  2. the current folder and the files in it             -> a fresh temporary folder per run
  3. the computer's default text encoding, which open() -> the tests set it: UTF-8
     uses when no encoding is given (L8)                   (macOS, Linux), cp1252 (Windows)
                                                           or ASCII (POSIX locale)
  4. PyYAML's yaml.dump defaults (keys sorted, block    -> real PyYAML (version recorded);
     style, non-ASCII written as escapes)                  expected YAML written by hand
  5. standard output                                    -> captured
There is no clock, randomness, network, environment variable, user input or GUI.
DependencyTests checks that: it lists every module function and built-in the script
uses, and a run with clock, randomness, network and input blocked still succeeds.
```

## Preconditions and the source lines that set each one up

| precondition | source line(s) | code |
|---|---|---|
| PyYAML does the conversion | json_to_yaml.py:L5 | `import yaml` |
| the source path is the first argument | json_to_yaml.py:L6 | `if len(sys.argv) > 1:` |
| the source must exist; a relative path starts in the current folder | json_to_yaml.py:L7 | `if os.path.exists(sys.argv[1]):` |
| the source is opened as text (no encoding given = the computer's default) | json_to_yaml.py:L8 | `sourcefile = open(sys.argv[1], "r" ...` |
| the JSON is parsed by the json module | json_to_yaml.py:L9 | `contentsource = json.load(sourcefile)` |
| a missing source is an error (then exit code 1) | json_to_yaml.py:L12 | `print("ERROR: " + sys.argv[1] + " not found")` |
| the YAML comes from yaml.dump with its defaults | json_to_yaml.py:L16 | `outs = yaml.dump(contentsource)` |
| with no target, the YAML is printed (print adds one newline) | json_to_yaml.py:L18 | `print(outs)` |
| an existing target is never overwritten | json_to_yaml.py:L19 | `elif os.path.exists(sys.argv[2]):` |
| an existing target is an error (then exit code 1) | json_to_yaml.py:L20 | `print("ERROR: " + sys.argv[2] + " already exists")` |
| otherwise the YAML is written to the target | json_to_yaml.py:L24 | `target_file.write(outs)` |

## Inputs (fixtures)

- **smallest**: arguments `['empty.json']`
  - `empty.json` (2 bytes, UTF-8): `{}`
- **ordinary**: arguments `['ordinary.json', 'ordinary.yaml']`
  - `ordinary.json` (182 bytes, UTF-8): `'{\n  "name": "Zoë\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'`
- **other (run first, to try to leave state behind)**: arguments `['other.json']`
  - `other.json` (26 bytes, UTF-8): `[1, "two", {"three": 3.0}]`
- expected `ordinary.yaml`, written by hand: `b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'`
- default encodings tried: `utf-8` (macOS, Linux desktops), `cp1252` (Windows (English)), `ascii` (POSIX/C locale with UTF-8 mode off, e.g. some servers)

## Every run of the script

| test | how | arguments | exit code | stdout | files written |
|---|---|---|---|---|---|
| warm-up | in-process, default encoding utf-8 | `['empty.json']` | `0` | `'{}\n\n'` | `{}` |
| blocked | in-process, default encoding utf-8 | `['ordinary.json', 'ordinary.yaml']` | `0` | `` | `{'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` |
| default encoding | in-process, default encoding utf-8 | `['ordinary.json', 'ordinary.yaml']` | `0` | `` | `{'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` |
| default encoding | in-process, default encoding cp1252 | `['ordinary.json', 'ordinary.yaml']` | `0` | `` | `{'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xC3\\xAB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` |
| default encoding | in-process, default encoding ascii | `['ordinary.json', 'ordinary.yaml']` | `raised UnicodeDecodeError: 'ascii' codec can't decode byte 0xc3 in position 15: ordinal not in range(128)` | `` | `{}` |
| ordinary input | fresh process, PYTHONHASHSEED=0 | `['ordinary.json', 'ordinary.yaml']` | `0` | `` | `{'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` |
| smallest input | fresh process, PYTHONHASHSEED=0 | `['empty.json']` | `0` | `'{}\n\n'` | `{}` |
| existing target | in-process, default encoding utf-8 | `['ordinary.json', 'ordinary.yaml']` | `0` | `` | `{'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` |
| existing target | in-process, default encoding utf-8 | `['ordinary.json', 'ordinary.yaml']` | `1` | `'ERROR: ordinary.yaml already exists\n'` | `{'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` |
| after other runs | in-process, default encoding utf-8 | `['other.json']` | `0` | `'- 1\n- two\n- three: 3.0\n\n'` | `{}` |
| after other runs | in-process, default encoding utf-8 | `['other.json', 'other.yaml']` | `0` | `` | `{'other.yaml': b'- 1\n- two\n- three: 3.0\n'}` |
| after other runs | in-process, default encoding utf-8 | `['ordinary.json', 'ordinary.yaml']` | `0` | `` | `{'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n', 'other.yaml': b'- 1\n- two\n- three: 3.0\n'}` |
| after other runs | in-process, default encoding utf-8 | `['empty.json']` | `0` | `'{}\n\n'` | `{'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n', 'other.yaml': b'- 1\n- two\n- three: 3.0\n'}` |
| after other runs | in-process, default encoding utf-8 | `['empty.json']` | `0` | `'{}\n\n'` | `{'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n', 'other.yaml': b'- 1\n- two\n- three: 3.0\n'}` |
| twice in fresh state | fresh process, PYTHONHASHSEED=1 | `['empty.json']` | `0` | `'{}\n\n'` | `{}` |
| twice in fresh state | fresh process, PYTHONHASHSEED=2 | `['empty.json']` | `0` | `'{}\n\n'` | `{}` |
| twice in fresh state | fresh process, PYTHONHASHSEED=1 | `['ordinary.json', 'ordinary.yaml']` | `0` | `` | `{'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` |
| twice in fresh state | fresh process, PYTHONHASHSEED=2 | `['ordinary.json', 'ordinary.yaml']` | `0` | `` | `{'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` |

## Expected vs actual

| check | input | expected | actual | result |
|---|---|---|---|---|
| blocked: calls to clock, randomness, network or input | `ordinary input, with time.time, time.time_ns, time.monotonic, time.perf_counter, random.random, random.getrandbits, os.urandom, socket.socket, socket.create_connection, urllib.request.urlopen, builtins.input blocked` | `[]` | `[]` | PASS |
| blocked: modules imported during the run | `ordinary input, with time.time, time.time_ns, time.monotonic, time.perf_counter, random.random, random.getrandbits, os.urandom, socket.socket, socket.create_connection, urllib.request.urlopen, builtins.input blocked` | `[]` | `[]` | PASS |
| blocked: ordinary input: exit code | `ordinary input, with time.time, time.time_ns, time.monotonic, time.perf_counter, random.random, random.getrandbits, os.urandom, socket.socket, socket.create_connection, urllib.request.urlopen, builtins.input blocked` | `0` | `0` | PASS |
| blocked: ordinary input: stdout | `ordinary input, with time.time, time.time_ns, time.monotonic, time.perf_counter, random.random, random.getrandbits, os.urandom, socket.socket, socket.create_connection, urllib.request.urlopen, builtins.input blocked` | `` | `` | PASS |
| blocked: ordinary input: stderr | `ordinary input, with time.time, time.time_ns, time.monotonic, time.perf_counter, random.random, random.getrandbits, os.urandom, socket.socket, socket.create_connection, urllib.request.urlopen, builtins.input blocked` | `` | `` | PASS |
| blocked: ordinary input: files | `ordinary input, with time.time, time.time_ns, time.monotonic, time.perf_counter, random.random, random.getrandbits, os.urandom, socket.socket, socket.create_connection, urllib.request.urlopen, builtins.input blocked` | `{'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n', 'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` | `{'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n', 'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` | PASS |
| PyYAML is installed (5.1 or newer: sorted keys and block style are its defaults) | `import yaml` | `True` | `True` | PASS |
| outside names the script uses | `json_to_yaml.py (read with ast)` | `{'imports': ['json', 'os', 'sys', 'yaml'], 'module names used': ['json.load', 'os.path.exists', 'sys.argv', 'yaml.dump'], 'built-ins called': ['exit', 'len', 'open', 'print']}` | `{'imports': ['json', 'os', 'sys', 'yaml'], 'module names used': ['json.load', 'os.path.exists', 'sys.argv', 'yaml.dump'], 'built-ins called': ['exit', 'len', 'open', 'print']}` | PASS |
| default encoding utf-8 (macOS, Linux desktops): exit code, ordinary.yaml | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `(0, b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n')` | `(0, b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n')` | PASS |
| default encoding cp1252 (Windows (English)): exit code, ordinary.yaml | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `(0, b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n')` | `(0, b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xC3\\xAB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n')` | FAIL |
| default encoding ascii (POSIX/C locale with UTF-8 mode off, e.g. some servers): exit code, ordinary.yaml | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `(0, b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n')` | `("raised UnicodeDecodeError: 'ascii' codec can't decode byte 0xc3 in position 15: ordinal not in range(128)", None)` | FAIL |
| ordinary input: exit code | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `0` | `0` | PASS |
| ordinary input: stdout | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `` | `` | PASS |
| ordinary input: stderr | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `` | `` | PASS |
| ordinary input: files | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `{'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n', 'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` | `{'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n', 'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` | PASS |
| smallest input: exit code | `{'files': {'empty.json': b'{}'}, 'args': ['empty.json']}` | `0` | `0` | PASS |
| smallest input: stdout | `{'files': {'empty.json': b'{}'}, 'args': ['empty.json']}` | `'{}\n\n'` | `'{}\n\n'` | PASS |
| smallest input: stderr | `{'files': {'empty.json': b'{}'}, 'args': ['empty.json']}` | `` | `` | PASS |
| smallest input: files | `{'files': {'empty.json': b'{}'}, 'args': ['empty.json']}` | `{'empty.json': b'{}'}` | `{'empty.json': b'{}'}` | PASS |
| precondition: PyYAML does the conversion | `import yaml` | `1` | `1` | PASS |
| precondition: the source path is the first argument | `if len(sys.argv) > 1:` | `1` | `1` | PASS |
| precondition: the source must exist; a relative path starts in the current folder | `if os.path.exists(sys.argv[1]):` | `1` | `1` | PASS |
| precondition: the source is opened as text (no encoding given = the computer's default) | `sourcefile = open(sys.argv[1], "r"` | `1` | `1` | PASS |
| precondition: the JSON is parsed by the json module | `contentsource = json.load(sourcefile)` | `1` | `1` | PASS |
| precondition: a missing source is an error (then exit code 1) | `print("ERROR: " + sys.argv[1] + " not found")` | `1` | `1` | PASS |
| precondition: the YAML comes from yaml.dump with its defaults | `outs = yaml.dump(contentsource)` | `1` | `1` | PASS |
| precondition: with no target, the YAML is printed (print adds one newline) | `print(outs)` | `1` | `1` | PASS |
| precondition: an existing target is never overwritten | `elif os.path.exists(sys.argv[2]):` | `1` | `1` | PASS |
| precondition: an existing target is an error (then exit code 1) | `print("ERROR: " + sys.argv[2] + " already exists")` | `1` | `1` | PASS |
| precondition: otherwise the YAML is written to the target | `target_file.write(outs)` | `1` | `1` | PASS |
| first run: exit code | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `0` | `0` | PASS |
| first run: stdout | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `` | `` | PASS |
| first run: stderr | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `` | `` | PASS |
| first run: files | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `{'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n', 'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` | `{'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n', 'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` | PASS |
| second run, same target: exit code | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `1` | `1` | PASS |
| second run, same target: stdout | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `'ERROR: ordinary.yaml already exists\n'` | `'ERROR: ordinary.yaml already exists\n'` | PASS |
| second run, same target: stderr | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `` | `` | PASS |
| second run, same target: files | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `{'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n', 'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` | `{'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n', 'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` | PASS |
| first: other input printed | `in one process and folder: other -> other to other.yaml -> ordinary -> smallest -> smallest` | `'- 1\n- two\n- three: 3.0\n\n'` | `'- 1\n- two\n- three: 3.0\n\n'` | PASS |
| then: other input written | `in one process and folder: other -> other to other.yaml -> ordinary -> smallest -> smallest` | `(0, b'- 1\n- two\n- three: 3.0\n')` | `(0, b'- 1\n- two\n- three: 3.0\n')` | PASS |
| later: ordinary input, exit code and output | `in one process and folder: other -> other to other.yaml -> ordinary -> smallest -> smallest` | `(0, '', b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n')` | `(0, '', b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n')` | PASS |
| later: smallest input, exit code and output | `in one process and folder: other -> other to other.yaml -> ordinary -> smallest -> smallest` | `(0, '{}\n\n')` | `(0, '{}\n\n')` | PASS |
| later: smallest input again | `in one process and folder: other -> other to other.yaml -> ordinary -> smallest -> smallest` | `'{}\n\n'` | `'{}\n\n'` | PASS |
| every source file is unchanged | `in one process and folder: other -> other to other.yaml -> ordinary -> smallest -> smallest` | `{'empty.json': b'{}', 'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n', 'other.json': b'[1, "two", {"three": 3.0}]'}` | `{'empty.json': b'{}', 'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n', 'other.json': b'[1, "two", {"three": 3.0}]'}` | PASS |
| only the two target files were added | `in one process and folder: other -> other to other.yaml -> ordinary -> smallest -> smallest` | `['ordinary.yaml', 'other.yaml']` | `['ordinary.yaml', 'other.yaml']` | PASS |
| smallest, fresh run 1: exit code | `{'files': {'empty.json': b'{}'}, 'args': ['empty.json']}` | `0` | `0` | PASS |
| smallest, fresh run 1: stdout | `{'files': {'empty.json': b'{}'}, 'args': ['empty.json']}` | `'{}\n\n'` | `'{}\n\n'` | PASS |
| smallest, fresh run 1: stderr | `{'files': {'empty.json': b'{}'}, 'args': ['empty.json']}` | `` | `` | PASS |
| smallest, fresh run 1: files | `{'files': {'empty.json': b'{}'}, 'args': ['empty.json']}` | `{'empty.json': b'{}'}` | `{'empty.json': b'{}'}` | PASS |
| smallest, fresh run 2 = fresh run 1 | `{'files': {'empty.json': b'{}'}, 'args': ['empty.json']}` | `{'exit code': 0, 'stdout': '{}\n\n', 'stderr': '', 'files': {'empty.json': b'{}'}}` | `{'exit code': 0, 'stdout': '{}\n\n', 'stderr': '', 'files': {'empty.json': b'{}'}}` | PASS |
| ordinary, fresh run 1: exit code | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `0` | `0` | PASS |
| ordinary, fresh run 1: stdout | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `` | `` | PASS |
| ordinary, fresh run 1: stderr | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `` | `` | PASS |
| ordinary, fresh run 1: files | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `{'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n', 'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` | `{'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n', 'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}` | PASS |
| ordinary, fresh run 2 = fresh run 1 | `{'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n'}, 'args': ['ordinary.json', 'ordinary.yaml']}` | `{'exit code': 0, 'stdout': '', 'stderr': '', 'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n', 'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}}` | `{'exit code': 0, 'stdout': '', 'stderr': '', 'files': {'ordinary.json': b'{\n  "name": "Zo\xc3\xab\'s app",\n  "version": 2,\n  "debug": false,\n  "ratio": 0.5,\n  "tags": ["web", "api"],\n  "owner": {"name": "Ann", "email": null},\n  "about": "Converts JSON to YAML"\n}\n', 'ordinary.yaml': b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'}}` | PASS |

## unittest output

```
test_no_clock_randomness_network_or_input_is_used (JsonToYamlRepeatTest.DependencyTests.test_no_clock_randomness_network_or_input_is_used) ... ok
test_pyyaml_is_installed (JsonToYamlRepeatTest.DependencyTests.test_pyyaml_is_installed) ... ok
test_the_script_uses_only_these_outside_names (JsonToYamlRepeatTest.DependencyTests.test_the_script_uses_only_these_outside_names) ... ok
test_the_default_encoding_does_not_change_the_result (JsonToYamlRepeatTest.EncodingTests.test_the_default_encoding_does_not_change_the_result) ... 
  test_the_default_encoding_does_not_change_the_result (JsonToYamlRepeatTest.EncodingTests.test_the_default_encoding_does_not_change_the_result) (encoding='cp1252') ... FAIL
  test_the_default_encoding_does_not_change_the_result (JsonToYamlRepeatTest.EncodingTests.test_the_default_encoding_does_not_change_the_result) (encoding='ascii') ... FAIL
test_ordinary_input (JsonToYamlRepeatTest.FixtureTests.test_ordinary_input) ... ok
test_smallest_input (JsonToYamlRepeatTest.FixtureTests.test_smallest_input) ... ok
test_each_precondition_is_set_up_by_its_source_lines (JsonToYamlRepeatTest.PreconditionTests.test_each_precondition_is_set_up_by_its_source_lines) ... ok
test_an_existing_target_is_never_overwritten (JsonToYamlRepeatTest.RepeatabilityTests.test_an_existing_target_is_never_overwritten) ... ok
test_earlier_runs_cannot_alter_a_later_result (JsonToYamlRepeatTest.RepeatabilityTests.test_earlier_runs_cannot_alter_a_later_result) ... ok
test_same_input_twice_in_fresh_state (JsonToYamlRepeatTest.RepeatabilityTests.test_same_input_twice_in_fresh_state) ... ok

======================================================================
FAIL: test_the_default_encoding_does_not_change_the_result (JsonToYamlRepeatTest.EncodingTests.test_the_default_encoding_does_not_change_the_result) (encoding='cp1252')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/home/user/python-scripts/JSON to YAML/JsonToYamlRepeatTest.py", line 398, in test_the_default_encoding_does_not_change_the_result
    self.check("default encoding %s (%s): exit code, ordinary.yaml"
    ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
               % (encoding, where), ORDINARY, (0, ORDINARY_YAML),
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
               (actual["exit code"], actual["files"].get("ordinary.yaml")))
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/user/python-scripts/JSON to YAML/JsonToYamlRepeatTest.py", line 253, in check
    self.assertEqual(expected, actual,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^
                     "%s: expected %r, actual %r" % (name, expected, actual))
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Tuples differ: (0, b[52 chars]Zo\\xEB\'s app"\nowner:\n  email: null\n  name[49 chars]2\n') != (0, b[52 chars]Zo\\xC3\\xAB\'s app"\nowner:\n  email: null\n [54 chars]2\n')

First differing element 1:
b'abo[48 chars]Zo\\xEB\'s app"\nowner:\n  email: null\n  name[48 chars] 2\n'
b'abo[48 chars]Zo\\xC3\\xAB\'s app"\nowner:\n  email: null\n [53 chars] 2\n'

  (0,
-  b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner'
?                                                            ^            ----

+  b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xC3\\xAB\'s app"\no'
?                                                            ^^^^^^

-  b':\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n')
?                                                                           ----- -

+  b'wner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion'
?    ++++

+  b': 2\n') : default encoding cp1252 (Windows (English)): exit code, ordinary.yaml: expected (0, b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'), actual (0, b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xC3\\xAB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n')

======================================================================
FAIL: test_the_default_encoding_does_not_change_the_result (JsonToYamlRepeatTest.EncodingTests.test_the_default_encoding_does_not_change_the_result) (encoding='ascii')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/home/user/python-scripts/JSON to YAML/JsonToYamlRepeatTest.py", line 398, in test_the_default_encoding_does_not_change_the_result
    self.check("default encoding %s (%s): exit code, ordinary.yaml"
    ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
               % (encoding, where), ORDINARY, (0, ORDINARY_YAML),
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
               (actual["exit code"], actual["files"].get("ordinary.yaml")))
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/user/python-scripts/JSON to YAML/JsonToYamlRepeatTest.py", line 253, in check
    self.assertEqual(expected, actual,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^
                     "%s: expected %r, actual %r" % (name, expected, actual))
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Tuples differ: (0, b'about: Converts JSON to YAML\ndebug:[110 chars]2\n') != ("raised UnicodeDecodeError: 'ascii' codec[68 chars]None)

First differing element 0:
0
"raised UnicodeDecodeError: 'ascii' codec[61 chars]128)"

- (0,
-  b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner'
-  b':\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n')
+ ("raised UnicodeDecodeError: 'ascii' codec can't decode byte 0xc3 in position "
+  '15: ordinal not in range(128)',
+  None) : default encoding ascii (POSIX/C locale with UTF-8 mode off, e.g. some servers): exit code, ordinary.yaml: expected (0, b'about: Converts JSON to YAML\ndebug: false\nname: "Zo\\xEB\'s app"\nowner:\n  email: null\n  name: Ann\nratio: 0.5\ntags:\n- web\n- api\nversion: 2\n'), actual ("raised UnicodeDecodeError: 'ascii' codec can't decode byte 0xc3 in position 15: ordinal not in range(128)", None)

----------------------------------------------------------------------
Ran 10 tests in 0.264s

FAILED (failures=2)
```
