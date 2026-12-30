"""Local current-free half-space approximation. Distances are Mm, fields G."""

from dataclasses import dataclass

import numpy as np
from scipy import ndimage as ndi
from skimage.measure import find_contours
from skimage.morphology import convex_hull_image

FLUX = ("positive_flux_mx", "negative_flux_mx", "signed_flux_mx", "unsigned_flux_mx")
BASIC = ("mean_bz", "mean_bh", "mean_b", "unsigned_flux_mx", "energy_density")
METRICS = (
    "mean_bz",
    "mean_abs_bz",
    "mean_bh",
    "mean_b",
    "max_b",
    "std_b",
    *FLUX,
    "flux_imbalance",
    "inclination_deg",
    "energy_density",
    "magnetic_pressure",
    "polarity_separation_mm",
    "mean_gradient_g_mm",
    "potential_energy_erg",
)
TARGETS = ("region", "whole_spot", "umbra", "penumbra_only")


@dataclass(frozen=True)
class PotentialField:
    """Fixed-footprint profiles. Height zero is always included for integration."""

    heights_mm: tuple = (0, 0.5, 1, 2, 5, 10, 20, 30, 50, 75, 100)
    targets: tuple = ("region", "whole_spot", "umbra")
    columns: tuple | str = "basic"
    save_cube: bool = False
    device: str = "auto"

    def __post_init__(self):
        from numbers import Real

        if (
            not isinstance(self.heights_mm, (list, tuple))
            or not self.heights_mm
            or any(
                isinstance(h, bool) or not isinstance(h, Real) or not np.isfinite(h) or h < 0
                for h in self.heights_mm
            )
        ):
            raise ValueError("heights_mm needs finite nonnegative heights")
        h = tuple(map(float, self.heights_mm))
        if any(b <= a for a, b in zip(h[:-1], h[1:], strict=True)):
            raise ValueError("heights_mm must increase strictly")
        object.__setattr__(self, "heights_mm", h if not h[0] else (0.0, *h))
        for key, allowed in [("targets", TARGETS), ("columns", METRICS)]:
            values = getattr(self, key)
            if key == "columns" and isinstance(values, str):
                values = {"basic": BASIC, "all": METRICS}.get(values)
            if (
                not isinstance(values, (tuple, list))
                or not values
                or any(k not in allowed for k in values)
            ):
                raise ValueError(f"Choose {key} from {allowed}")
            object.__setattr__(self, key, tuple(dict.fromkeys(values)))
        if type(self.save_cube) is not bool or not _valid_device(self.device, allow_auto=True):
            raise ValueError("Check save_cube and device")


def _valid_device(device, *, allow_auto=False):
    import re

    pattern = r"auto|cpu|cuda(?::[0-9]+)?" if allow_auto else r"cpu|cuda(?::[0-9]+)?"
    return isinstance(device, str) and bool(re.fullmatch(pattern, device))


def config(value):
    if value is False:
        return None
    if value is True:
        return PotentialField()
    if isinstance(value, PotentialField):
        return value
    raise TypeError("extrapolation accepts True, False or ssc.PotentialField")


