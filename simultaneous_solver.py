#!/usr/bin/env python3
"""Simultaneous (linear) equations solver.

Type equations the way you'd write them, e.g.  2x + 3y = 12
Any number of unknowns, exact fractions, standard library only.
"""

import re
from fractions import Fraction

MAX_LENGTH = 200

# Phone keyboards and copy-paste love to sneak these in.
LOOKALIKES = str.maketrans({
    "−": "-", "–": "-", "—": "-",
    "×": "*", "·": "*", "÷": "/",
    "²": "^2", "³": "^3",
    "[": "(", "]": ")", "{": "(", "}": ")",
})

#                    number              letter   operator          anything else
TOKEN = re.compile(r"(\d+(?:\.\d*)?|\.\d+)|([a-z])|(\*\*|[-+*/()^])|(\S)")

HELP = """
Type one equation per line, then press Enter on an empty line.
    2x + 3y = 12
    x - y = 1

Also fine:  0.5x + y/3 = 4    2(x + 1) = 3y    x + y + z = 6

Commands:  solve  steps  undo  clear  help  quit
"""


class EquationError(Exception):
    """A problem with what was typed. The message is shown to the user."""


# ---------- Reading equations ----------
# One side of an equation is stored as a dictionary:
#     2x - y + 5   ->   {"x": 2, "y": -1, "": 5}

def combine(a, b, sign=1):
    total = dict(a)
    for name, value in b.items():
        total[name] = total.get(name, 0) + sign * value
    return total


def scale(side, factor):
    return {name: value * factor for name, value in side.items()}


def is_number(side):
    return not any(value for name, value in side.items() if name)


def multiply(a, b):
    if is_number(a):
        return scale(b, a.get("", 0))
    if is_number(b):
        return scale(a, b.get("", 0))
    raise EquationError("Unknowns multiplied together (like xy) aren't linear.")


def divide(a, b):
    if not is_number(b):
        raise EquationError("Dividing by an unknown (like 1/x) isn't linear.")
    if not b.get("", 0):
        raise EquationError("That divides by zero.")
    return scale(a, 1 / b[""])


