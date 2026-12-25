# Magnetic field modelling

Does the optional potential-field solver reproduce known mathematical solutions?

## Method

Verify the potential-field FFT solver and extracted height-profile diagnostics both in isolation (controlled uniform, inclined and bipolar vector arrays) and coupled across heights and footprints against analytical Fourier modes and buried-monopole bipoles. Check boundary recovery, divergence, curl, active-region PILs and flux, critical heights, and archived outputs.

## Reference and acceptance criteria

Use controlled vector arrays, uniform and oblique Fourier-mode boundary fields, asymmetric buried-monopole bipoles, known polarity inversion lines and analytic height profiles. Isolated diagnostics and periodic Fourier solutions must meet `1e-12`–`1e-11` relative tolerances; buried-bipole interior profiles across `0–10 Mm` must agree within `0.5%` while capturing lateral flux escape through restricted footprints. Archived layers must reopen with the expected shapes and values. CPU cases run without a GPU.

## Limits

These checks address the numerical solver and archive. They do not test whether a measured solar field satisfies the potential-field assumption.

## Run this category

Run from the repository root with `python -m pytest tests/magnetic_modelling -v -ra`.

- [Potential field](test_potential_field.py)

[All objectives](../README.md) · [Test requirements](../../TESTING.md)
