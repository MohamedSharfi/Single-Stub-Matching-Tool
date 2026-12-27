"""Single-stub matching for RF transistor amplifiers.

Given the reflection coefficient a transistor needs to see, find the
two-element microstrip network that produces it from a 50 ohm port:

    50 ohm port ---+--- series line, length d --- transistor
                   |
              open stub, length l

All lengths are in wavelengths. Lines are ideal (lossless, no dispersion).
"""

import argparse
import cmath
import math
from collections import namedtuple

Match = namedtuple("Match", "line stub")  # both in wavelengths


def polar(mag, deg):
    return cmath.rect(mag, math.radians(deg))


def db10(x):
    return 10 * math.log10(x)


# ---------------------------------------------------------------- matching

def _stub_length(r, x, t, z0):
    """Open-stub length (wavelengths) that cancels the susceptance left at t."""
    b_line = (r**2 * t - (z0 - x * t) * (x + z0 * t)) / (
        z0 * (r**2 + (x + z0 * t) ** 2))
    return (math.atan(-b_line * z0) / (2 * math.pi)) % 0.5


def _line_length(t):
    return (-math.atan(t) / (2 * math.pi)) % 0.5


def stub_match(gamma, z0=50.0):
    """Return the two networks that present `gamma` to the transistor.

    The line length comes from one root of the quadratic and the stub length
    from the other. That looks odd, but it is what turns the textbook "match a
    load" equations round to face the transistor (see docs/theory.md).
    """
    if abs(gamma) >= 1:
        raise ValueError("|gamma| must be below 1 for a passive network")
    if abs(gamma) < 1e-9:
        return [Match(0.0, 0.0)]  # already matched

    z = z0 * (1 + gamma) / (1 - gamma)
    r, x = z.real, z.imag

    a = z0 * (r - z0)
    b = -2 * x * z0
    c = r * z0 - r**2 - x**2

    if abs(a) < 1e-9 * z0**2:
        # r = z0: one root is finite, the other is at infinity (d = 1/4)
        t1 = -x / (2 * z0)
        stub = _stub_length(r, x, t1, z0)
        return [Match(0.25, stub), Match(_line_length(t1), (-stub) % 0.5)]

    root = math.sqrt(b**2 - 4 * a * c)
    t1 = (-b + root) / (2 * a)
    t2 = (-b - root) / (2 * a)
    return [Match(_line_length(t1), _stub_length(r, x, t2, z0)),
            Match(_line_length(t2), _stub_length(r, x, t1, z0))]


def network_gamma(match):
    """Reflection coefficient the network presents to the transistor.

    Worked out directly from the circuit, without the design equations, so it
    can be used to check them.
    """
    y = 1 + 1j * math.tan(2 * math.pi * match.stub)
    return (1 - y) / (1 + y) * cmath.exp(-4j * math.pi * match.line)


# -------------------------------------------------------------- transistor

def stability(s11, s21, s12, s22):
    """Rollett factor K and |delta|. Unconditionally stable if K>1, |delta|<1."""
    delta = s11 * s22 - s12 * s21
    k = (1 - abs(s11)**2 - abs(s22)**2 + abs(delta)**2) / (2 * abs(s12 * s21))
    return k, abs(delta)


def conjugate_match(s11, s21, s12, s22):
    """Source and load gammas for maximum gain, or None if K <= 1."""
    k, mag_delta = stability(s11, s21, s12, s22)
    if k <= 1 or mag_delta >= 1:
        return None
    delta = s11 * s22 - s12 * s21

    def solve(p, q):
        b = 1 + abs(p)**2 - abs(q)**2 - abs(delta)**2
        c = p - delta * q.conjugate()
        return (b - math.sqrt(b**2 - 4 * abs(c)**2)) / (2 * c)

    return solve(s11, s22), solve(s22, s11)


def transducer_gain(s11, s21, s12, s22, gs, gl):
    """Transducer power gain (linear) for given source and load gammas."""
    num = (1 - abs(gs)**2) * abs(s21)**2 * (1 - abs(gl)**2)
    den = abs((1 - s11 * gs) * (1 - s22 * gl) - s12 * s21 * gs * gl)**2
    return num / den


def read_s2p(path):
    """Read a 2-port Touchstone file in GHz and mag/angle format."""
    rows = []
    with open(path, encoding="utf-8") as f:
        for text in f:
            text = text.split("!")[0].strip()
            if not text:
                continue
            if text.startswith("#"):
                if text.upper().split()[1:4] != ["GHZ", "S", "MA"]:
                    raise ValueError("only '# GHz S MA' files are supported")
                continue
            v = [float(n) for n in text.split()]
            rows.append((v[0], *(polar(v[i], v[i + 1]) for i in (1, 3, 5, 7))))
    return rows  # (freq, s11, s21, s12, s22)


# ------------------------------------------------------------ command line

def _show(name, gamma, z0):
    z = z0 * (1 + gamma) / (1 - gamma)
    print(f"\n{name} = {abs(gamma):.3f} < {math.degrees(cmath.phase(gamma)):.1f} deg"
          f"   Z = {z.real:.1f} {z.imag:+.1f}j ohm")
    for n, m in enumerate(stub_match(gamma, z0), 1):
        print(f"  option {n}:  series line {m.line:.4f} wl   open stub {m.stub:.4f} wl")


def main():
    p = argparse.ArgumentParser(description="Single-stub matching for RF amplifiers")
    p.add_argument("--z0", type=float, default=50.0, help="system impedance, ohm")
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gamma", help="match one reflection coefficient")
    g.add_argument("mag", type=float)
    g.add_argument("deg", type=float)
    d = sub.add_parser("device", help="maximum-gain match from an .s2p file")
    d.add_argument("file")
    d.add_argument("freq", type=float, help="GHz, must be a row in the file")
    a = p.parse_args()

    if a.cmd == "gamma":
        if not 0 <= a.mag < 1:
            p.error("magnitude must be from 0 up to (not including) 1")
        _show("Gamma", polar(a.mag, a.deg), a.z0)
        return

    row = next((r for r in read_s2p(a.file) if abs(r[0] - a.freq) < 1e-6), None)
    if row is None:
        p.error(f"{a.freq} GHz is not in {a.file}")
    s = row[1:]
    k, mag_delta = stability(*s)
    print(f"{a.freq} GHz:  K = {k:.3f}   |delta| = {mag_delta:.3f}")
    match = conjugate_match(*s)
    if match is None:
        print("Potentially unstable, so no simultaneous conjugate match exists.\n"
              "Pick the gammas from stability and gain circles, then use the "
              "'gamma' command.")
        return
    print(f"Maximum gain: {db10(transducer_gain(*s, *match)):.2f} dB")
    _show("Gamma_S", match[0], a.z0)
    _show("Gamma_L", match[1], a.z0)


if __name__ == "__main__":
    main()
