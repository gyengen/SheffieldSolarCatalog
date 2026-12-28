---
title: Home
hide: [navigation, toc]
---

<div class="ssc-home">
<section class="sunrise">
<div class="frame intro">
<div class="welcome">
<div class="eyebrow"><span></span> Solar physics &nbsp; / &nbsp; Python library</div>
<h1>Sheffield<br>Solar Catalog</h1>
<p>Measure sunspot positions, shapes, brightness and magnetic flux from SDO/HMI observations. Trace each result back to its image and mask.</p>
<div class="actions"><a class="primary" href="start/">Get started <span aria-hidden="true">→</span></a><a href="explorer/">Explore catalogue</a></div>
<div class="release">SSC @VERSION@ &nbsp; · &nbsp; Python 3.10+<br><a href="about/licensing/">Core licence · BSD-2-Clause and model terms</a></div>
</div>
<figure class="scope">
<div class="orbit"><img src="assets/disc.jpg" width="1873" height="1873" alt="Contrast-enhanced SDO/HMI continuum, with a large sunspot group in the upper right quadrant.">
<a href="#observation" class="aim" aria-label="Inspect NOAA 13354 below"><span>NOAA 13354</span></a>
</div>
<figcaption>SDO / HMI &nbsp; · &nbsp; 01 JUL 2023 &nbsp; · &nbsp; 12:00 TAI</figcaption>
</figure>
</div>
</section>
<section class="frame observation" id="observation">
<div class="eyebrow">SDO/HMI &nbsp; / &nbsp; HARP 9729</div>
<h2>Inside active region NOAA 13354</h2>
<p>Follow the sunspots from 26 June to 3 July 2023. Switch views at any point to compare the same observation.</p>
<div class="views" role="group" aria-label="Observation and catalogue views">
<button type="button" aria-pressed="true" data-layer="intensity">Continuum</button>
<button type="button" aria-pressed="false" data-layer="field">Magnetogram</button>
<button type="button" aria-pressed="false" data-layer="masks">Segmentation</button>
<button type="button" aria-pressed="false" data-layer="output">Output</button>
</div>
<div class="image-view">
<div class="plate">
<div class="movie">
<div class="movie-info"><time>26 Jun 2023 · 05:59 UTC</time><span>↑ N &nbsp; → W</span></div>
<div class="movie-window" data-view="intensity"><video src="assets/noaa-13354-home.mp4?v=filled" autoplay muted loop playsinline preload="auto" aria-label="Continuum for NOAA 13354"></video></div>
<div class="movie-info"><span class="movie-scale">25 Mm</span><span class="movie-count">1 / 74</span></div>
<div class="movie-controls">
<button type="button" class="play">Play</button>
<button type="button" class="previous" aria-label="Previous observation">‹</button>
<input type="range" min="0" max="73" value="0" aria-label="Observation time">
<button type="button" class="next" aria-label="Next observation">›</button>
</div>
</div>
<div class="readout">
<div aria-live="polite">
<div id="intensity"><h3>Continuum intensity</h3><p>Watch the dark umbrae grow and the lighter penumbrae form around them. The false colour image shows limb-darkening-corrected HMI continuum intensity.</p></div>
<div id="field" hidden><h3>Radial magnetic field</h3><p>The HMI SHARP vector magnetogram shows the radial component of the magnetic field. Blue marks inward field and red marks outward field.</p><div class="scale"></div><div class="limits">−1,500 G <span>0</span> +1,500 G</div></div>
<div id="masks" hidden><h3>SSC segmentation</h3><p>Each colour represents a class in the SSC mask. Purple marks spots for which SSC could not separate the umbra and penumbra.</p><div class="key"><span>Umbra</span><span>Penumbra</span><span>Unsplit spot</span></div></div>
</div>
<a href="guide/segmentation/#visualising-active-region-evolution">Explore the data and methods &nbsp;→</a>
</div></div>
<p class="credit">Each observation plays for the same duration. The sampling interval changes from six hours to one hour on 1 July. Times are nominal UTC. Data courtesy of NASA/SDO and the HMI science team.</p>
</div>
<div id="output" class="outputs" hidden>
<h3>From observations to scientific measurements</h3>
<p>SSC links sunspots, umbrae and penumbrae to their active regions. Choose from available catalogue columns and optional magnetic modelling tables.</p>
<div class="output-grid">
<a href="DATA_DICTIONARY/#position-and-geometry"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 2v4m0 12v4M2 12h4m12 0h4M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0M14 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0"/></svg><span><strong>Position and geometry</strong>Heliographic latitude, Carrington longitude, central meridian distance and corrected surface area.</span></a>
<a href="DATA_DICTIONARY/#morphology-and-structure"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 10Q1 4 9 3T20 8Q24 14 18 18T7 20Q2 19 3 10ZM8 11Q7 7 12 8T16 14Q13 18 10 15Z"/></svg><span><strong>Morphology and structure</strong>Diameter, perimeter, eccentricity, orientation, circularity and the fraction of each spot covered by umbrae.</span></a>
<a href="DATA_DICTIONARY/#intensity-and-contrast"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0"/></svg><span><strong>Intensity and contrast</strong>Continuum brightness, contrast against the local quiet Sun and intensity along the umbral boundary.</span></a>
<a href="DATA_DICTIONARY/#magnetic-properties"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M4 4h5v10a3 3 0 0 0 6 0V4h5v10a8 8 0 0 1-16 0ZM4 9h5m6 0h5"/></svg><span><strong>Magnetic properties</strong>Estimated radial field, signed and unsigned flux, polarity imbalance and magnetic centroids.</span></a>
<a href="DATA_DICTIONARY/#active-region-properties"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M8 16a3 3 0 1 1-6 0 3 3 0 1 1 6 0M22 8a3 3 0 1 1-6 0 3 3 0 1 1 6 0M8 14l8-4M5 16h.1M19 8h.1M5 5v4M3 7h4m10 10h4"/></svg><span><strong>Active-region properties</strong>Spot and umbra counts, total area and flux, plus optional polarity separation, tilt and inversion lines.</span></a>
<a href="DATA_DICTIONARY/#potential_field"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M2 20h20M3 17C3-2 21-2 21 17M6 17C6 4 18 4 18 17M9 17C9 10 15 10 15 17"/></svg><span><strong>Magnetic field modelling</strong>Optional profiles of the potential field, magnetic energy, pressure and decay index at different heights.</span></a>
<a href="DATA_DICTIONARY/#measurement-quality"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 2 3 6v6q0 6 9 10 9-4 9-10V6ZM8 12l3 3 5-6"/></svg><span><strong>Quality and reproducibility</strong>Segmentation scores, quality flags, observation coverage, processing settings and input file checksums.</span></a>
<a href="DATA_DICTIONARY/#images-and-provenance"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 2 2 7l10 5 10-5ZM2 12l10 5 10-5M2 17l10 5 10-5"/></svg><span><strong>Images and segmentation</strong>Continuum images, magnetic maps, labelled masks, feature contours and solar coordinate grids.</span></a>
</div>
<div class="formats"><strong>Export formats</strong><span>CSV</span><span>SQLite</span><span>Parquet</span><span>FITS</span><span>PNG</span><span>PDF</span><span>HTML</span></div>
<div class="output-links"><a href="DATA_DICTIONARY/">Explore all measurements →</a><a href="guide/analyse/">Explore HMI measurements →</a></div>
<p class="caution">Magnetic measurements and modelling products are experimental.</p>
</div>
</section>
<section class="pathways"><div class="frame">
<div class="eyebrow">Documentation</div><h2>Explore SSC</h2>
<div class="routes">
<a href="start/"><strong>Getting started</strong>Install SSC and the model, verify your setup, and run your first examples.</a>
<a href="guide/"><strong>Research workflow</strong>Process HMI observations, analyse a time series and reproduce your research.</a>
<a href="catalogue/"><strong>Catalogue</strong><span>Under development</span> Contents, downloads, Parquet querying, versioning, and release checks.</a>
<a href="gallery/"><strong>Case studies</strong>Compare SSC measurements with published findings and explore magnetic field modelling.</a>
<a href="science/"><strong>Scientific methods</strong>Follow the image alignment, segmentation and measurement calculations.</a>
<a href="api/"><strong>Python API</strong>Find public functions, classes, signatures and worked examples.</a>
<a href="reference/"><strong>Reference</strong>Configuration options, run parameters and data dictionary definitions.</a>
<a href="verification/"><strong>Verification</strong>Check your installation, inspect recorded suite results, and review parameter evidence.</a>
<a href="issues/"><strong>Known issues</strong>Review scientific caveats, segmentation failure modes, model boundaries, and upstream JSOC issues.</a>
<a href="performance/"><strong>Performance</strong><span>Benchmarking and profiling</span> Inspect measured reference workloads and reproduce them on your hardware.</a>
<a href="ai/"><strong>AI and Scientific Integrity</strong>Promote FAIR research, scientific rigour and responsible AI-assisted use.</a>
<a href="about/"><strong>About</strong>Find project information, citations, licensing and release history.</a>
</div>
</div></section>
</div>
