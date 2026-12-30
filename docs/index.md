---
title: Home
hide: [navigation, toc]
---

<div class="ssc-home">
<section class="sunrise">
<div class="frame intro">
<div class="welcome">
<div class="eyebrow"><span></span> Solar physics &nbsp; / &nbsp; Explorer · Catalogue · Software</div>
<h1>Sheffield<br>Solar Catalog</h1>
<p>Measure sunspot positions, shapes, brightness and magnetic flux from SDO/HMI observations. Trace each result back to its image and mask.</p>
<div class="actions"><a class="primary" href="start/">Get started <span aria-hidden="true">→</span></a><a href="explorer/">Explore catalogue</a></div>
<div class="release">SSC @VERSION@ &nbsp; · &nbsp; Python 3.10+<br><a href="about/licensing/">Core licence · BSD-2-Clause and model terms</a></div>
</div>
<figure class="scope">
<div class="orbit">
<div class="disk-frame">
<img src="assets/disc.jpg" width="1873" height="1873" alt="Contrast-enhanced SDO/HMI continuum solar disk from 1 July 2023 showing NOAA 13354 and surrounding numbered active regions.">
<div class="ar-other" style="left:0.2%;top:54.7%;width:13.9%;height:18.5%" aria-hidden="true"><span class="ar-tag bl">13359</span></div>
<div class="ar-other" style="left:13.2%;top:53.9%;width:19.8%;height:11.3%" aria-hidden="true"><span class="ar-tag tc">13357</span></div>
<div class="ar-other" style="left:30.2%;top:60.8%;width:11.9%;height:8.0%" aria-hidden="true"><span class="ar-tag br">13355</span></div>
<div class="ar-other" style="left:2.8%;top:24.6%;width:16.3%;height:16.0%" aria-hidden="true"><span class="ar-tag bc">13360</span></div>
<div class="ar-other" style="left:2.2%;top:21.3%;width:8.2%;height:14.7%" aria-hidden="true"><span class="ar-tag tl">13361</span></div>
<div class="ar-other" style="left:92.1%;top:23.6%;width:6.4%;height:14.6%" aria-hidden="true"><span class="ar-tag tr">13340</span></div>
<div class="ar-other" style="left:95.8%;top:34.8%;width:3.8%;height:9.9%" aria-hidden="true"><span class="ar-tag br">13345</span></div>
<div class="ar-box" aria-hidden="true"></div>
</div>
<div class="spot-scope" role="region" aria-label="Five largest sunspots in NOAA 13354 over 40 MSH on 1 July 2023">
<div class="spot-head"><span>NOAA 13354</span><small>5 of 28 spots (&gt;40 MSH)</small></div>
<div class="spot-grid spot-cols"><span>ID</span><span>Area</span><span>Umbra</span></div>
<div class="spot-grid"><span>3</span><span class="area">388.40<i style="--w:100%"></i></span><span>0.20</span></div>
<div class="spot-grid"><span>9</span><span class="area">187.42<i style="--w:48%"></i></span><span>0.26</span></div>
<div class="spot-grid"><span>18</span><span class="area">180.44<i style="--w:46%"></i></span><span>0.24</span></div>
<div class="spot-grid"><span>13</span><span class="area">50.64<i style="--w:13%"></i></span><span>0.31</span></div>
<div class="spot-grid"><span>2</span><span class="area">45.95<i style="--w:12%"></i></span><span>0.24</span></div>
<div class="spot-foot">Area in MSH · umbral fraction</div>
</div>
</div>
<figcaption>SDO / HMI &nbsp; · &nbsp; 01 JUL 2023 &nbsp; · &nbsp; 12:00 TAI</figcaption>
</figure>
</div>
</section>
<section class="frame observation" id="overview">
<div class="eyebrow">Overview</div>
<h2>Three parts, one project</h2>
<p>Browse the archive, use the finished dataset, or run the pipeline yourself.</p>
<div class="views" role="tablist" aria-label="Project overview">
<button type="button" role="tab" aria-selected="true" aria-pressed="true" aria-controls="explorer" data-layer="explorer">Explorer</button>
<button type="button" role="tab" aria-selected="false" aria-pressed="false" aria-controls="catalogue" data-layer="catalogue">Catalogue</button>
<button type="button" role="tab" aria-selected="false" aria-pressed="false" aria-controls="software" data-layer="software">Software</button>
</div>
<div id="explorer" class="outputs" role="tabpanel">
<h3>Browse the archive right in your browser.</h3>
<p>No installs or downloads needed. Step through observations, inspect active regions on the solar disk, and export just the small slice you need.</p>
<ul class="pitch-points">
<li><strong>See the Sun at a glance.</strong> Click any region on the disk to inspect its details and individual spots, with live solar imagery where available.</li>
<li><strong>Filter to what matters.</strong> Search by region, date, or size, and pick only the measurements you want on screen.</li>
<li><strong>Move straight to analysis.</strong> Download small subsets directly or copy a ready-made snippet to reproduce the same view in code.</li>
</ul>
<div class="output-links"><a href="explorer/">Open the Explorer →</a><a href="explorer/?manifest=./data/manifest.json">View the multi-cycle sample →</a></div>
</div>
<div id="catalogue" class="outputs" role="tabpanel" hidden>
<h3>One consistent sunspot record from 2010 to 2026.</h3>
<p>Instead of every team re-downloading and re-measuring HMI images from scratch, we are building one shared 12-minute sunspot and active-region archive. Missing or failed observations are clearly marked, never hidden as zeros.</p>
<ul class="pitch-points">
<li><strong>Consistent across solar cycles.</strong> Every spot, umbra, penumbra, and active region measured the same way from May 2010 to December 2026.</li>
<li><strong>Honest and traceable.</strong> Quality flags, gaps, and caveats are recorded openly. Magnetic measurements are labelled experimental.</li>
<li><strong>Built to cite and reuse.</strong> Versioned open release. The first full release is in production and an early preview is available now.</li>
</ul>
<div class="output-links"><a href="catalogue/">Catalogue guide →</a><a href="https://github.com/gyengen/SheffieldSolarCatalog/releases/tag/catalog-v0.1">Try the v0.1 preview →</a></div>
<p class="caution">Magnetic measurements and modelling products are experimental.</p>
</div>
<div id="software" class="outputs" role="tabpanel" hidden>
<h3>An open Python tool from raw images to checked tables.</h3>
<p>The catalogue is built with our own open-source library. You can run the exact same pipeline on your own dates, test ideas, and verify how every number was produced.</p>
<ul class="pitch-points">
<li><strong>From image to science.</strong> Finds sunspots, separates umbrae from penumbrae, and measures positions, areas, shapes, brightness, and experimental magnetic properties.</li>
<li><strong>Transparent by design.</strong> Every result traces back to its image, mask, settings, and checks.</li>
<li><strong>Scales with your work.</strong> Runs smoothly for small laptop checks or long, resumable cluster jobs.</li>
</ul>
<div class="output-links"><a href="start/">Get started →</a><a href="science/">How the methods work →</a></div>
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
