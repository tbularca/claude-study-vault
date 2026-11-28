"""Helpers for the per-note check files in .verificare/.

Every check file starts with `from lib import *` and then records checks:

    eq("§2 log2 32", sp.log(32, 2), 5)        # computed value vs the note
    true("§3 a > b", 7 > 3)                    # a condition that must hold
    solset("§7 x^2=4", sp.Eq(x**2, 4), FS(-2, 2))

Each helper appends (ok, label, computed, expected) to RESULTS; run.py
prints the failures. Needs sympy (the vault-verify venv).

The short names exported here (x, R, FS, Iv, U, np_...) are deliberate:
check files use them like math notation, so they stay short.
"""

import os as _os  # underscore: not exported by `from lib import *`
import subprocess
import tempfile

import sympy as sp
from sympy import (
    S,
    Symbol,
    symbols,
    sqrt,
    Rational as R,
    pi,
    E,
    I,
    oo,
    sin,
    cos,
    tan,
    atan,
    asin,
    acos,
    log,
    exp,
    limit,
    diff,
    integrate,
    Matrix,
    simplify,
    factorial,
    binomial,
    summation,
    solve,
    factor,
    apart,
    expand,
    nsimplify,
    Abs,
    floor,
    Sum,
    cbrt,
    root,
    re,
    im,
    arg,
)

# --- Shared symbols and shorthands ------------------------------------------

x, y, z, n, k, t, m, a, b, c = symbols("x y z n k t m a b c")
np_ = Symbol("n", integer=True, positive=True)  # n as a natural number, for sequences

Iv = sp.Interval  # Iv(0, 1) = [0, 1]
U = sp.Union
FS = sp.FiniteSet  # FS(1, 2) = {1, 2}

# Every check appends (ok, label, computed, expected) here; run.py reads it.
RESULTS = []

DEFAULT_TOLERANCE = 1e-9  # numeric comparisons: |difference| below this counts as equal
DIGITS = "0123456789ABCDEF"  # digits for bases up to 16


# --- Comparing values -------------------------------------------------------


def _contains_text(value) -> bool:
    """True for a string, or a tuple/list holding a string."""
    if isinstance(value, str):
        return True
    return isinstance(value, (tuple, list)) and any(
        isinstance(item, str) for item in value
    )


def _same(computed, expected, tol=DEFAULT_TOLERANCE) -> bool:
    """Compare two values: exactly for text, symbolically or numerically otherwise.

    Order of attempts: text equality; element by element for sequences;
    sympy equality; simplify(difference) == 0; numeric difference < tol.
    """
    if _contains_text(computed) or isinstance(expected, str):
        return computed == expected

    if isinstance(computed, (tuple, list)) and isinstance(expected, (tuple, list)):
        return len(computed) == len(expected) and all(
            _same(left, right, tol) for left, right in zip(computed, expected)
        )

    computed, expected = S(computed), S(expected)
    try:
        if computed == expected:
            return True
        difference = simplify(computed - expected)
        if difference == 0:
            return True
        if difference.is_number:
            return abs(complex(difference.evalf())) < tol
    except Exception:
        pass  # sympy could not handle it symbolically; fall back to numbers

    try:
        return abs(complex(computed.evalf()) - complex(expected.evalf())) < tol
    except Exception:
        return False


# --- Recording checks -------------------------------------------------------


def eq(label, computed, expected, tol=DEFAULT_TOLERANCE):
    """Check that a computed value equals the value written in the note."""
    ok = _same(computed, expected, tol)
    RESULTS.append((ok, label, computed, expected))
    return ok


def true(label, cond):
    """Check that a condition holds."""
    RESULTS.append((bool(cond), label, cond, True))


def setsame(label, computed, expected):
    """Check that two collections hold the same values, ignoring order."""

    def as_exact_set(values):
        return {nsimplify(value) for value in values}

    ok = as_exact_set(computed) == as_exact_set(expected)
    RESULTS.append((ok, label, computed, expected))


def solset(label, rel, expected, var=None):
    """Check the real solution set of an (in)equation, or of a system of them.

    rel is one relation or a list of relations (solved together, as an
    intersection); expected is the set from the note (FS, Iv, U...).
    """
    var = var or x
    relations = rel if isinstance(rel, (list, tuple)) else [rel]

    solutions = sp.S.Reals
    for relation in relations:
        solutions = solutions.intersect(sp.solveset(relation, var, sp.S.Reals))

    # Turn floats and unsimplified numbers into exact forms, so they compare cleanly.
    try:
        solutions = solutions.replace(
            lambda expr: expr.is_number and not expr.is_Integer,
            lambda expr: nsimplify(sp.simplify(expr)),
        )
    except Exception:
        pass  # leave the set as sympy returned it

    # The sets are equal when nothing lies in exactly one of them.
    try:
        ok = sp.simplify(solutions.symmetric_difference(expected)) == sp.S.EmptySet
    except Exception:
        ok = False
    RESULTS.append((ok, label, solutions, expected))


