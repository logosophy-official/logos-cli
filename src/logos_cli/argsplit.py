class ArgsSplitter:
    """Separa flags conhecidos de um REMAINDER cru.

    flags: {'--name': str, '--timeout': float}. split(rest) -> (values, restantes);
    tudo após '--' vai para os restantes sem interpretar.
    """

    def __init__(self, flags: dict):
        self._flags = flags

    def split(self, rest: list) -> tuple:
        values = {}
        remaining = []
        i = 0
        while i < len(rest):
            arg = rest[i]
            if arg == '--':
                remaining.extend(rest[i + 1:])
                break
            matched = False
            for flag, cast in self._flags.items():
                if arg == flag and i + 1 < len(rest):
                    values[flag.lstrip('-')] = cast(rest[i + 1])
                    i += 2
                    matched = True
                    break
                if arg.startswith(flag + '='):
                    values[flag.lstrip('-')] = cast(arg.split('=', 1)[1])
                    i += 1
                    matched = True
                    break
            if not matched:
                remaining.append(arg)
                i += 1
        return values, remaining
