"""Small, dependency-free LaTeX-to-Unicode renderer for terminal Markdown.

This deliberately renders a useful subset rather than pretending to be a full
TeX engine. Unknown commands are retained so information is never silently lost.
"""
from __future__ import annotations

import re
import unicodedata

SYMBOLS = {
    "pm": "±", "mp": "∓", "times": "×", "cdot": "·", "div": "÷",
    "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥", "neq": "≠", "ll": "≪", "gg": "≫",
    "approx": "≈", "equiv": "≡", "propto": "∝", "sim": "∼",
    "infty": "∞", "pi": "π", "alpha": "α", "beta": "β", "gamma": "γ",
    "delta": "δ", "Delta": "Δ", "eta": "η", "theta": "θ", "lambda": "λ", "Lambda": "Λ", "mu": "μ", "nu": "ν", "Omega": "Ω",
    "sigma": "σ", "tau": "τ", "omega": "ω", "phi": "φ", "Phi": "Φ", "epsilon": "ε", "sum": "∑",
    "int": "∫", "in": "∈", "to": "→", "rightarrow": "→", "uparrow": "↑", "Rightarrow": "⇒", "implies": "⇒", "ldots": "…", "cdots": "⋯", "checkmark": "✓",
    "sin": "sin", "cos": "cos", "tan": "tan", "log": "log", "ln": "ln", "max": "max",
    # Greek letters and common variants.
    "varepsilon": "ε", "zeta": "ζ", "vartheta": "ϑ", "iota": "ι", "kappa": "κ",
    "xi": "ξ", "omicron": "ο", "rho": "ρ", "varrho": "ϱ", "varsigma": "ς",
    "upsilon": "υ", "varphi": "ϕ", "chi": "χ", "psi": "ψ",
    "Gamma": "Γ", "Theta": "Θ", "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ",
    "Upsilon": "Υ", "Psi": "Ψ",
    # Relations, operators, calculus, sets, logic and arrows.
    "ne": "≠", "leqslant": "≤", "geqslant": "≥", "simeq": "≃", "cong": "≅",
    "asymp": "≍", "notin": "∉", "ni": "∋", "subset": "⊂", "supset": "⊃",
    "subseteq": "⊆", "supseteq": "⊇", "nsubseteq": "⊈",
    "cup": "∪", "cap": "∩", "setminus": "∖", "emptyset": "∅", "varnothing": "∅",
    "forall": "∀", "exists": "∃", "nexists": "∄", "neg": "¬", "land": "∧", "lor": "∨", "therefore": "∴", "because": "∵",
    "partial": "∂", "nabla": "∇", "Box": "□", "square": "□", "prod": "∏", "coprod": "∐", "oint": "∮",
    "iint": "∬", "iiint": "∭", "perp": "⊥", "parallel": "∥", "angle": "∠",
    "degree": "°", "circ": "∘", "bullet": "•", "ast": "∗", "star": "⋆",
    "langle": "⟨", "rangle": "⟩", "Vert": "‖", "lVert": "‖", "rVert": "‖",
    "vert": "|", "lvert": "|", "rvert": "|", "blacksquare": "∎", "qed": "∎",
    "oplus": "⊕", "otimes": "⊗", "hbar": "ℏ", "ell": "ℓ", "Re": "ℜ", "Im": "ℑ",
    "leftarrow": "←", "leftrightarrow": "↔", "Leftarrow": "⇐", "Leftrightarrow": "⇔",
    "iff": "⇔", "downarrow": "↓", "mapsto": "↦", "longrightarrow": "⟶",
    "Longrightarrow": "⟹", "Longleftarrow": "⟸", "Longleftrightarrow": "⟺",
    "vdots": "⋮", "ddots": "⋱", "dots": "…", "prime": "′",
    "min": "min", "lim": "lim", "limsup": "lim sup", "liminf": "lim inf",
    "exp": "exp", "arcsin": "arcsin", "arccos": "arccos", "arctan": "arctan",
    "sinh": "sinh", "cosh": "cosh", "tanh": "tanh", "det": "det", "gcd": "gcd",
    "deg": "deg", "dim": "dim", "ker": "ker", "arg": "arg", "inf": "inf", "sup": "sup",
}
SUPERSCRIPT = str.maketrans("0123456789+-=()in", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁱⁿ")
SUBSCRIPT = str.maketrans("0123456789+-=()aehijklmnoprstuvx", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ")


def group(source: str, pos: int) -> tuple[str, int] | None:
    """Read a balanced brace group; return None for incomplete streaming input."""
    while pos < len(source) and source[pos].isspace():
        pos += 1
    if pos >= len(source) or source[pos] != "{":
        return None
    start = pos + 1
    depth = 1
    pos += 1
    while pos < len(source):
        if source[pos] == "\\" and pos + 1 < len(source) and source[pos + 1] in "{}":
            pos += 2
            continue
        if source[pos] == "{":
            depth += 1
        elif source[pos] == "}":
            depth -= 1
            if depth == 0:
                return source[start:pos], pos + 1
        pos += 1
    return None


def bracket_group(source: str, pos: int) -> tuple[str, int] | None:
    """Read nested square brackets in optional arrow labels."""
    while pos < len(source) and source[pos].isspace():
        pos += 1
    if pos >= len(source) or source[pos] != "[":
        return None
    start, depth = pos + 1, 1
    pos += 1
    while pos < len(source):
        if source[pos] == "\\" and pos + 1 < len(source):
            pos += 2
            continue
        if source[pos] == "[":
            depth += 1
        elif source[pos] == "]":
            depth -= 1
            if depth == 0:
                return source[start:pos], pos + 1
        pos += 1
    return None


def annotated_arrow(source: str, pos: int, command: str) -> tuple[str, int] | None:
    cursor = pos
    while cursor < len(source) and source[cursor].isspace():
        cursor += 1
    below = None
    if cursor < len(source) and source[cursor] == "[":
        below = bracket_group(source, cursor)
        if below is None:
            return None
        cursor = below[1]
    above = group(source, cursor)
    if above:
        cursor = above[1]
    elif below is None:
        return None
    arrow = "⟶" if command == "xrightarrow" else "⟵"
    if above:
        arrow += " [above: " + unicode_math(above[0]).strip() + "]"
    if below:
        arrow += " [below: " + unicode_math(below[0]).strip() + "]"
    return arrow, cursor


def math_token(source: str, pos: int) -> tuple[str, int] | None:
    """Read one TeX argument, braced or a single token, if complete."""
    while pos < len(source) and source[pos].isspace():
        pos += 1
    if pos >= len(source) or source[pos] == "}":
        return None
    if source[pos] == "{":
        return group(source, pos)
    if source[pos] == "\\":
        match = re.match(r"\\[a-zA-Z]+|\\[^a-zA-Z]", source[pos:])
        return (match.group(), pos + len(match.group())) if match else None
    return source[pos], pos + 1


def script_math(value: str) -> str:
    result = []
    for char in value:
        if char.isascii() and char.isalpha():
            size = "CAPITAL" if char.isupper() else "SMALL"
            for prefix in ("MATHEMATICAL SCRIPT", "SCRIPT"):
                try:
                    char = unicodedata.lookup(f"{prefix} {size} {char.upper()}")
                    break
                except KeyError:
                    pass
        result.append(char)
    return "".join(result)


def bold_math(value: str) -> str:
    """Use mathematical bold glyphs where Unicode provides them."""
    result = []
    for char in value:
        name = unicodedata.name(char, "")
        if name.startswith(("LATIN ", "GREEK ")):
            name = "MATHEMATICAL BOLD " + name.split(" ", 1)[1].replace(" LETTER ", " ")
        elif name.startswith("DIGIT "):
            name = "MATHEMATICAL BOLD " + name
        else:
            result.append(char)
            continue
        try:
            result.append(unicodedata.lookup(name))
        except KeyError:
            result.append(char)
    return "".join(result)


def unicode_math(source: str) -> str:
    """Convert common TeX commands, nested groups, roots and fractions."""
    source = re.sub(r"₍\\(?:rm|mathrm)\s+([^₎]+)₎", lambda m: "_(" + m.group(1) + ")", source)
    source = re.sub(r"⁽\\⁾(mu|nu)(?![a-zA-Z])", lambda m: "^" + SYMBOLS[m.group(1)], source)
    source = re.sub(r"₍\\₎(mu|nu)(?![a-zA-Z])", lambda m: "_" + SYMBOLS[m.group(1)], source)
    out: list[str] = []
    i = 0
    while i < len(source):
        char = source[i]
        if char == "\\":
            match = re.match(r"\\([a-zA-Z]+|.)", source[i:])
            if not match:
                out.append(char)
                i += 1
                continue
            command = match.group(1)
            end = i + len(match.group(0))
            if command in ("xrightarrow", "xleftarrow"):
                arrow = annotated_arrow(source, end, command)
                if arrow:
                    out.append(arrow[0])
                    i = arrow[1]
                    continue
            elif command == "tag":
                argument = group(source, end)
                if argument:
                    out.append("(" + unicode_math(argument[0].strip().strip("$")).strip() + ")")
                    i = argument[1]
                    continue
            elif command == "begin":
                environment = group(source, end)
                if environment and environment[0] in ("matrix", "pmatrix", "bmatrix", "Bmatrix", "vmatrix", "Vmatrix"):
                    name, start = environment
                    close = source.find(r"\end{" + name + "}", start)
                    if close >= 0:
                        rows = re.split(r"\\\\(?:\[[^\]]*\])?", source[start:close])
                        body = "; ".join(", ".join(unicode_math(cell.strip()) for cell in row.split("&")) for row in rows)
                        left, right = {"matrix": ("[", "]"), "pmatrix": ("(", ")"),
                                       "bmatrix": ("[", "]"), "Bmatrix": ("{", "}"),
                                       "vmatrix": ("|", "|"), "Vmatrix": ("‖", "‖")}[name]
                        out.append(left + body + right)
                        i = close + len(r"\end{" + name + "}")
                        continue
            elif command in ("overset", "stackrel", "underset"):
                label = group(source, end)
                base = math_token(source, label[1]) if label else None
                if label and base:
                    direction = "below" if command == "underset" else "above"
                    out.append(f"{unicode_math(base[0])} [{direction}: {unicode_math(label[0])}]")
                    i = base[1]
                    continue
            elif command in ("frac", "dfrac", "tfrac"):
                numerator = math_token(source, end)
                denominator = math_token(source, numerator[1]) if numerator else None
                if numerator and denominator:
                    out.append(f"({unicode_math(numerator[0])})/({unicode_math(denominator[0])})")
                    i = denominator[1]
                    continue
            elif command == "underbrace":
                argument = group(source, end)
                if argument:
                    out.append(unicode_math(argument[0]) + "⏟")
                    i = argument[1]
                    continue
            elif command in ("vec", "hat", "widehat", "bar", "overline", "dot", "ddot", "tilde", "widetilde"):
                argument = math_token(source, end)
                if argument:
                    value = unicode_math(argument[0])
                    mark = {"vec": "⃗", "hat": "̂", "widehat": "̂", "bar": "̄", "overline": "̄",
                            "dot": "̇", "ddot": "̈", "tilde": "̃", "widetilde": "̃"}[command]
                    # Mark every character for a multi-character overline; other
                    # accents use a parenthesized base so their scope is visible.
                    if command == "overline" and len(value) > 1:
                        out.append("".join(c + mark for c in value))
                    else:
                        out.append((value if len(value) == 1 else "(" + value + ")") + mark)
                    i = argument[1]
                    continue
            elif command == "sqrt":
                index = ""
                if end < len(source) and source[end] == "[":
                    close = source.find("]", end + 1)
                    if close >= 0:
                        index = unicode_math(source[end + 1:close])
                        end = close + 1
                radicand = group(source, end)
                if radicand:
                    value = unicode_math(radicand[0])
                    out.append(("√" if not index else index + "√") + (value if len(value) == 1 else f"({value})"))
                    i = radicand[1]
                    continue
            elif command == "mathcal":
                argument = math_token(source, end)
                if argument:
                    out.append(script_math(unicode_math(argument[0])))
                    i = argument[1]
                    continue
            elif command == "mathbb":
                argument = group(source, end)
                if argument and argument[0] in ("N", "Z", "Q", "R", "C", "P"):
                    out.append({"N": "ℕ", "Z": "ℤ", "Q": "ℚ", "R": "ℝ", "C": "ℂ", "P": "ℙ"}[argument[0]])
                    i = argument[1]
                    continue
            elif command in ("text", "textrm", "textbf", "textit", "mathrm", "mathbf", "mathit", "mathsf", "mathtt", "operatorname", "boxed", "boldsymbol", "bm"):
                argument = group(source, end)
                # TeX also permits a single unbraced token, e.g. \mathrm m.
                if argument is None and command in ("mathrm", "mathbf", "mathit", "mathsf", "mathtt", "boldsymbol", "bm"):
                    pos = end
                    while pos < len(source) and source[pos].isspace():
                        pos += 1
                    if pos < len(source) and source[pos] not in "{}\\":
                        argument = (source[pos], pos + 1)
                if argument:
                    value = unicode_math(argument[0])
                    out.append(bold_math(value) if command in ("boldsymbol", "bm") else value)
                    i = argument[1]
                    continue
            if command in SYMBOLS:
                out.append(SYMBOLS[command])
                if command in ("langle", "lVert", "lvert"):
                    while end < len(source) and source[end] in " \t":
                        end += 1
            elif command in ("left", "right", "middle", "big", "Big", "bigg", "Bigg", "bigl", "bigr", "Bigl", "Bigr", "biggl", "biggr", "Biggl", "Biggr"):
                if end < len(source) and source[end] == ".":
                    end += 1  # Invisible delimiter, not a literal period.
            elif command == "rm":
                while end < len(source) and source[end].isspace():
                    end += 1
            elif command in ("displaystyle", "textstyle", "scriptstyle", "limits", "nolimits", "!"):
                pass
            elif command in (",", ";", ":", " ", "quad", "qquad", "enspace"):
                out.append("  " if command == "qquad" else " ")
            elif command == "|":
                out.append("‖")
            elif command in ("{", "}", "_", "%", "$", "#"):
                out.append(command)
            else:
                out.append("\\" + command)
                argument = group(source, end)
                if argument:
                    out.append(source[end:argument[1]])
                    end = argument[1]
            i = end
        elif char in "^_":
            argument = group(source, i + 1)
            if argument:
                value, end = argument
            elif i + 1 < len(source) and source[i + 1] == "\\":
                command = re.match(r"\\[a-zA-Z]+", source[i + 1:])
                if command:
                    value, end = command.group(), i + 1 + len(command.group())
                else:
                    value, end = source[i + 1], i + 2
            elif i + 1 < len(source) and source[i + 1] == "(" and ")" in source[i + 2:]:
                end = source.index(")", i + 2) + 1
                value = source[i + 2:end - 1]
            elif i + 1 < len(source):
                value, end = source[i + 1], i + 2
            else:
                out.append(char)
                i += 1
                continue
            value = unicode_math(value)
            table = SUPERSCRIPT if char == "^" else SUBSCRIPT
            translated = value.translate(table)
            # Do not silently lose unsupported superscripts/subscripts.
            if all(a != b for a, b in zip(value, translated)):
                out.append(translated)
            elif any("GREEK" in unicodedata.name(c, "") for c in value):
                out.append(char + (value if len(value) == 1 else "(" + value + ")"))
            else:
                out.append("^(" + value + ")" if char == "^" and "/" in value else
                           "⁽" + value + "⁾" if char == "^" else "₍" + value + "₎")
            i = end
        elif char == "{":
            argument = group(source, i)
            if argument:
                out.append(unicode_math(argument[0]))
                i = argument[1]
            else:
                out.append(char)
                i += 1
        else:
            out.append(" " if char in "\r\n\t" else char)
            i += 1
    return "".join(out)


def cell_width(text: str) -> int:
    """Measure terminal cells, including wide CJK and combining characters."""
    return sum(0 if unicodedata.combining(c) or unicodedata.category(c) in ("Cc", "Cf", "Mn", "Me") else 2 if unicodedata.east_asian_width(c) in ("W", "F") else 1 for c in text)


def display_math(source: str) -> str:
    """Render a top-level fraction as a readable multi-line terminal fraction."""
    source = source.strip()
    if source.startswith(r"\boxed"):
        argument = group(source, len(r"\boxed"))
        if argument:
            lines = display_math(argument[0]).splitlines() or [""]
            width = max(map(cell_width, lines))
            boxed = ["┌" + "─" * (width + 2) + "┐", *["│ " + line + " " * (width - cell_width(line)) + " │" for line in lines], "└" + "─" * (width + 2) + "┘"]
            suffix = source[argument[1]:].strip()
            if suffix:
                boxed[len(boxed) // 2] += " " + unicode_math(suffix)
            return "\n".join(boxed)
    # Multiple fractions are clearer and more consistent on one baseline.
    # Count nested fractions too, but ignore incomplete streaming input.
    fractions = 0
    for token in re.finditer(r"(?<!\\)\\(?:frac|dfrac|tfrac)(?![a-zA-Z])", source):
        numerator = group(source, token.end())
        if numerator and group(source, numerator[1]):
            fractions += 1
    if fractions > 1:
        return unicode_math(source)
    # A fraction inside a root or another group must stay inside that group.
    depth = 0
    match = None
    for token in re.finditer(r"\\[a-zA-Z]+|\\.|[{}]", source):
        value = token.group()
        if value == "{":
            depth += 1
        elif value == "}":
            depth = max(0, depth - 1)
        elif depth == 0 and value in (r"\frac", r"\dfrac", r"\tfrac"):
            match = token
            break
    if match:
        numerator = group(source, match.end())
        denominator = group(source, numerator[1]) if numerator else None
        if numerator and denominator:
            prefix = unicode_math(source[:match.start()]).strip()
            suffix = unicode_math(source[denominator[1]:]).strip()
            top = unicode_math(numerator[0]).strip()
            bottom = unicode_math(denominator[0]).strip()
            width = max(cell_width(top), cell_width(bottom), 1)
            lead = prefix + " " if prefix else ""
            def center(text: str) -> str:
                spare = width - cell_width(text)
                return " " * (spare // 2) + text + " " * (spare - spare // 2)
            indent = " " * cell_width(lead)
            return "\n".join((indent + center(top), lead + "─" * width + (" " + suffix if suffix else ""), indent + center(bottom)))
    return unicode_math(source.strip())


# Code fences and spans are consumed first, so examples containing TeX stay literal.
PARTS = re.compile(
    r"(?P<fence>^ {0,3}(?P<marker>`{3,}|~{3,})[^\n]*\n.*?^ {0,3}(?P=marker)[ \t]*(?:\n|$)"
    r"|^ {0,3}(?:`{3,}|~{3,})[^\n]*\n[\s\S]*\Z)"
    r"|(?P<code>`+[^`\n]*`+)"
    r"|(?P<display>\\\[.*?\\\]|\$\$.*?\$\$)"
    r"|(?P<inline>\\\(.*?\\\)|(?<![\\\$])\$(?![\s\$])[^\n$]*?(?<![\s\\])\$(?![\d\$]))"
    r"|(?P<matrix>(?<!\\)\\begin\{(?P<matrix_name>matrix|pmatrix|bmatrix|Bmatrix|vmatrix|Vmatrix)\}.*?\\end\{(?P=matrix_name)\})"
    r"|(?P<raw_style>(?<!\\)\\(?:boldsymbol|bm)(?![a-zA-Z])\s*(?:\{|[^\s{}\\]))"
    r"|(?P<raw_size>(?<!\\)\\(?:biggl|biggr|Biggl|Biggr|bigg|Bigg|bigl|bigr|Bigl|Bigr|big|Big)(?![a-zA-Z]))"
    r"|(?P<boxed>(?<!\\)\\boxed\s*\{)"
    r"|(?P<raw_norm>(?<!\\)\\\|)"
    r"|(?P<raw_arrow>(?<!\\)\\(?:xrightarrow|xleftarrow)(?![a-zA-Z]))"
    r"|(?P<raw_tag>(?<!\\)\\tag(?![a-zA-Z]))"
    r"|(?P<raw_rm_subscript>₍\\(?:rm|mathrm)\s+[^₎]+₎)"
    r"|(?P<raw_rm>(?<!\\)\\rm(?=\s)\s+)"
    r"|(?P<raw_annotation>(?<!\\)\\(?:overset|stackrel|underset)(?![a-zA-Z]))"
    r"|(?P<raw_atom>(?<!\\)\\(?:tfrac|dfrac|frac|widehat|widetilde|overline|vec|hat|bar|dot|ddot|tilde|mathcal)(?![a-zA-Z]))"
    r"|(?P<group_command>(?<!\\)\\(?:vec|underbrace|hat|widehat|bar|overline|dot|ddot|tilde|widetilde|mathbb|sqrt|frac|dfrac|tfrac)\s*\{)"
    r"|(?P<fraction_exponent>⁽[-+−]?[0-9]+/[0-9]+⁾)"
    r"|(?P<nested_subscript>₍[^₍₎]*₍[^₍₎]*₎[^₍₎]*₎)"
    r"|(?P<broken_index>(?:⁽\\⁾|₍\\₎)(?:mu|nu)(?![a-zA-Z]))"
    r"|(?P<greek_index>⁽[α-ωΑ-Ω]+⁾|₍[α-ωΑ-Ω]+₎)"
    # Only replace known commands outside delimiters; unknown commands and
    # ordinary Markdown remain untouched.
    r"|(?P<raw_command>(?<!\\)\\(?:" + "|".join(sorted(SYMBOLS, key=len, reverse=True)) + r")(?![a-zA-Z]))"
    r"|(?P<raw_greek_subscript>(?<=[a-zA-Zα-ωΑ-Ω∂∇])_(?:[α-ωΑ-Ω]|\([α-ωΑ-Ω]+\)))"
    r"|(?P<raw_subscript>(?<=[a-zA-Zα-ωΑ-Ω])_\([a-zA-Z0-9+\-=]+\))",
    re.MULTILINE | re.DOTALL,
)


def math_code_block(source: str) -> str:
    # Textual's Markdown fence draws indent guides for ordinary leading spaces.
    # Non-breaking spaces keep the same cell width without spurious │ glyphs.
    lines = display_math(source).split("\n")
    lines = [re.sub(r"^ +", lambda match: "\N{NO-BREAK SPACE}" * len(match.group()), line) for line in lines]
    return "\n\n```lchat-math\n" + "\n".join(lines) + "\n```\n\n"


def render_math_in_markdown(text: str) -> str:
    """Convert math delimiters outside code, preserving other Markdown."""
    output: list[str] = []
    position = 0
    for match in PARTS.finditer(text):
        if match.start() < position:
            continue
        output.append(text[position:match.start()])
        raw = match.group()
        position = match.end()
        if match.group("fence") is not None or match.group("code") is not None:
            output.append(raw)
        elif match.group("matrix") is not None:
            output.append(unicode_math(raw))
        elif match.group("raw_style") is not None:
            if raw.endswith("{"):
                argument = group(text, match.end() - 1)
                if argument is None:
                    output.append(raw)
                    continue
                position = argument[1]
            output.append(unicode_math(text[match.start():position]))
        elif match.group("raw_size") is not None:
            pass
        elif match.group("raw_norm") is not None:
            output.append("‖")
        elif match.group("raw_arrow") is not None:
            arrow = annotated_arrow(text, position, raw[1:])
            if arrow:
                position = arrow[1]
                output.append(re.sub(r"([\\`*_{}<>])", r"\\\1", arrow[0]))
            else:
                output.append(raw)
        elif match.group("raw_tag") is not None:
            argument = group(text, position)
            if argument:
                position = argument[1]
                output.append(unicode_math(text[match.start():position]))
            else:
                output.append(raw)
        elif match.group("raw_rm_subscript") is not None:
            value = re.sub(r"^₍\\(?:rm|mathrm)\s+", "", raw)[:-1]
            output.append(r"\_(" + value + ")")
        elif match.group("raw_rm") is not None:
            pass
        elif match.group("raw_annotation") is not None:
            label = group(text, position)
            base = math_token(text, label[1]) if label else None
            if label and base:
                position = base[1]
                output.append(unicode_math(text[match.start():position]))
            else:
                output.append(raw)
        elif match.group("raw_atom") is not None:
            argument = math_token(text, position)
            if argument:
                end = argument[1]
                if raw[1:] in ("frac", "dfrac", "tfrac"):
                    denominator = math_token(text, end)
                    if denominator:
                        end = denominator[1]
                    else:
                        output.append(raw)
                        continue
                position = end
                output.append(unicode_math(text[match.start():position]))
            else:
                output.append(raw)
        elif match.group("boxed") is not None:
            argument = group(text, match.start() + len(r"\boxed"))
            if argument is None:
                output.append(text[match.start():])
                position = len(text)
                break
            else:
                position = argument[1]
                output.append(math_code_block(text[match.start():position]))
        elif match.group("group_command") is not None:
            command_end = text.index("{", match.start())
            argument = group(text, command_end)
            if argument is None:
                output.append(raw)
            else:
                position = argument[1]
                command = text[match.start() + 1:command_end].strip()
                if command in ("frac", "dfrac", "tfrac"):
                    denominator = group(text, position)
                    if denominator:
                        position = denominator[1]
                output.append(unicode_math(text[match.start():position]))
        elif match.group("fraction_exponent") is not None:
            output.append("^(" + raw[1:-1] + ")")
        elif match.group("nested_subscript") is not None:
            value = raw.translate(str.maketrans("₍₎₀₁₂₃₄₅₆₇₈₉₊₋₌ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ", "()0123456789+-=aehijklmnoprstuvx"))
            output.append(r"\_(" + value[1:-1].replace("(", r"\_(") + ")")
        elif match.group("broken_index") is not None:
            symbol = SYMBOLS[raw[3:]]
            output.append(("^" + symbol) if raw[0] == "⁽" else (r"\_" + symbol))
        elif match.group("greek_index") is not None:
            value = raw[1:-1]
            output.append(("^" if raw[0] == "⁽" else r"\_") + (value if len(value) == 1 else "(" + value + ")"))
        elif match.group("display") is not None:
            output.append(math_code_block(raw[2:-2]))
        elif match.group("raw_command") is not None:
            output.append(SYMBOLS[raw[1:]])
            if raw[1:] in ("langle", "lVert", "lvert"):
                while position < len(text) and text[position] in " \t":
                    position += 1
        elif match.group("raw_greek_subscript") is not None:
            output.append(r"\_" + raw[1:])
        elif match.group("raw_subscript") is not None:
            value = raw[2:-1]
            translated = value.translate(SUBSCRIPT)
            output.append(translated if all(a != b for a, b in zip(value, translated)) else "₍" + value + "₎")
        else:
            value = unicode_math(raw[2:-2] if raw.startswith("\\(") else raw[1:-1])
            output.append(re.sub(r"([\\`*_{}\[\]<>])", r"\\\1", value))
    output.append(text[position:])
    return "".join(output)
