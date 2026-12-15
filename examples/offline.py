"""Run from an installed package. All inputs are generated locally."""

import ssc

catalog = ssc.example("my-example")
print(catalog.summary())
print(catalog.measure()[["feature", "obs_type", "n_pixels", "mean", "unit"]])
print(catalog.verify())
