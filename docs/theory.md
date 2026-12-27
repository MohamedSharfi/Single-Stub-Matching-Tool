# How the matching works

## 1. From reflection coefficient to impedance

The target Γ is what the transistor should see when it looks into the network. Its impedance is

$$Z = R + jX = Z_0\,\frac{1+\Gamma}{1-\Gamma}$$

## 2. Match that impedance as if it were a load

Put a line of length $d$ in front of $Z$ and write $t = \tan(\beta d)$. The conductance at the other end must equal $1/Z_0$, so that a stub only has to cancel the susceptance. That condition is a quadratic in $t$:

$$Z_0(R-Z_0)\,t^2 - 2XZ_0\,t + (RZ_0 - R^2 - X^2) = 0$$

The susceptance left over at that point is

$$B(t) = \frac{R^2t - (Z_0 - Xt)(X + Z_0t)}{Z_0\left[R^2 + (X+Z_0t)^2\right]}$$

For any $R>0$ there are two real roots, $t_1$ and $t_2$. Their leftover susceptances are equal and opposite: $B(t_1) = -B(t_2)$.

## 3. Turn the network round

Step 2 matches a load of impedance $Z$. The amplifier needs the opposite: starting from 50 Ω, *present* $Z$ to the transistor. A lossless network that presents $Z$ is one that matches a load of $Z^*$.

Changing $Z$ to $Z^*$ flips the sign of $X$, which flips the sign of both $t$ and $B$. So for the line taken from root $t_1$:

- the line length uses $-t_1$
- the stub must cancel $-B(t_1)$, which is the same as $B(t_2)$

That gives the two lengths, in wavelengths, with 0.5 added if the result is negative:

$$d = -\frac{1}{2\pi}\arctan(t_1) \qquad l = \frac{1}{2\pi}\arctan\!\left(-B(t_2)\,Z_0\right)$$

This is why the line comes from one root and the stub from the other. Swapping the roots gives the second option.

## 4. When R = Z₀

The $t^2$ term disappears. One root is $t_1 = -X/(2Z_0)$ and the other goes to infinity, which is a quarter-wave line ($d = 0.25$).

## 5. Checking the answer

The open stub adds a normalised susceptance $b = \tan(2\pi l)$ across the 50 Ω port, and the line rotates the result:

$$\Gamma = \frac{-jb}{2+jb}\;e^{-j4\pi d}$$

`network_gamma()` uses only this expression, so it is an independent check on steps 1 to 4.

## Stability and maximum gain

$$\Delta = S_{11}S_{22} - S_{12}S_{21} \qquad K = \frac{1-|S_{11}|^2-|S_{22}|^2+|\Delta|^2}{2\,|S_{12}S_{21}|}$$

If $K>1$ and $|\Delta|<1$, both ports can be conjugately matched at the same time, and `conjugate_match()` returns the two reflection coefficients. Otherwise no such pair exists and the designer has to choose them from stability and gain circles.
