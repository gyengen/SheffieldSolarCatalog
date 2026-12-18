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
<p>Turn SDO/HMI observations into a catalogue of sunspots. Trace each measurement back to its image, magnetic field and segmentation mask.</p>
<div class="actions"><a class="primary" href="start/">Get started <span aria-hidden="true">→</span></a><a href="gallery/">Explore examples</a></div>
<div class="release">Research preview &nbsp; · &nbsp; SSC @VERSION@ &nbsp; · &nbsp; Python 3.10+</div>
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
<div class="eyebrow">Observation &nbsp; / &nbsp; HARP 9729</div>
<h2>Inside active region NOAA 13354</h2>
<p>Switch views to compare the same patch of the Sun in intensity, segmentation and magnetic field.</p>
<div class="views" role="group" aria-label="Observation layer">
<button type="button" aria-pressed="false" data-layer="intensity">Continuum</button>
<button type="button" aria-pressed="true" data-layer="masks">SSC contours</button>
<button type="button" aria-pressed="false" data-layer="field">Magnetic field</button>
</div>
<div class="plate">
<img width="891" height="560" src="assets/masks.png" alt="Detected whole spots and umbrae in NOAA 13354" id="region">
<div class="readout">
<h3>01 July 2023</h3>
<p>12:00 TAI record · SDO/HMI</p>
<div aria-live="polite">
<div id="masks"><strong>SSC contours</strong><p>The U-Net identifies whole spots. K-means separates darker cores within eligible spots.</p><div class="key"><i></i>Whole spot <i></i>Umbra</div></div>
<div id="intensity" hidden><strong>Continuum intensity</strong><p>The darker areas trace lower continuum intensity. SSC rotates the image north-up and corrects for limb darkening.</p></div>
<div id="field" hidden><strong>Estimated radial field</strong><p>SSC derives this estimate from the line-of-sight magnetogram. Blue and red indicate opposite polarities. The display clips at ±1,500 G.</p><div class="scale"></div><div class="limits">−1,500 G <span>0</span> +1,500 G</div></div>
</div>
<a href="science/">How SSC measures a spot &nbsp;→</a>
</div></div>
<p class="credit">Continuum shown in false colour. Images courtesy of NASA/SDO and the HMI science team. <a href="science/#reference-observation">Data and processing details</a></p>
</section>
<section class="pathways"><div class="frame">
<div class="eyebrow">Documentation</div><h2>Work with SSC</h2>
<div class="routes">
<a href="guide/"><span>01 &nbsp; / &nbsp; User guide</span><strong>Build a catalogue ↗</strong>Choose output fields, inspect coverage and resume long runs.</a>
<a href="api/setup/"><span>02 &nbsp; / &nbsp; API reference</span><strong>Use Python functions ↗</strong>Look up signatures, options and return values in the source documentation.</a>
<a href="VERIFICATION/"><span>03 &nbsp; / &nbsp; Verification</span><strong>Review the evidence ↗</strong>Explore seven verification suites and the limits of each comparison.</a>
</div>
</div></section>
</div>
