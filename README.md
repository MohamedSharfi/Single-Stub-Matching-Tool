# Single-Stub Matching Tool

## Description

A small Python tool that designs the matching networks of an RF transistor amplifier. You give it the reflection coefficient the transistor needs to see, and it returns the two line lengths that produce it, so there is no need to work round a Smith chart by hand.

- Finds both single-stub networks for any source or load reflection coefficient.
- Reads a transistor's S-parameters from a Touchstone (`.s2p`) file and checks its stability (K and |Δ|).
- Works out the maximum-gain match when the transistor is unconditionally stable, and says so when it isn't.

### Goal

Replace the manual Smith chart step. The tool should give line lengths that agree with the hand method, and an amplifier built from those lengths should reach its target gain with a well-matched input.

## Theory

A transistor only gives its intended gain when it sees the right impedance at its input and output, and that is rarely 50 ohm. A series line and an open stub between the 50 ohm port and the transistor provide it:

```
50 ohm port ---+--- series line, d --- transistor
               |
          open stub, l
```

The tool finds the two lengths, d and l, in four steps. The equations are the standard ones for single-stub tuning [1].

**1. Turn the reflection coefficient into an impedance.**

$$Z = R + jX = Z_0\,\frac{1+\Gamma}{1-\Gamma}$$

**2. Solve a quadratic for the line.** It has two roots, t₁ and t₂.

$$Z_0(R-Z_0)\,t^2 - 2XZ_0\,t + (RZ_0 - R^2 - X^2) = 0$$

**3. Find the susceptance the stub has to cancel.**

$$B(t) = \frac{R^2t - (Z_0 - Xt)(X + Z_0t)}{Z_0\left[R^2 + (X+Z_0t)^2\right]}$$

**4. Convert both to lengths in wavelengths.** If a result is negative, add 0.5.

$$d = -\frac{1}{2\pi}\,\arctan(t_1) \qquad l = \frac{1}{2\pi}\,\arctan\left(-B(t_2)\,Z_0\right)$$

Swapping the two roots gives a second network that also works. [docs/theory.md](docs/theory.md) explains why the line and the stub use different roots, and covers the special case R = Z₀.

## Results: Proof

### Design requirement

Design the input and output matching networks of an amplifier that uses the ATF-35076 transistor [2] in a 50 ohm system:

| Amplifier | Required gain | Source Γ | Load Γ |
|---|---|---|---|
| 7 GHz | 14 dB (fixed gain) | 0.72 ∠ 107.95° | 0.196 ∠ -17.73° |
| 10 GHz | 14.37 dB (maximum stable gain) | 0.786 ∠ 147.7° | 0.22 ∠ -169.95° |

The reflection coefficients (Γ) were chosen from stability and gain circles in Keysight ADS.

### Designing the network

Both amplifiers use the same network, with a series line and an open stub on each side of the transistor:

![Matching network with Line 1, Stub 1, Line 2 and Stub 2](docs/schematic.png)

We first designed it manually on a Smith chart, which gave one set of lengths. Then we designed it again with our tool. The lengths are in wavelengths (λ):

| Amplifier | Method | Line 1 | Stub 1 | Line 2 | Stub 2 |
|---|---|---|---|---|---|
| 7 GHz | Smith chart | 0.163 λ | 0.176 λ | 0.380 λ | 0.061 λ |
| 7 GHz | Our tool | 0.161 λ | 0.179 λ | 0.384 λ | 0.061 λ |
| 10 GHz | Smith chart | 0.098 λ | 0.189 λ | 0.092 λ | 0.054 λ |
| 10 GHz | Our tool | 0.098 λ | 0.190 λ | 0.093 λ | 0.067 λ |

Seven of the eight lengths are within 1.5% of each other. Only Stub 2 at 10 GHz is further off, because it is so short that a small reading error on the chart becomes a large percentage.

### Comparing the two designs

Finally, we simulated both designs with ideal lines and compared the manual way with the automated tool:

| Amplifier | Required gain | Manual (Smith chart) | Automated (our tool) |
|---|---|---|---|
| 7 GHz | 14 dB | 14.10 dB | 14.09 dB |
| 10 GHz | 14.37 dB | 14.10 dB | 14.39 dB |