def first_n(label, cond, expected, start=1, upto=10**6):
    """Check the first natural number n (from start) for which cond(n) holds.

    Stops at upto, so a condition that never holds cannot loop forever.
    """
    candidate = start
    while candidate < upto and not cond(candidate):
        candidate += 1
    RESULTS.append((candidate == expected, label, candidate, expected))


# --- Number bases -----------------------------------------------------------


def to_base(nr, b, frac_digits=0):
    """Write a non-negative number in base b (2..16).

    frac_digits > 0 adds that many digits after a comma (Romanian decimal mark).
    Example: to_base(R(5, 2), 2, 2) == "10,10".
    """
    integer_part = int(nr)
    result = "0" if integer_part == 0 else ""
    while integer_part > 0:
        result = DIGITS[integer_part % b] + result
        integer_part //= b

    fraction = sp.Rational(nr) - int(nr)
    if frac_digits:
        result += ","
        for _ in range(frac_digits):
            fraction *= b
            digit = int(fraction)
            result += DIGITS[digit]
            fraction -= digit
    return result


def from_base(s, b):
    """Read a number written in base b, with an optional comma fraction.

    Example: from_base("10,1", 2) == 5/2. Returns an exact sympy number.
    """
    s = s.upper()
    integer_digits, _, fraction_digits = s.partition(",")
    value = sp.Integer(int(integer_digits, b)) if integer_digits else sp.Integer(0)
    for position, digit in enumerate(fraction_digits, 1):
        # int(digit, 16) reads any digit 0-F; the base only sets its weight.
        value += sp.Rational(int(digit, 16), b**position)
    return value


# --- C++ programs -----------------------------------------------------------

CPP_RUN_TIMEOUT_SECONDS = 5
MAX_ERROR_CHARS = 150  # compiler errors are cut to this length


def cpp(label, code, expected, stdin="", std="c++17", expect_compile_error=False):
    """Compile a C++ program and compare its standard output with the note.

    expect_compile_error=True checks instead that the code does NOT compile
    (e.g. a wrong call the note says the compiler rejects).
    """
    with tempfile.TemporaryDirectory() as work_dir:
        source = _os.path.join(work_dir, "t.cpp")
        executable = _os.path.join(work_dir, "t")
        with open(source, "w") as file:
            file.write(code)

        compiled = subprocess.run(
            ["g++", f"-std={std}", "-O0", "-w", source, "-o", executable],
            capture_output=True,
            text=True,
        )

        if expect_compile_error:
            ok = compiled.returncode != 0
            outcome = "eroare de compilare" if ok else "compileaza"
            RESULTS.append((ok, label, outcome, "eroare de compilare"))
            return ok

        if compiled.returncode != 0:
            first_error = compiled.stderr.strip().splitlines()[0][:MAX_ERROR_CHARS]
            RESULTS.append((False, label, "NU compileaza: " + first_error, expected))
            return False

        try:
            run = subprocess.run(
                [executable],
                input=stdin,
                capture_output=True,
                text=True,
                timeout=CPP_RUN_TIMEOUT_SECONDS,
                cwd=work_dir,
            )
            output = run.stdout.strip()
        except subprocess.TimeoutExpired:
            output = "TIMEOUT (bucla infinita?)"

        ok = output == str(expected).strip()
        RESULTS.append((ok, label, output, expected))
        return ok


def cpp_loops_forever(label, code, expected_infinite=True, limit_iter=100000):
    """Check whether a loop fragment runs forever.

    Wraps the fragment in main() and puts an iteration counter at the start
    of its first block: past limit_iter iterations the program prints "INF"
    and stops; a loop that ends prints "FIN".
    """
    counter_guard = "{ if(++__it>" + str(limit_iter) + '){cout<<"INF";return 0;}'
    program = (
        "#include <iostream>\nusing namespace std;\nint main(){ long long __it=0; "
        + code.replace("{", counter_guard, 1)  # only the first "{": the loop body
        + ' cout<<"FIN"; }'
    )
    expected = "INF" if expected_infinite else "FIN"

    with tempfile.TemporaryDirectory() as work_dir:
        source = _os.path.join(work_dir, "t.cpp")
        executable = _os.path.join(work_dir, "t")
        with open(source, "w") as file:
            file.write(program)

        compiled = subprocess.run(
            ["g++", "-std=c++17", "-w", source, "-o", executable],
            capture_output=True,
            text=True,
        )
        if compiled.returncode != 0:
            RESULTS.append((False, label, "NU compileaza", expected))
            return

        output = subprocess.run(
            [executable],
            capture_output=True,
            text=True,
            timeout=CPP_RUN_TIMEOUT_SECONDS,
        ).stdout
        outcome = "INF" if output.endswith("INF") else "FIN"
        RESULTS.append((outcome == expected, label, outcome, expected))
