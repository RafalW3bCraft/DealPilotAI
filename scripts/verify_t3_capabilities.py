"""Check wasm-tools' decoded component world, never raw binary string matches."""
import re
import sys
from pathlib import Path

EXPECTED_IMPORTS = {
    'host:tenant/tenant-context@2.0.0', 'host:interfaces/kv-store@2.4.0',
    'wasi:io/error@0.2.6', 'wasi:io/streams@0.2.6', 'wasi:cli/environment@0.2.6',
    'wasi:cli/exit@0.2.6', 'wasi:cli/stderr@0.2.6',
}


def verify(decoded):
    match = re.search(r'^world root \{\n([^}]+)\n\}', decoded, re.MULTILINE)
    if match is None:
        raise ValueError('Decoded component world required')
    entries = [line.strip() for line in match[1].splitlines() if line.strip()]
    imports = [line[7:-1] for line in entries if line.startswith('import ') and line.endswith(';')]
    exports = [line for line in entries if line.startswith('export ')]
    if (len(imports) != len(EXPECTED_IMPORTS) or set(imports) != EXPECTED_IMPORTS
            or exports != ['export z:dealpilot-procurement/contracts@0.1.0;']
            or len(entries) != len(imports) + len(exports)):
        raise ValueError('Unexpected component capabilities')


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    try:
        if len(args) != 1:
            raise ValueError('One decoded WIT file required')
        with Path(args[0]).open('rb') as file:
            raw = file.read(1_048_577)
        if len(raw) > 1_048_576:
            raise ValueError('Decoded WIT too large')
        verify(raw.decode('utf-8'))
        print('Terminal 3 component capability allowlist passed')
        return 0
    except (OSError, UnicodeError, ValueError):
        print('Terminal 3 component capability check failed', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