At 7 GHz the difference is unnoticeable. At 10 GHz the tool gains about 0.3 dB over the manual design, because of the Stub 2 error. This is what the two designs look like over frequency:

![Manual and automated designs of the 7 and 10 GHz amplifiers](docs/amplifier_sweep.png)

Solid lines are the tool and dashed lines are the Smith chart. S21 (purple) is the gain, and S11 (gold) is the power reflected at the input. The curves lie almost on top of each other, so the tool gives practically the same design as the manual method without the chart work.

A Keysight ADS simulation of the tool's designs gave 14.06 dB at 7 GHz and 14.40 dB at 10 GHz, so both meet the requirement.

## Limits

- Lines are ideal. Loss, dispersion, junction effects and bias networks are not included, so a real layout still needs an EM or circuit simulator.
- The ATF-35076 is only unconditionally stable from 16 GHz up in this data. At 7 and 10 GHz the reflection coefficients were chosen by hand from stability and gain circles. The tool does not draw those circles.
- Only the input is well matched in the two example designs. The output return loss is only 1.6 dB at 7 GHz and 2.6 dB at 10 GHz.
- The coursework also had a 4 GHz design. It is left out because its recorded lengths don't match its reflection coefficients, and its output is potentially unstable.
- Nothing here has been built or measured.

## Setup

The tool needs Python 3.8 or newer. The graphs also need `numpy` and `matplotlib`.

Match one reflection coefficient, given as magnitude and angle:

```
> python stubmatch.py gamma 0.72 107.95

Gamma = 0.720 < 108.0 deg   Z = 12.3 +34.9j ohm
  option 1:  series line 0.1611 wl   open stub 0.1785 wl
  option 2:  series line 0.0390 wl   open stub 0.3215 wl
```

`wl` means wavelengths on the line. Both options give the same match at the design frequency. The shorter one usually has more bandwidth.

Design from a transistor file:

```
> python stubmatch.py device data/ATF-35076.s2p 18

18.0 GHz:  K = 1.085   |delta| = 0.367
Maximum gain: 11.13 dB
...
```

Or call it from Python:

```python
from stubmatch import polar, stub_match

best, alternative = stub_match(polar(0.72, 107.95))
print(best.line, best.stub)
```

## Background

**January 2026**

This started as coursework for RF Circuit Design at Universiti Teknologi Malaysia, written up with Mohammed Mubarak Alkhalifa Alhussien. The S-parameters were typed in from the transistor's datasheet [2].

## References

1. D. M. Pozar, *Microwave Engineering*, 4th ed. Hoboken, NJ, USA: Wiley, 2011, sec. 5.2, "Single-Stub Tuning".
2. Hewlett-Packard, *ATF-35076, ATF-35176, and ATF-35376: 2-18 GHz Low Noise Pseudomorphic HEMT*, datasheet, 1998.
3. J. R. Pereira and P. Pinho, "Bandwidth Analysis of a Single-Stub Matching System Using the Smith Chart," *IEEE Antennas and Propagation Magazine*, vol. 54, no. 6, pp. 203-206, Dec. 2012. [doi:10.1109/MAP.2012.6387816](https://doi.org/10.1109/MAP.2012.6387816)
4. Y. Sulaeman, T. Praludi, Y. Taryana and Dedi, "S-band two stage low-noise-amplifier using single stub matching network," *ICRAMET*, Jakarta, Indonesia, 2016, pp. 63-66. [doi:10.1109/ICRAMET.2016.7849583](https://doi.org/10.1109/ICRAMET.2016.7849583)
5. M. P. Mohan et al., "Design of stub loaded transmission line matching circuit for series fed patch array," *IEEE APS/URSI*, Singapore, 2021, pp. 1279-1280. [doi:10.1109/APS/URSI47566.2021.9704676](https://doi.org/10.1109/APS/URSI47566.2021.9704676)
6. Silicon Laboratories, [*AN1275: Impedance Matching Network Architectures*](https://www.silabs.com/documents/public/application-notes/an1275-imp-match-for-network-arch.pdf), Rev. 0.1, 2019.

## License

[MIT](LICENSE)