def layers(boundary, step, heights, device="cpu", pad=True):
    """Periodic FFT on a zero-padded domain. The DC mode is a uniform vertical field."""
    from scipy import fft

    if not _valid_device(device, allow_auto=False):
        raise ValueError("Choose cpu, cuda or cuda:N")
    if not np.isfinite(boundary).all() or step <= 0:
        raise ValueError("Invalid boundary or spacing")
    ny, nx = boundary.shape
    py, px = (ny // 2 + 1, nx // 2 + 1) if pad else (0, 0)
    a = np.pad(boundary.astype(float), ((py, py), (px, px)))
    y, x = a.shape
    ky = 2 * np.pi * fft.fftfreq(y, step)[:, None]
    kx = 2 * np.pi * fft.rfftfreq(x, step)[None, :]
    k = np.hypot(kx, ky)
    # A self-conjugate Nyquist mode cannot carry an imaginary derivative.
    if x % 2 == 0:
        kx[0, -1] = 0
    if y % 2 == 0:
        ky[y // 2, 0] = 0
    inv = np.divide(1, k, out=np.zeros_like(k), where=k > 0)
    fx, fy = -1j * kx * inv, -1j * ky * inv
    if device.startswith("cuda"):
        import torch

        k, fx, fy = [torch.as_tensor(t, device=device) for t in (k, fx, fy)]
        base = torch.fft.rfft2(torch.as_tensor(a, device=device))
        exp = torch.exp

        def inverse(t):
            return torch.fft.irfft2(t, s=a.shape)[py : py + ny, px : px + nx].cpu().numpy()
    else:
        base = fft.rfft2(a)
        exp = np.exp

        def inverse(t):
            return fft.irfft2(t, s=a.shape)[py : py + ny, px : px + nx].copy()

    for height in heights:
        z = base * exp(-k * height)
        yield inverse(fx * z), inverse(fy * z), inverse(z)


def remap(g):
    """Sample the surrounding magnetogram on a local orthographic Cartesian grid."""
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from sunpy.coordinates.frames import HeliographicStonyhurst

    from .measure import SOLAR_RADIUS_KM

    m = g.images["magnetogram"]
    if str(m.meta.get("bunit", "")).strip().lower() not in ("g", "gauss", "mx/cm2", "mx/cm^2"):
        raise ValueError("Potential field requires a magnetogram in gauss")
    lo, hi = np.array(g.roi)
    cx, cy = (lo + hi) / 2
    center = m.pixel_to_world(cx * u.pix, cy * u.pix).heliographic_stonyhurst
    lat, lon = center.lat.rad, center.lon.rad
    # Use the IAU 2015 nominal solar radius for physical Mm scaling (matching
    # photospheric areas and fluxes), keeping m.rsun_meters for WCS projection.
    radius = SOLAR_RADIUS_KM / 1000.0
    if not np.isfinite(lat + lon):
        raise ValueError("Off-disc HARP centre")
    # Plane x points west, y north. Project sampled edges to bound the ROI.
    a, b = np.linspace(lo - 0.5, hi + 0.5, 33).T
    edge = m.pixel_to_world(
        np.r_[a, a, a * 0 + a[0], a * 0 + a[-1]] * u.pix,
        np.r_[b * 0 + b[0], b * 0 + b[-1], b, b] * u.pix,
    ).heliographic_stonyhurst
    dl = edge.lon.rad - lon
    ex = np.cos(edge.lat.rad) * np.sin(dl)
    ey = np.sin(edge.lat.rad) * np.cos(lat) - np.cos(edge.lat.rad) * np.cos(dl) * np.sin(lat)
    step = 0.5
    if not np.any(np.isfinite(ex)):
        raise ValueError("No valid HARP perimeter")
    rx, ry = [max(2, int(np.ceil(radius * np.nanmax(abs(q)) / step))) for q in (ex, ey)]
    # Include up to 100 Mm of surrounding magnetogram, clipped for small test images.
    margin = min(200, max(48, min(m.data.shape) // 4))
    iy, ix = ry + margin, rx + margin
    shape = (2 * iy + 1, 2 * ix + 1)
    values = np.full(shape, np.nan)
    xx, yy = np.zeros(shape, np.float32), np.zeros(shape, np.float32)
    # Inverse projection of each grid point onto the visible hemisphere.
    for i in range(0, shape[0], 96):
        sl = slice(i, min(shape[0], i + 96))
        y, x = np.ogrid[sl.start : sl.stop, : shape[1]]
        x, y = (x - ix) * step / radius, (y - iy) * step / radius
        z = np.sqrt(np.maximum(0, 1 - x * x - y * y))
        phi = np.arcsin(np.clip(y * np.cos(lat) + z * np.sin(lat), -1, 1))
        lam = lon + np.arctan2(x, z * np.cos(lat) - y * np.sin(lat))
        world = SkyCoord(
            lam * u.rad, phi * u.rad, m.rsun_meters, frame=HeliographicStonyhurst(obstime=m.date)
        )
        px, py = m.world_to_pixel(world)
        px, py = px.value, py.value
        b0 = m.carrington_latitude.rad
        mu = np.sin(phi) * np.sin(b0) + np.cos(phi) * np.cos(b0) * np.cos(
            lam - m.heliographic_longitude.rad
        )
        visible = (z > 0) & (mu > 0)
        xx[sl] = np.where(visible, px - lo[0], np.nan)
        yy[sl] = np.where(visible, py - lo[1], np.nan)
        v = ndi.map_coordinates(m.data, [py, px], order=1, cval=np.nan, output=float)
        valid = (mu > 0.2) & (z > 0)
        if g.regional:
            np.divide(v, mu, out=v, where=valid)
        values[sl] = np.where(valid, v, np.nan)
    roi = (xx >= -0.5) & (yy >= -0.5) & (xx < g.shape[1] - 0.5) & (yy < g.shape[0] - 0.5)
    if not roi.any():
        raise ValueError("Empty Cartesian footprint")
    return values, roi, (yy, xx), step, (np.degrees(lat), np.degrees(lon))


def polarity(v, x, y):
    pos = np.maximum(v, 0)
    neg = np.maximum(-v, 0)
    p, n = pos.sum(), neg.sum()
    imbalance = (p - n) / (p + n) if p + n else np.nan
    if not p or not n:
        return imbalance, np.nan, np.nan
    weight = pos / p - neg / n
    dx, dy = weight @ x, weight @ y
    return (
        imbalance,
        np.hypot(dx, dy),
        (np.degrees(np.arctan2(dy, dx)) + 90) % 180 - 90 if dx or dy else np.nan,
    )


def structure(field, roi, d):
    """Operational PIL diagnostics on a smoothed radial map, with physical thresholds."""
    valid = roi & np.isfinite(field)
    filled = np.where(np.isfinite(field), field, 0.0)
    f = ndi.gaussian_filter(filled, 1.0 / d)
    gradient = np.hypot(*np.gradient(f, d))

    # Restrict active-region PIL and polarity centroids to mesoscale active flux
    # (|B_smooth| >= 100 G at sigma = 5 Mm) so quiet-Sun zero-crossings outside
    # the active group do not dominate pil_length_mm or h15_mm.
    f_active = ndi.gaussian_filter(filled, 5.0 / d)
    pos_active = valid & (f_active >= 100.0)
    neg_active = valid & (f_active <= -100.0)
    active = pos_active | neg_active

    y, x = np.nonzero(valid)
    imbalance, _, _ = polarity(field[valid], x * d, y * d)
    pixel = d * d * 1e16
    v_active = field[active]
    p_active = float(np.maximum(v_active, 0.0).sum() * pixel)
    n_active = float(np.minimum(v_active, 0.0).sum() * pixel)
    if pos_active.any() and neg_active.any():
        ay, ax = np.nonzero(active)
        _, separation, tilt = polarity(field[active], ax * d, ay * d)
        domain = convex_hull_image(active) & valid
    else:
        separation, tilt = np.nan, np.nan
        domain = np.zeros_like(roi, dtype=bool)

    pil = np.zeros_like(roi, dtype=bool)
    strong = np.zeros_like(roi, dtype=bool)
    length = steep = 0.0
    if domain.any():
        for curve in find_contours(f_active, 0, mask=domain):
            mid = (curve[:-1] + curve[1:]) / 2
            delta = np.linalg.norm(np.diff(curve, axis=0), axis=1) * d
            length += delta.sum()
            pil[tuple(np.rint(mid).astype(int).T)] = True
    for curve in find_contours(f, 0, mask=valid):
        mid = (curve[:-1] + curve[1:]) / 2
        delta = np.linalg.norm(np.diff(curve, axis=0), axis=1) * d
        ok = ndi.map_coordinates(gradient, mid.T, order=1) >= 50
        steep += delta[ok].sum()
        if ok.any():
            strong[tuple(np.rint(mid[ok]).astype(int).T)] = True
    near = valid & (ndi.distance_transform_edt(~strong) * d <= 15) if strong.any() else strong
    raw = np.hypot(*np.gradient(field, d))
    return dict(
        pil_length_mm=length,
        strong_pil_length_mm=steep,
        near_strong_pil_flux_mx=abs(field[near]).sum() * pixel,
        active_positive_flux_mx=p_active,
        active_negative_flux_mx=n_active,
        active_signed_flux_mx=p_active + n_active,
        active_unsigned_flux_mx=p_active - n_active,
        tilt_deg=tilt,
        polarity_separation_mm=separation,
        flux_imbalance=imbalance,
        mean_gradient_g_mm=np.nanmean(raw[valid]) if np.isfinite(raw[valid]).any() else np.nan,
    ), pil


def diagnostics(bx, by, bz, grad, coords, d):
    y, x = coords
    v = bz[coords]
    h = np.hypot(bx[coords], by[coords])
    b = np.hypot(v, h)
    imbalance, sep, _ = polarity(v, x * d, y * d)
    pixel = d * d * 1e16
    p = np.maximum(v, 0).sum() * pixel
    n = np.minimum(v, 0).sum() * pixel
    e = (b * b).mean() / (8 * np.pi)
    return dict(
        mean_bz=v.mean(),
        mean_abs_bz=abs(v).mean(),
        mean_bh=h.mean(),
        mean_b=b.mean(),
        max_b=b.max(),
        std_b=b.std(),
        positive_flux_mx=p,
        negative_flux_mx=n,
        signed_flux_mx=p + n,
        unsigned_flux_mx=p - n,
        flux_imbalance=imbalance,
        inclination_deg=np.degrees(np.arctan2(h[b > 0], abs(v[b > 0]))).mean()
        if (b > 0).any()
        else np.nan,
        energy_density=e,
        magnetic_pressure=e,
        polarity_separation_mm=sep,
        mean_gradient_g_mm=grad[coords].mean(),
    )


def decay(heights, bh):
    """Logarithmic derivative at positive heights, with no interpolation through nulls."""
    z = np.asarray(heights, float)
    b = np.asarray(bh, float)
    n = np.full_like(z, np.nan)
    ok = (z > 0) & (b > 1e-10) & np.isfinite(b)
    for start, end in np.flatnonzero(np.diff(np.r_[False, ok, False])).reshape(-1, 2):
        if end - start >= 3:
            n[start:end] = -np.gradient(np.log(b[start:end]), np.log(z[start:end]), edge_order=2)
    crossings = {}
    for threshold in (1.0, 1.5, 2.0):
        ids = np.flatnonzero((n[:-1] < threshold) & (n[1:] >= threshold))
        h = np.nan
        if ids.size:
            j = ids[0]
            fraction = (threshold - n[j]) / (n[j + 1] - n[j])
            h = z[j] * (z[j + 1] / z[j]) ** fraction
        crossings[f"h{int(threshold * 10)}_mm"] = h
    return n, crossings