class Parser:
    """A tiny recursive-descent parser. No eval(), so input can't run code."""

    def __init__(self, text):
        self.tokens = []
        for number, letter, operator, junk in TOKEN.findall(text):
            if junk:
                raise EquationError(f"I don't understand the character '{junk}'.")
            kind = "num" if number else "var" if letter else "op"
            self.tokens.append((kind, number or letter or operator))
        self.pos = 0

    def peek(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None, None

    def take(self):
        token = self.peek()
        self.pos += 1
        return token

    def check_stray_number(self):
        kind, value = self.peek()
        if kind == "num":
            raise EquationError(f"Stray number '{value}'. Write 2x, not x2 "
                                "(or is a + or - missing?)")

    def parse(self):
        side = self.expression()
        self.check_stray_number()
        if self.peek()[0]:
            raise EquationError("There's a ')' with no matching '('.")
        return side

    def expression(self):                 # terms joined by + and -
        total = self.term()
        while self.peek()[1] in ("+", "-"):
            sign = 1 if self.take()[1] == "+" else -1
            total = combine(total, self.term(), sign)
        return total

    def term(self):                       # joined by *, / or nothing (2x)
        result = self.factor()
        while True:
            kind, value = self.peek()
            if value in ("*", "/"):
                self.take()
                operation = multiply if value == "*" else divide
                result = operation(result, self.factor())
            elif kind == "var" or value == "(":
                result = multiply(result, self.factor())
            else:
                return result

    def factor(self):                     # a number, a letter or (brackets)
        kind, value = self.take()
        if value == "-":
            return scale(self.factor(), -1)
        if value == "+":
            return self.factor()
        if kind == "num":
            side = {"": Fraction(value)}
        elif kind == "var":
            side = {value: Fraction(1)}
        elif value == "(":
            side = self.expression()
            self.check_stray_number()
            if self.take()[1] != ")":
                raise EquationError("A '(' is never closed.")
        elif kind is None:
            raise EquationError("One side ends too early. Something's missing.")
        else:
            raise EquationError(f"I didn't expect '{value}' there.")
        if self.peek()[1] in ("^", "**"):
            raise EquationError("Powers (like x^2) aren't linear.")
        return side


def parse_equation(text):
    """'2x + 1 = y' -> ({'x': 2, 'y': -1}, -1): coefficients, right-hand number."""
    text = text.translate(LOOKALIKES).lower().replace("==", "=")
    text = text.strip().rstrip(".?")
    if len(text) > MAX_LENGTH:
        raise EquationError("That's too long. Split it into simpler equations.")
    if "=" not in text:
        raise EquationError("There's no '=' sign. Type 'help' for examples.")
    if text.count("=") > 1:
        raise EquationError("Too many '=' signs. Put a comma between equations.")
    left, right = text.split("=")
    if not left.strip() or not right.strip():
        raise EquationError("Something is missing on one side of the '='.")
    coeffs = combine(Parser(left).parse(), Parser(right).parse(), -1)
    rhs = -coeffs.pop("", 0)
    if not coeffs:
        raise EquationError("There's no unknown (letter) in that equation.")
    if not any(coeffs.values()):
        verdict = "always true" if rhs == 0 else "impossible"
        raise EquationError(f"The letters cancel out, leaving something {verdict}.")
    return coeffs, rhs


def split_line(line):
    """Allow several equations on one line, separated by , or ;"""
    line = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", line)     # 1,000 -> 1000
    return [part for part in re.split(r"[;,]", line) if part.strip()]


# ---------- Solving ----------

def solve(equations):
    """Gauss-Jordan elimination using exact fractions."""
    names = sorted({name for coeffs, _ in equations for name in coeffs})
    rows = [[Fraction(coeffs.get(n, 0)) for n in names] + [Fraction(rhs)]
            for coeffs, rhs in equations]
    pivots, steps = [], []

    def log(action, i):
        left = linear_text(zip(rows[i], names))
        steps.append(f"{action:<16} ->  {left} = {rows[i][-1]}")

    for col in range(len(names)):
        top = len(pivots)
        found = next((i for i in range(top, len(rows)) if rows[i][col]), None)
        if found is None:
            continue
        if found != top:
            rows[top], rows[found] = rows[found], rows[top]
            log(f"swap E{top + 1}, E{found + 1}", top)
        lead = rows[top][col]
        if lead != 1:
            rows[top] = [v / lead for v in rows[top]]
            log(f"E{top + 1} / ({lead})", top)
        for i, row in enumerate(rows):
            factor = row[col]
            if i != top and factor:
                rows[i] = [a - factor * b for a, b in zip(row, rows[top])]
                log(f"E{i + 1} - ({factor})E{top + 1}", i)
        pivots.append(col)
    return names, rows, pivots, steps


# ---------- Showing results ----------

def linear_text(pairs):
    """[(2, 'x'), (-1, 'y'), (5, '')] -> '2x - y + 5'"""
    text = ""
    for value, name in pairs:
        if not value:
            continue
        size = abs(value)
        if name and size == 1:
            body = name
        elif name and size.denominator != 1:
            body = f"({size}){name}"
        else:
            body = f"{size}{name}"
        if text:
            text += (" - " if value < 0 else " + ") + body
        else:
            text = ("-" if value < 0 else "") + body
    return text or "0"


def equation_text(coeffs, rhs):
    return f"{linear_text((coeffs[n], n) for n in sorted(coeffs))} = {rhs}"


def describe(value):
    if value.denominator == 1:
        return str(value)
    try:
        return f"{value}   (about {float(value):.6g})"
    except OverflowError:
        return str(value)


def report(equations):
    """Print the answer and return the working."""
    names, rows, pivots, steps = solve(equations)
    rank = len(pivots)

    if any(row[-1] for row in rows[rank:]):
        print("\nNO SOLUTION: these equations contradict each other.")
    elif rank < len(names):
        free = [c for c in range(len(names)) if c not in pivots]
        print("\nINFINITELY MANY SOLUTIONS:")
        for row, col in zip(rows, pivots):
            pairs = [(row[-1], "")] + [(-row[c], names[c]) for c in free]
            print(f"    {names[col]} = {linear_text(pairs)}")
        print(f"    where {', '.join(names[c] for c in free)} can be any number.")
    else:
        values = {names[col]: rows[i][-1] for i, col in enumerate(pivots)}
        print("\nSOLUTION:")
        for name, value in values.items():
            print(f"    {name} = {describe(value)}")
        print("\nCheck (answers put back in):")
        for coeffs, rhs in equations:
            shown = linear_text((coeffs[n], f"({values[n]})") for n in sorted(coeffs))
            ok = sum(coeffs[n] * values[n] for n in coeffs) == rhs
            print(f"    {shown} = {rhs}   {'OK' if ok else 'MISMATCH'}")
    return steps


# ---------- The conversation ----------

def main():
    print("=== Simultaneous Equations Solver ===")
    print(HELP)
    equations, last_steps = [], None

    while True:
        line = input(f"Equation {len(equations) + 1}: ").strip()
        command = line.lower()

        if command in ("quit", "exit", "q"):
            break
        elif command == "help":
            print(HELP)
        elif command == "steps":
            if last_steps is None:
                print("Solve something first, then type 'steps' to see how.")
            else:
                print("Working for your last answer (E1 = equation 1):")
                for step in last_steps or ["None needed, it was already solved."]:
                    print("   ", step)
        elif command == "undo":
            if equations:
                print("Removed:", equation_text(*equations.pop()))
            else:
                print("Nothing to undo.")
        elif command == "clear":
            equations.clear()
            print("Cleared.")
        elif command in ("", "solve"):
            unknowns = sorted({n for coeffs, _ in equations for n in coeffs})
            if not equations:
                print("Type an equation first ('help' shows examples).")
            elif command == "" and len(equations) < len(unknowns):
                print(f"  {len(unknowns)} unknowns ({', '.join(unknowns)}) but "
                      f"only {len(equations)} equation(s).\n"
                      "  Add another, or type 'solve' for the general answer.")
            else:
                last_steps = report(equations)
                equations.clear()
                print("\nType 'steps' for the working, or start a new problem.\n")
        else:
            # All or nothing, so a typo never leaves half a line saved.
            parts, parsed = split_line(line), []
            try:
                for part in parts:
                    parsed.append(parse_equation(part))
            except EquationError as error:
                where = f" (in '{part.strip()}')" if len(parts) > 1 else ""
                print(f"  ! {error}{where}")
            else:
                for coeffs, rhs in parsed:
                    equations.append((coeffs, rhs))
                    print("  got:", equation_text(coeffs, rhs))
    print("Bye!")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nBye!")
